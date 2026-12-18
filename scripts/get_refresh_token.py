"""Tek seferlik YouTube OAuth2 REFRESH_TOKEN alma araci.

Kullanim:
1) Google Cloud Console'dan indirdiginiz OAuth Desktop JSON dosyasini
   proje ana klasorune `client_secret.json` adiyla koyun.
2) `python scripts/get_refresh_token.py` komutunu calistirin.
3) Acilan tarayicida YouTube kanalinizin oldugu Google hesabiyla onay verin.
4) Ekrana basilan YT_CLIENT_ID, YT_CLIENT_SECRET ve YT_REFRESH_TOKEN
   degerlerini .env dosyasina ve GitHub Secrets'a yapistirin.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow

BASE_DIR = Path(__file__).resolve().parent.parent
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def find_client_secret() -> Path:
    candidates = [
        BASE_DIR / "secrets" / "client_secret.json",
        BASE_DIR / "client_secret.json",
    ]
    for path in candidates:
        if path.exists():
            return path
    for folder in (BASE_DIR / "secrets", BASE_DIR):
        if folder.exists():
            matches = sorted(folder.glob("*client_secret*.json"))
            if matches:
                return matches[0]
    print(
        f"[HATA] {BASE_DIR} veya secrets/ klasorunde client_secret.json bulunamadi!\n"
        "Google Cloud Console -> Credentials -> OAuth 2.0 Client ID -> JSON indirip secrets/ klasorune koyun."
    )
    sys.exit(1)


def _update_env_file(updates: dict[str, str]) -> None:
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        lines = [f"{k}={v}" for k, v in updates.items()]
        env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return

    lines = env_path.read_text(encoding="utf-8").splitlines()
    remaining = dict(updates)
    new_lines: list[str] = []
    for line in lines:
        replaced = False
        for key, val in list(remaining.items()):
            if line.startswith(f"{key}="):
                new_lines.append(f"{key}={val}")
                del remaining[key]
                replaced = True
                break
        if not replaced:
            new_lines.append(line)

    for key, val in remaining.items():
        new_lines.append(f"{key}={val}")

    env_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


def main() -> None:
    secret_path = find_client_secret()
    print(f"[INFO] Kullanilan dosya: {secret_path.name}")
    print("[INFO] Tarayici aciliyor... Lutfen YouTube kanalinizin oldugu Google hesabiyla izin verin.")

    flow = InstalledAppFlow.from_client_secrets_file(str(secret_path), SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")

    raw = json.loads(secret_path.read_text(encoding="utf-8"))
    info = raw.get("installed") or raw.get("web") or {}

    client_id = info.get("client_id", "")
    client_secret = info.get("client_secret", "")
    refresh_token = creds.refresh_token or ""

    if not refresh_token:
        print(
            "[UYARI] Refresh token bos dondu. Google hesabinizdan bu uygulamanin erisimini "
            "https://myaccount.google.com/permissions adresinden kaldirip scripti tekrar calistirin."
        )
        sys.exit(1)

    _update_env_file(
        {
            "YT_CLIENT_ID": client_id,
            "YT_CLIENT_SECRET": client_secret,
            "YT_REFRESH_TOKEN": refresh_token,
        }
    )
    print("[OK] YT_CLIENT_ID, YT_CLIENT_SECRET ve YT_REFRESH_TOKEN dogrudan .env dosyasina kaydedildi!")


if __name__ == "__main__":
    main()
