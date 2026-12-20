import os
from pathlib import Path
from dotenv import load_dotenv
from googleapiclient.discovery import build

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

youtube = build(
    "youtube",
    "v3",
    developerKey=os.getenv("YOUTUBE_API_KEY")
)

ids = [
    "_M6pxzax72A",
    "xX5CVgrmP1E",
    "bTraFN7a5rs",
    "FJni6ZTOk4I"
]

response = youtube.videos().list(
    part="snippet,status",
    id=",".join(ids)
).execute()

for video in response.get("items", []):
    snippet = video["snippet"]
    print("\nID:", video["id"])
    print("Título:", snippet.get("title"))
    print("Idioma:", snippet.get("defaultAudioLanguage"))
    print("Descrição:", snippet.get("description") or "[VAZIA]")
    print("Privacidade:", video["status"].get("privacyStatus"))

found = {v["id"] for v in response.get("items", [])}

for video_id in ids:
    if video_id not in found:
        print("\nID:", video_id, "- INDISPONÍVEL NA API")

