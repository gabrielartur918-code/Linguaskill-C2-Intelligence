import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "Database" / "knowledge.db"

CHUNK_SIZE = 3500
OVERLAP = 400

def split_into_chunks(text, chunk_size=CHUNK_SIZE, overlap=OVERLAP):
    paragraphs = [
        p.strip() for p in text.replace("\r", "").split("\n")
        if p.strip()
    ]

    chunks = []
    current = ""

    for paragraph in paragraphs:
        if len(paragraph) > chunk_size:
            if current:
                chunks.append(current)
                current = ""

            start = 0
            while start < len(paragraph):
                end = start + chunk_size
                chunks.append(paragraph[start:end])
                start = end - overlap
            continue

        candidate = f"{current}\n\n{paragraph}" if current else paragraph

        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current:
                chunks.append(current)

            tail = current[-overlap:] if current else ""
            current = f"{tail}\n\n{paragraph}".strip()

    if current:
        chunks.append(current)

    return chunks


def main():
    db = sqlite3.connect(DB_PATH)

    rows = db.execute("""
        SELECT source_id, content
        FROM source_contents
        WHERE content_type = 'full_text'
        ORDER BY source_id
    """).fetchall()

    print("ARTIGOS E BLOCOS:")

    total = 0

    for source_id, content in rows:
        chunks = split_into_chunks(content)
        total += len(chunks)

        print(
            f"Fonte {source_id}: "
            f"{len(content):,} caracteres | "
            f"{len(chunks)} blocos"
        )

    print("\nTOTAL DE ARTIGOS:", len(rows))
    print("TOTAL DE BLOCOS:", total)

    db.close()


if __name__ == "__main__":
    main()
