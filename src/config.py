from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DATA_DIR = BASE_DIR / "data"
HISTORY_PATH = DATA_DIR / "history.json"
ASSETS_DIR = BASE_DIR / "assets"
MUSIC_DIR = ASSETS_DIR / "music"
MUSIC_CREDITS_PATH = MUSIC_DIR / "credits.json"
OUTPUT_DIR = BASE_DIR / "output"
TMP_DIR = BASE_DIR / "tmp"

# Video format (9:16 YouTube Shorts)
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
VIDEO_FPS = 30
# 6 sahne x 2 video = 12 gorsel/gun -> Cloudflare 10.000 ucretsiz noron kotasina rahatca sigar
SCENE_COUNT = 6

# Timezone for scheduling
TIMEZONE_NAME = "Europe/Athens"

# API Keys & Secrets
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()

CF_ACCOUNT_ID = os.getenv("CF_ACCOUNT_ID", "").strip()
CF_API_TOKEN = os.getenv("CF_API_TOKEN", "").strip()
# Native 9:16 portrait model (576x1024) so heads/limbs are never cropped off
CF_IMAGE_MODEL = os.getenv(
    "CF_IMAGE_MODEL", "@cf/leonardo/lucid-origin"
).strip()

# Hugging Face Inference Providers fallback (balanced ~$0.003/img, ~30 images per $0.10)
HF_TOKEN = os.getenv("HF_TOKEN", "").strip()
HF_IMAGE_MODEL = os.getenv(
    "HF_IMAGE_MODEL", "black-forest-labs/FLUX.1-schnell"
).strip()

YT_CLIENT_ID = os.getenv("YT_CLIENT_ID", "").strip()
YT_CLIENT_SECRET = os.getenv("YT_CLIENT_SECRET", "").strip()
YT_REFRESH_TOKEN = os.getenv("YT_REFRESH_TOKEN", "").strip()

DRY_RUN = os.getenv("DRY_RUN", "true").strip().lower() in {"1", "true", "yes"}
YT_PRIVACY_STATUS = os.getenv("YT_PRIVACY_STATUS", "private").strip().lower()

# 2 daily English-only slots for the same parody concept in 2 distinct styles:
# Slot 1 (19:30 Athens): Vibrant Modern Anime
# Slot 2 (20:00 Athens): Stylized Semi-3D Cartoon
SLOTS = {
    "anime": {
        "lang": "en",
        "publish_time_athens": "19:30",
        "voice": "en-US-AndrewNeural",
        "voice_rate": "+10%",
        "style_key": "vibrant_anime",
        "style_name": "Vibrant Modern Anime",
        "style_prompt": (
            "high-budget modern action-comedy anime keyframe, clean crisp ink lines, "
            "balanced cel-shading, expressive cartoon facial reactions, vibrant colors, "
            "anatomically accurate full-body or waist-up character framing centered with "
            "generous headroom and intact limbs, vertical 9:16 portrait composition, "
            "no cropped heads, no extra limbs, no text, no watermark, no speech bubbles"
        ),
    },
    "cartoon3d": {
        "lang": "en",
        "publish_time_athens": "20:00",
        "voice": "en-US-BrianNeural",
        "voice_rate": "+10%",
        "style_key": "stylized_cartoon_3d",
        "style_name": "Stylized Semi-3D Cartoon",
        "style_prompt": (
            "stylized semi-3D animated comedy movie still inspired by modern comic-book animation, "
            "expressive slightly exaggerated cartoon faces, crisp stylized lighting and rich colors, "
            "anatomically accurate full-body or waist-up character framing centered with "
            "generous headroom and intact limbs, vertical 9:16 portrait composition, "
            "no cropped heads, no extra limbs, no text, no watermark, no speech bubbles"
        ),
    },
}
