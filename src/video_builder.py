from __future__ import annotations

import json
import random
import subprocess
from pathlib import Path

from src.config import (
    MUSIC_CREDITS_PATH,
    MUSIC_DIR,
    VIDEO_FPS,
    VIDEO_HEIGHT,
    VIDEO_WIDTH,
)


def _run_ffmpeg(cmd: list[str]) -> None:
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg hatasi:\n{result.stderr[-1500:]}")


def get_audio_duration(audio_path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not res.stdout.strip():
        raise RuntimeError(f"ffprobe sure okunamadi: {res.stderr}")
    return float(res.stdout.strip())


def pick_background_music() -> tuple[Path | None, str]:
    """Pick a random MP3 from assets/music and return (path, credit_text)."""
    if not MUSIC_DIR.exists():
        return None, ""

    tracks = sorted(MUSIC_DIR.glob("*.mp3"))
    if not tracks:
        return None, ""

    chosen = random.choice(tracks)
    credit_text = (
        "Music provided by BreakingCopyright — https://www.youtube.com/@BreakingCopyright"
    )
    if MUSIC_CREDITS_PATH.exists():
        try:
            data = json.loads(MUSIC_CREDITS_PATH.read_text(encoding="utf-8"))
            custom = data.get("tracks", {}).get(chosen.name)
            if custom:
                credit_text = custom
        except Exception:
            pass

    return chosen, credit_text


def _ffmpeg_escape_path(path: Path) -> str:
    # Escape Windows drive colon and backslashes for ffmpeg subtitles filter
    p = path.resolve().as_posix()
    return p.replace(":", r"\:").replace("'", r"\'")


def build_shorts_video(
    image_paths: list[Path],
    voice_path: Path,
    ass_path: Path,
    output_path: Path,
    work_dir: Path,
) -> tuple[Path, str]:
    """Assemble 9:16 video with Ken Burns zoom/pan, burned-in ASS subtitles, and optional BGM."""
    work_dir.mkdir(parents=True, exist_ok=True)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    total_duration = get_audio_duration(voice_path) + 0.5
    xfade_dur = 0.25
    num_scenes = len(image_paths)
    # Compensate for overlapping crossfade transitions so final length matches audio
    per_scene = (total_duration + xfade_dur * (num_scenes - 1)) / num_scenes
    frames_per_scene = max(30, int(round(per_scene * VIDEO_FPS)))

    # Variety of comic-book / anime camera motions so it never feels like a static slideshow
    motion_presets = [
        # Fast punch-in zoom
        ("min(zoom+0.0022,1.22)", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),
        # Pan left -> right while zoomed
        ("1.16", "(iw-iw/zoom)*(on/{f})", "ih/2-(ih/zoom/2)"),
        # Dynamic zoom-out reveal
        ("if(lte(zoom,1.0),1.22,max(1.0,zoom-0.0022))", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),
        # Pan right -> left while zoomed
        ("1.16", "(iw-iw/zoom)*(1-on/{f})", "ih/2-(ih/zoom/2)"),
        # Tilt top -> bottom (great for vertical 9:16 superhero reveals)
        ("1.15", "iw/2-(iw/zoom/2)", "(ih-ih/zoom)*(on/{f})"),
        # Tilt bottom -> top
        ("1.15", "iw/2-(iw/zoom/2)", "(ih-ih/zoom)*(1-on/{f})"),
    ]

    clip_paths: list[Path] = []
    for idx, img_path in enumerate(image_paths):
        clip_path = work_dir / f"clip_{idx + 1:02d}.mp4"
        z_expr, x_tmpl, y_tmpl = motion_presets[idx % len(motion_presets)]
        x_expr = x_tmpl.format(f=frames_per_scene)
        y_expr = y_tmpl.format(f=frames_per_scene)

        vf = (
            f"scale=1620:2880:force_original_aspect_ratio=increase,"
            f"crop=1620:2880,"
            f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}'"
            f":d={frames_per_scene}:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={VIDEO_FPS},"
            f"eq=contrast=1.05:saturation=1.10,"
            f"format=yuv420p"
        )

        _run_ffmpeg(
            [
                "ffmpeg",
                "-y",
                "-loop",
                "1",
                "-i",
                str(img_path),
                "-vf",
                vf,
                "-t",
                f"{per_scene:.3f}",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "21",
                "-an",
                str(clip_path),
            ]
        )
        clip_paths.append(clip_path)

    # Stitch clips using energetic xfade transitions (wipe/slide/smooth)
    stitched_path = work_dir / "stitched.mp4"
    transitions = ["slideleft", "wipeup", "slideright", "smoothleft", "wipedown", "smoothright"]
    if len(clip_paths) == 1:
        stitched_path = clip_paths[0]
    else:
        xfade_cmd = ["ffmpeg", "-y"]
        for cp in clip_paths:
            xfade_cmd.extend(["-i", str(cp)])

        filter_parts: list[str] = []
        last_label = "[0:v]"
        offset = per_scene - xfade_dur
        for i in range(1, len(clip_paths)):
            out_label = f"[v{i}]" if i < len(clip_paths) - 1 else "[vout]"
            trans = transitions[(i - 1) % len(transitions)]
            filter_parts.append(
                f"{last_label}[{i}:v]xfade=transition={trans}:duration={xfade_dur:.3f}:offset={offset:.3f}{out_label}"
            )
            last_label = out_label
            offset += per_scene - xfade_dur

        xfade_cmd.extend(
            [
                "-filter_complex",
                ";".join(filter_parts),
                "-map",
                "[vout]",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "20",
                "-pix_fmt",
                "yuv420p",
                str(stitched_path),
            ]
        )
        _run_ffmpeg(xfade_cmd)

    bgm_path, credit_text = pick_background_music()
    ass_escaped = _ffmpeg_escape_path(ass_path)
    vf_sub = f"ass='{ass_escaped}'"

    if bgm_path is not None:
        _run_ffmpeg(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(stitched_path),
                "-i",
                str(voice_path),
                "-stream_loop",
                "-1",
                "-i",
                str(bgm_path),
                "-vf",
                vf_sub,
                "-filter_complex",
                "[1:a]volume=1.0[v];[2:a]volume=0.14[m];[v][m]amix=inputs=2:duration=first:dropout_transition=2[aout]",
                "-map",
                "0:v:0",
                "-map",
                "[aout]",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "20",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-shortest",
                "-movflags",
                "+faststart",
                str(output_path),
            ]
        )
    else:
        _run_ffmpeg(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(stitched_path),
                "-i",
                str(voice_path),
                "-vf",
                vf_sub,
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "20",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-shortest",
                "-movflags",
                "+faststart",
                str(output_path),
            ]
        )

    return output_path, credit_text
