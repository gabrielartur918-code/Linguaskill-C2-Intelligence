import os
import sqlite3
from pathlib import Path
from dotenv import load_dotenv
from googleapiclient.discovery import build

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "Database" / "knowledge.db"

load_dotenv(BASE_DIR / ".env")
API_KEY = os.getenv("YOUTUBE_API_KEY")

youtube = build("youtube", "v3", developerKey=API_KEY)

with sqlite3.connect(DB_PATH) as db:
    rows = db.execute(
        "SELECT url FROM sources WHERE source_type LIKE 'YouTube%'"
    ).fetchall()

    for start in range(0, len(rows), 50):
        batch = rows[start:start + 50]
        ids = [
            url.split("v=")[-1].split("&")[0]
            for (url,) in batch if "v=" in url
        ]

        if not ids:
            continue

        response = youtube.videos().list(
            part="snippet",
            id=",".join(ids)
        ).execute()

        for video in response.get("items", []):
            snippet = video["snippet"]
            language = (
                snippet.get("defaultAudioLanguage")
                or snippet.get("defaultLanguage")
                or "unknown"
            )

            db.execute(
                "UPDATE sources SET language = ? WHERE url LIKE ?",
                (language, f"%{video['id']}%")
            )

        db.commit()

    print("Idioma informado pelo YouTube salvo.")
