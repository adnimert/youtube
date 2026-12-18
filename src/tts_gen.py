from __future__ import annotations

import asyncio
from pathlib import Path
import edge_tts

from src.config import VIDEO_HEIGHT, VIDEO_WIDTH


def _format_ass_time(seconds: float) -> str:
    if seconds < 0:
        seconds = 0.0
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    centis = int(round((seconds - int(seconds)) * 100))
    if centis >= 100:
        centis = 99
    return f"{hours}:{minutes:02d}:{secs:02d}.{centis:02d}"


def _escape_ass(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def _build_ass_from_words(words: list[dict], ass_path: Path) -> None:
    """Create bold, dynamic Shorts-style ASS subtitles grouped in 3-word chunks with active-word highlight."""
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {VIDEO_WIDTH}
PlayResY: {VIDEO_HEIGHT}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,80,&H00FFFFFF,&H0000FFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,7,3,2,90,90,390,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]

    chunk_size = 3
    for i in range(0, len(words), chunk_size):
        chunk = words[i : i + chunk_size]
        for active_idx, active_word in enumerate(chunk):
            start = active_word["start"]
            end = active_word["end"]
            if end <= start:
                end = start + 0.15

            rendered_parts = []
            for idx, w in enumerate(chunk):
                token = _escape_ass(w["text"].upper())
                if idx == active_idx:
                    # Bright yellow pop highlight for the currently spoken word
                    rendered_parts.append(r"{\c&H0000E5FF&\fscx112\fscy112}" + token + r"{\r}")
                else:
                    rendered_parts.append(token)

            dialogue = " ".join(rendered_parts)
            lines.append(
                f"Dialogue: 0,{_format_ass_time(start)},{_format_ass_time(end)},Default,,0,0,0,,{dialogue}\n"
            )

    ass_path.parent.mkdir(parents=True, exist_ok=True)
    ass_path.write_text("".join(lines), encoding="utf-8")


async def _synthesize_async(
    text: str,
    voice: str,
    rate: str,
    audio_path: Path,
    ass_path: Path,
) -> float:
    communicate = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate=rate,
        boundary="WordBoundary",
    )

    words: list[dict] = []
    audio_path.parent.mkdir(parents=True, exist_ok=True)

    with audio_path.open("wb") as audio_file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_file.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_sec = chunk["offset"] / 10_000_000.0
                dur_sec = chunk["duration"] / 10_000_000.0
                words.append(
                    {
                        "text": chunk["text"],
                        "start": start_sec,
                        "end": start_sec + dur_sec,
                    }
                )

    if not words:
        # Fallback if WordBoundary is empty
        tokens = text.split()
        step = 0.35
        for idx, tok in enumerate(tokens):
            words.append({"text": tok, "start": idx * step, "end": (idx + 1) * step})

    _build_ass_from_words(words, ass_path)
    return max(w["end"] for w in words) + 0.4


def generate_tts_and_subtitles(
    text: str,
    voice: str,
    rate: str,
    audio_path: Path,
    ass_path: Path,
) -> float:
    """Generate narration MP3 and synchronized ASS subtitles. Returns estimated duration in seconds."""
    return asyncio.run(_synthesize_async(text, voice, rate, audio_path, ass_path))
