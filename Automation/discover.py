import os
import sqlite3
from pathlib import Path
from dotenv import load_dotenv
from googleapiclient.discovery import build

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "Database" / "knowledge.db"

load_dotenv(dotenv_path=BASE_DIR / ".env")
API_KEY = os.getenv("YOUTUBE_API_KEY")

if not API_KEY:
    raise SystemExit("YouTube API key not found.")

youtube = build("youtube", "v3", developerKey=API_KEY)

CATEGORIES = {
    "CAMBRIDGE_LINGUASKILL": [
        "Cambridge Linguaskill advanced exam preparation",
        "Linguaskill C1 C2 reading listening writing strategies",
        "Cambridge English C2 language mastery"
    ],
    "READING": [
        "advanced English reading comprehension research strategies",
        "how to improve reading comprehension in a second language"
    ],
    "LISTENING": [
        "advanced English listening comprehension research",
        "second language listening strategies accent comprehension"
    ],
    "WRITING": [
        "advanced English writing proficiency academic writing strategies",
        "how to improve English writing accuracy and coherence"
    ],
    "LANGUAGE_MASTERY": [
        "advanced English vocabulary acquisition collocations research",
        "second language grammar acquisition advanced learners"
    ],
    "LEARNING_METHODS": [
        "evidence based vocabulary learning spaced retrieval practice",
        "second language acquisition research effective learning methods"
    ]
}

total = 0

with sqlite3.connect(DB_PATH) as conn:
    for category, queries in CATEGORIES.items():
        print(f"\n=== {category} ===")

        for query in queries:
            print(f"\nSearching: {query}")

            response = youtube.search().list(
                part="snippet",
                q=query,
                type="video",
                maxResults=5,
                relevanceLanguage="en",
                order="relevance"
            ).execute()

            for item in response.get("items", []):
                video_id = item["id"]["videoId"]
                snippet = item["snippet"]
                url = f"https://www.youtube.com/watch?v={video_id}"

                exists = conn.execute(
                    "SELECT id FROM sources WHERE url = ?",
                    (url,)
                ).fetchone()

                if exists:
                    continue

                conn.execute(
                    """
                    INSERT INTO sources
                    (title, author, source_type, url, publication_date)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        snippet["title"],
                        snippet["channelTitle"],
                        f"YouTube | {category}",
                        url,
                        snippet["publishedAt"]
                    )
                )

                total += 1
                print(" +", snippet["title"])

    conn.commit()

print(f"\nNew videos saved: {total}")
