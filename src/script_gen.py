from __future__ import annotations

import json
import re
from typing import Any
from google import genai
from google.genai import types

from src.config import GEMINI_API_KEY, GEMINI_MODEL, SCENE_COUNT


def _extract_json(raw_text: str) -> dict[str, Any]:
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


def generate_daily_parody_bundle(used_topics: list[str]) -> dict[str, Any]:
    """Generate one iconic movie/series parody concept in English with 2 distinct styled cuts."""
    if not GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY eksik! Lutfen .env dosyasina veya GitHub Secrets'a ekleyin."
        )

    client = genai.Client(api_key=GEMINI_API_KEY)
    avoid_list = "\n".join(f"- {t}" for t in used_topics[-60:]) or "- (None yet)"

    prompt = f"""
You are the head writer and storyboard director of a viral English YouTube Shorts channel called "What If... But Worse" — a witty, playfully sarcastic "What If?" superhero & villain parody channel.

CHANNEL VOICE & RETENTION FORMULA:
1. Pick ONE universally recognizable, iconic movie or TV series scene (e.g., Jurassic Park T-Rex jeep scene, Lord of the Rings 'You shall not pass' bridge, Breaking Bad desert RV standoff, Squid Game Red Light Green Light, Home Alone burglars, Star Wars corridor, Godfather desk scene, Inception spinning top, Harry Potter sorting hat, Interstellar docking, etc.).
2. Keep the original scene's iconic setting and tension immediately recognizable, BUT drop an unexpected superhero or villain right into the middle of it.
3. TONE — Playfully Sarcastic "What If?":
   - Sound like a smart, deadpan-funny friend roasting how fast the movie plot would collapse.
   - Contrast the original movie's dramatic seriousness with the superhero's petty, lazy, or absurdly overpowered behavior (example: instead of a tense 20-minute boss fight, the hero pauses mid-battle to complain about traffic, ruins the villain's dramatic monologue, or solves the entire movie in 4 seconds and leaves to grab snacks).
4. Write TWO distinct English Shorts cuts for the SAME concept (to be published 30 minutes apart in 2 different animation styles):
   - `anime`: Energetic, witty, fast-paced sarcastic anime narrator (title starts with `What If...` and ends with `| Anime #Shorts`).
   - `cartoon3d`: Dry, deadpan, roast-style comedy narrator with a slightly different punchline (title starts with `What If...` and ends with `| 3D #Shorts`).
5. Each cut (`anime` and `cartoon3d`) MUST have:
   - `title`: Scroll-stopping "What If" YouTube Shorts title under 75 characters, ending with `#Shorts`.
   - `description`: 2 witty lines + 5 relevant hashtags (`#whatif #shorts ...`).
   - `tags`: list of 8-12 high-search English SEO tags.
   - `narration`: 75 to 95 words (~30-38 seconds spoken briskly).
     * Beat 1 (Hook, <10 words): Instant curiosity gap — e.g. "What if a crimson speedster crashed Jurassic Park? Movie over."
     * Beat 2-3 (Original Setup + Roast): Briefly remind viewers how tense the real scene was, then sarcastically undercut it.
     * Beat 4-6 (Escalating Visual Comedy): 3 rapid, specific, hilarious visual gags that match the storyboard.
     * Beat 7-8 (Sarcastic Punchline + Loop/Comment Bait): Deadpan wrap-up + debate question ("Which movie gets ruined in 5 seconds next? Comment below!").
     * Use natural spoken rhythm with short punchy sentences and `...` for comedic timing pauses.
6. Produce `scene_prompts`: EXACTLY {SCENE_COUNT} sequential, richly detailed English storyboard prompts matching the narration beat-by-beat (~4 seconds per scene).
   - CINEMATIC VARIETY: Vary camera angles across beats (dramatic low-angle hero shot, wide establishing shot, funny over-the-shoulder shot, expressive reaction close-up) with vivid lighting and rich color contrast so every cut feels like an animated episode frame, never a static slide.
   - ANATOMY & FRAMING RULE: Every prompt MUST clearly specify clean framing (`medium wide shot`, `full body centered with generous headroom`, or `expressive close-up of face and shoulders`), at most 1 or 2 clearly separated characters, normal human proportions, intact hands and limbs, and readable comedic body language.
   - STRICT FAMILY-FRIENDLY & NO-BRAND RULE (CRITICAL for AI image filters):
     * NEVER use trademarked names ("Marvel", "DC", "Batman", "Flash", "Spider-Man", "Matrix", "Jurassic", "Star Wars", "Harry Potter", "Joker", "Punisher", etc.) inside `scene_prompts`. Describe their unmistakable visual outfit and iconic setting vividly instead.
     * Keep EVERY scene prompt 100% G-rated, cartoon-safe, and free of violent/aggressive words (avoid words like "gun", "shoot", "blood", "kill", "weapon", "vigilante", "terror", "grabbing by ankles", "screaming in terror"). Use playful cartoon equivalents ("holding a futuristic glowing laser gadget", "dramatic funny surprised face", "comic shockwave", "playful chase").
   - Keep character costumes and environment 100% consistent across all {SCENE_COUNT} scenes.

DO NOT REPEAT any of these previously used topics:
{avoid_list}

Return ONLY valid JSON matching this exact schema:
{{
  "topic_id": "short-unique-slug-e.g-jurassic-jeep-speedster",
  "original_scene": "Movie/Series Name - Iconic Scene Name",
  "characters": "Hero vs Antagonist/Scene parody pairing",
  "anime": {{
    "title": "...",
    "description": "...",
    "tags": ["...", "..."],
    "narration": "..."
  }},
  "cartoon3d": {{
    "title": "...",
    "description": "...",
    "tags": ["...", "..."],
    "narration": "..."
  }},
  "scene_prompts": [
    "Scene 1 (Hook): ...",
    "Scene 2 (Original Setup): ...",
    "Scene 3 (Unexpected Arrival): ...",
    "Scene 4 (Sarcastic Twist 1): ...",
    "Scene 5 (Escalating Gag 2): ...",
    "Scene 6 (Absurd Climax): ...",
    "Scene 7 (Shocked Reaction): ...",
    "Scene 8 (Deadpan Finale): ..."
  ]
}}
""".strip()

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.95,
        ),
    )

    data = _extract_json(response.text)

    if len(data.get("scene_prompts", [])) != SCENE_COUNT:
        prompts = data.get("scene_prompts", [])
        if len(prompts) > SCENE_COUNT:
            data["scene_prompts"] = prompts[:SCENE_COUNT]
        elif prompts:
            while len(prompts) < SCENE_COUNT:
                prompts.append(prompts[-1])
            data["scene_prompts"] = prompts
        else:
            raise ValueError("Gemini scene_prompts uretmedi.")

    for slot_key in ("anime", "cartoon3d"):
        if slot_key not in data or not data[slot_key].get("narration"):
            raise ValueError(f"Gemini ciktisinda '{slot_key}' versiyonu eksik.")

    return data
