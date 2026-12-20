import os
import sqlite3
from pathlib import Path
from dotenv import load_dotenv
from googleapiclient.discovery import build

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "Database" / "knowledge.db"

load_dotenv(BASE_DIR / ".env")
API_KEY = os.getenv("YOUTUBE_API_KEY")

if not API_KEY:
    raise RuntimeError("YOUTUBE_API_KEY não encontrada no .env")

youtube = build("youtube", "v3", developerKey=API_KEY)

with sqlite3.connect(DB_PATH) as db:
    rows = db.execute("""
        SELECT id, url
        FROM sources
        WHERE source_type LIKE 'YouTube%'
        AND (description IS NULL OR description = '')
    """).fetchall()

    saved = 0

    for start in range(0, len(rows), 50):
        batch = rows[start:start + 50]

        ids = [
            url.split("v=")[-1].split("&")[0]
            for _, url in batch if "v=" in url
        ]

        if not ids:
            continue

        response = youtube.videos().list(
            part="snippet",
            id=",".join(ids)
        ).execute()

        for video in response.get("items", []):
            description = video["snippet"].get("description", "")

            db.execute("""
                UPDATE sources
                SET description = ?
                WHERE url LIKE ?
            """, (description, f"%{video['id']}%"))

            saved += 1

        db.commit()
        print(f"Descrições salvas: {saved}/{len(rows)}")

print("Processo concluído.")
