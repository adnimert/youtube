from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from src.config import (
    DRY_RUN,
    HISTORY_PATH,
    OUTPUT_DIR,
    SLOTS,
    TIMEZONE_NAME,
    TMP_DIR,
)
from src.image_gen import generate_scene_images
from src.script_gen import generate_daily_parody_bundle
from src.tts_gen import generate_tts_and_subtitles
from src.uploader import upload_to_youtube
from src.video_builder import build_shorts_video


def load_history() -> dict:
    if not HISTORY_PATH.exists():
        return {"used_topics": [], "daily_bundles": {}, "published": []}
    return json.loads(HISTORY_PATH.read_text(encoding="utf-8"))


def save_history(history: dict) -> None:
    HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_PATH.write_text(
        json.dumps(history, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def get_athens_now() -> datetime:
    return datetime.now(ZoneInfo(TIMEZONE_NAME))


def resolve_auto_slot(now_athens: datetime) -> str | None:
    """Match current Athens time to 19:30 (anime) or 20:00 (cartoon3d) within a safe window."""
    minute_of_day = now_athens.hour * 60 + now_athens.minute
    # 19:30 = 1170, 20:00 = 1200 (GitHub cron can be delayed up to ~15 min)
    if 1165 <= minute_of_day <= 1192:
        return "anime"
    if 1195 <= minute_of_day <= 1225:
        return "cartoon3d"
    return None


def already_published(history: dict, date_str: str, slot: str) -> bool:
    return any(
        item.get("date") == date_str and item.get("slot") == slot
        for item in history.get("published", [])
    )


def get_or_create_daily_bundle(
    history: dict, date_str: str, force_new: bool = False
) -> dict:
    bundles = history.setdefault("daily_bundles", {})
    existing = bundles.get(date_str)
    if not force_new and existing and "anime" in existing and "cartoon3d" in existing:
        print(f"[INFO] {date_str} icin mevcut parodi paketi kullaniliyor.")
        return existing

    print(f"[INFO] {date_str} icin Gemini ile yeni parodi paketi uretiliyor...")
    bundle = generate_daily_parody_bundle(history.get("used_topics", []))
    bundles[date_str] = bundle

    topic_label = f"{bundle.get('topic_id')} | {bundle.get('original_scene')} ({bundle.get('characters')})"
    history.setdefault("used_topics", []).append(topic_label)

    # Keep only last 14 daily bundles so history.json stays compact
    keys = sorted(bundles.keys())
    for old_key in keys[:-14]:
        del bundles[old_key]

    save_history(history)
    return bundle


def run_slot(
    slot_key: str, date_str: str, force: bool = False, force_new: bool = False
) -> None:
    slot_cfg = SLOTS[slot_key]
    history = load_history()

    if not force and already_published(history, date_str, slot_key):
        print(f"[SKIP] {date_str} / {slot_key} slotu zaten yayinlanmis.")
        return

    bundle = get_or_create_daily_bundle(history, date_str, force_new=force_new)
    meta = bundle[slot_key]
    topic_id = bundle.get("topic_id", "parody")

    run_id = f"{date_str}_{slot_key}_{topic_id}"
    work_dir = TMP_DIR / run_id
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    print(
        f"[START] Slot={slot_key.upper()} | Stil={slot_cfg['style_name']} | Baslik={meta['title']}"
    )

    # 1. TTS + Subtitles
    voice_path = work_dir / "voice.mp3"
    ass_path = work_dir / "subs.ass"
    duration = generate_tts_and_subtitles(
        text=meta["narration"],
        voice=slot_cfg["voice"],
        rate=slot_cfg["voice_rate"],
        audio_path=voice_path,
        ass_path=ass_path,
    )
    print(f"[OK] Seslendirme ve altyazi hazir (~{duration:.1f} sn).")

    # 2. Scene images in slot-specific style
    seed_base = int(hashlib.sha256(run_id.encode("utf-8")).hexdigest()[:6], 16)
    image_paths = generate_scene_images(
        scene_prompts=bundle["scene_prompts"],
        style_prompt=slot_cfg["style_prompt"],
        out_dir=work_dir / "images",
        seed_base=seed_base,
    )

    # 3. Video build
    output_path = OUTPUT_DIR / f"{run_id}.mp4"
    final_video, music_credit = build_shorts_video(
        image_paths=image_paths,
        voice_path=voice_path,
        ass_path=ass_path,
        output_path=output_path,
        work_dir=work_dir / "render",
    )
    print(f"[OK] Video olusturuldu: {final_video}")

    # 4. Description with BreakingCopyright credit if music was used
    description = meta["description"].strip()
    if music_credit:
        description = f"{description}\n\n---\n{music_credit}"

    video_id = "DRY_RUN"
    if DRY_RUN:
        print("[DRY_RUN] Video YouTube'a yuklenmedi. Ciktiyi output/ klasorunde izleyebilirsiniz.")
    else:
        video_id = upload_to_youtube(
            video_path=final_video,
            title=meta["title"],
            description=description,
            tags=meta.get("tags", []),
            default_language=slot_cfg["lang"],
        )
        history.setdefault("published", []).append(
            {
                "date": date_str,
                "slot": slot_key,
                "style": slot_cfg["style_key"],
                "topic_id": topic_id,
                "title": meta["title"],
                "video_id": video_id,
                "published_at_athens": get_athens_now().isoformat(),
            }
        )
        save_history(history)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="0 Maliyetli YouTube Shorts Parodi Otomasyonu"
    )
    parser.add_argument(
        "--slot",
        choices=["auto", "anime", "cartoon3d", "both"],
        default="auto",
        help="auto: Atina saatine gore 19:30 (anime) veya 20:00 (cartoon3d) secer. both: ikisini de uretir.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Ayni gun icinde zaten yayinlandiysa bile yeniden calistir.",
    )
    parser.add_argument(
        "--new",
        action="store_true",
        help="Ayni gun icin mevcut senaryoyu kullanmak yerine yepyeni bir parodi uret.",
    )
    args = parser.parse_args()

    now_athens = get_athens_now()
    date_str = now_athens.strftime("%Y-%m-%d")
    print(
        f"[TIME] Atina saati: {now_athens.strftime('%Y-%m-%d %H:%M %Z')} | Mode: {args.slot}"
    )

    if args.slot == "auto":
        chosen = resolve_auto_slot(now_athens)
        if chosen is None:
            print(
                "[SKIP] Su an Atina 19:30 (anime) veya 20:00 (cartoon3d) yayin penceresinde degil (DST korumasi)."
            )
            return
        run_slot(chosen, date_str=date_str, force=args.force, force_new=args.new)
    elif args.slot == "both":
        run_slot("anime", date_str=date_str, force=args.force, force_new=args.new)
        run_slot("cartoon3d", date_str=date_str, force=args.force, force_new=False)
    else:
        run_slot(args.slot, date_str=date_str, force=args.force, force_new=args.new)


if __name__ == "__main__":
    main()
