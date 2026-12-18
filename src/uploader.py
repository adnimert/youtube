from __future__ import annotations

from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from src.config import (
    YT_CLIENT_ID,
    YT_CLIENT_SECRET,
    YT_PRIVACY_STATUS,
    YT_REFRESH_TOKEN,
)

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def upload_to_youtube(
    video_path: Path,
    title: str,
    description: str,
    tags: list[str],
    default_language: str = "en",
) -> str:
    """Upload a video to YouTube using stored OAuth2 refresh token. Returns video ID."""
    if not (YT_CLIENT_ID and YT_CLIENT_SECRET and YT_REFRESH_TOKEN):
        raise RuntimeError(
            "YouTube OAuth bilgileri eksik (YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN)."
        )

    creds = Credentials(
        token=None,
        refresh_token=YT_REFRESH_TOKEN,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=YT_CLIENT_ID,
        client_secret=YT_CLIENT_SECRET,
        scopes=SCOPES,
    )
    creds.refresh(Request())

    youtube = build("youtube", "v3", credentials=creds)

    safe_title = title.strip()[:100]
    body = {
        "snippet": {
            "title": safe_title,
            "description": description.strip()[:4900],
            "tags": [t.strip() for t in tags if t.strip()][:15],
            "categoryId": "23",  # Comedy
            "defaultLanguage": default_language,
        },
        "status": {
            "privacyStatus": YT_PRIVACY_STATUS,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(
        str(video_path),
        mimetype="video/mp4",
        resumable=True,
        chunksize=4 * 1024 * 1024,
    )

    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
    )

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"[UPLOAD] %{int(status.progress() * 100)} yuklendi...")

    video_id = response["id"]
    print(f"[OK] YouTube yuklemesi tamamlandi: https://youtube.com/shorts/{video_id}")
    return video_id
