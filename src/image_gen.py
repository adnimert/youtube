from __future__ import annotations

import base64
import io
import time
import urllib.parse
from pathlib import Path
import requests
from PIL import Image

from src.config import (
    CF_ACCOUNT_ID,
    CF_API_TOKEN,
    CF_IMAGE_MODEL,
    HF_IMAGE_MODEL,
    HF_TOKEN,
    VIDEO_HEIGHT,
    VIDEO_WIDTH,
)


def _save_resized_9_16(image_bytes: bytes, output_path: Path) -> Path:
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    target_ratio = VIDEO_WIDTH / VIDEO_HEIGHT
    w, h = img.size
    current_ratio = w / h

    if current_ratio > target_ratio:
        new_w = int(h * target_ratio)
        left = (w - new_w) // 2
        img = img.crop((left, 0, left + new_w, h))
    else:
        new_h = int(w / target_ratio)
        top = (h - new_h) // 2
        img = img.crop((0, top, w, top + new_h))

    img = img.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, format="JPEG", quality=92)
    return output_path


def _generate_cloudflare(prompt: str, model: str | None = None) -> bytes:
    target_model = model or CF_IMAGE_MODEL
    url = (
        f"https://api.cloudflare.com/client/v4/accounts/"
        f"{CF_ACCOUNT_ID}/ai/run/{target_model}"
    )
    headers = {
        "Authorization": f"Bearer {CF_API_TOKEN}",
        "Content-Type": "application/json",
    }
    if "flux-1-schnell" in target_model:
        payload = {"prompt": prompt, "steps": 4}
    else:
        # Native 9:16 portrait (576x1024 -> ~%45 daha az noron harcar, gunluk 2 video kotasina rahatca sigar)
        payload = {
            "prompt": prompt,
            "width": 576,
            "height": 1024,
        }
    resp = requests.post(url, headers=headers, json=payload, timeout=90)
    if not resp.ok:
        raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:300]}")

    content_type = resp.headers.get("Content-Type", "")
    if "application/json" in content_type:
        data = resp.json()
        b64_img = data.get("result", {}).get("image")
        if not b64_img:
            raise RuntimeError(f"Cloudflare AI gorsel dondurmedi: {data}")
        return base64.b64decode(b64_img)
    return resp.content


def _generate_huggingface(prompt: str, model: str | None = None) -> bytes:
    from huggingface_hub import InferenceClient

    target_model = model or HF_IMAGE_MODEL
    client = InferenceClient(provider="auto", api_key=HF_TOKEN)
    image = client.text_to_image(
        prompt,
        model=target_model,
        width=576,
        height=1024,
    )
    buf = io.BytesIO()
    image.save(buf, format="JPEG", quality=92)
    return buf.getvalue()


def _generate_pollinations(prompt: str, seed: int) -> bytes:
    encoded = urllib.parse.quote(prompt, safe="")
    url = (
        f"https://image.pollinations.ai/prompt/{encoded}"
        f"?width=768&height=1344&model=flux&nologo=true&seed={seed}"
    )
    resp = requests.get(url, timeout=120)
    resp.raise_for_status()
    return resp.content


def _sanitize_prompt_for_safety(prompt: str) -> str:
    """Create a G-rated cartoon fallback prompt if a safety filter flags a scene."""
    return (
        "colorful comedic superhero cartoon scene, expressive funny heroic character "
        "in a dramatic parody movie moment, family-friendly Saturday morning anime style, "
        "clean full-body framing, vibrant lighting, no text, no watermark"
    )


def generate_scene_images(
    scene_prompts: list[str],
    style_prompt: str,
    out_dir: Path,
    seed_base: int = 1000,
) -> list[Path]:
    """Generate 9:16 images using Cloudflare Workers AI (primary) with Hugging Face Inference fallback."""
    out_dir.mkdir(parents=True, exist_ok=True)
    image_paths: list[Path] = []
    use_cf = bool(CF_ACCOUNT_ID and CF_API_TOKEN)
    use_hf = bool(HF_TOKEN)
    cf_quota_exhausted = False

    for idx, scene_desc in enumerate(scene_prompts, start=1):
        full_prompt = f"{scene_desc}. Style: {style_prompt}"
        out_path = out_dir / f"scene_{idx:02d}.jpg"
        seed = seed_base + idx * 17

        last_err: Exception | None = None
        for attempt in range(1, 4):
            try:
                current_prompt = (
                    full_prompt if attempt < 3 else _sanitize_prompt_for_safety(full_prompt)
                )
                img_bytes: bytes | None = None

                if use_cf and not cf_quota_exhausted:
                    try:
                        img_bytes = _generate_cloudflare(current_prompt)
                    except Exception as cf_err:
                        err_str = str(cf_err)
                        if "429" in err_str or "4006" in err_str:
                            cf_quota_exhausted = True
                            print(
                                f"[WARN] Cloudflare gunluk kotasi doldu -> Hugging Face ({HF_IMAGE_MODEL}) yedege geciliyor..."
                            )
                        else:
                            print(
                                f"[WARN] Sahne {idx} lucid-origin hatasi ({cf_err}), flux-1-schnell deneniyor..."
                            )
                            try:
                                img_bytes = _generate_cloudflare(
                                    current_prompt,
                                    model="@cf/black-forest-labs/flux-1-schnell",
                                )
                            except Exception as cf2_err:
                                if "429" in str(cf2_err) or "4006" in str(cf2_err):
                                    cf_quota_exhausted = True
                                print(f"[WARN] Cloudflare flux yedege takildi: {cf2_err}")

                if img_bytes is None and use_hf:
                    try:
                        img_bytes = _generate_huggingface(current_prompt)
                    except Exception as hf_err:
                        print(
                            f"[WARN] Sahne {idx} HF ({HF_IMAGE_MODEL}) hatasi ({hf_err}), Z-Image-Turbo deneniyor..."
                        )
                        img_bytes = _generate_huggingface(
                            current_prompt,
                            model="Tongyi-MAI/Z-Image-Turbo",
                        )

                if img_bytes is None:
                    img_bytes = _generate_pollinations(current_prompt, seed=seed)

                _save_resized_9_16(img_bytes, out_path)
                image_paths.append(out_path)
                print(f"[OK] Sahne {idx}/{len(scene_prompts)} gorseli hazir: {out_path.name}")
                last_err = None
                break
            except Exception as err:
                last_err = err
                print(f"[WARN] Sahne {idx} deneme {attempt} basarisiz: {err}")
                time.sleep(3 * attempt)

        if last_err is not None:
            raise RuntimeError(f"Sahne {idx} gorseli uretilemedi: {last_err}")

    return image_paths
