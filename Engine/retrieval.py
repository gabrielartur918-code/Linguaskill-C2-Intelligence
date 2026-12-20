import sqlite3
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "Database" / "knowledge.db"


def search(query, limit=10):
    terms = list(dict.fromkeys(re.findall(r"\w+", query.lower())))
    if not terms:
        return []

    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    results = []

    datasets = [
        ("knowledge", "knowledge", {
            "title": 5, "summary": 3,
            "practical_application": 3, "evidence": 2,
            "limitations": 1
        }),
        ("sources", "sources", {
            "title": 5, "description": 2,
            "author": 1, "source_type": 1
        }),
        ("contents", "source_contents", {
            "content": 1
        })
    ]

    for label, table, fields in datasets:
        rows = db.execute(f"SELECT * FROM {table}").fetchall()

        for row in rows:
            score = 0
            matched = set()

            for field, weight in fields.items():
                value = str(row[field] or "").lower()
                for term in terms:
                    if term in value:
                        score += weight
                        matched.add(term)

            if matched:
                score *= len(matched) / len(terms)
                if len(terms) > 1 and query.lower() in " ".join(
                    str(row[f] or "").lower() for f in fields
                ):
                    score += 5

                results.append({
                    "type": label,
                    "score": round(score, 2),
                    "title": str(row["title"]) if "title" in row.keys()
                             else f"Conteúdo da fonte {row['source_id']}",
                    "matched": len(matched)
                })

    db.close()
    return sorted(results, key=lambda x: x["score"], reverse=True)[:limit]


if __name__ == "__main__":
    import sys
    query = " ".join(sys.argv[1:]) or input("Search: ")

    for item in search(query):
        print(
            f"[{item['type']}] {item['score']} | "
            f"{item['title'][:90]}"
        )

def search_fulltext(query, limit=10):
    import sqlite3
    import re

    terms = re.findall(r"\w+", query.lower())
    if not terms:
        return []

    expression = " OR ".join(f'"{term}"' for term in terms)

    db = sqlite3.connect(DB_PATH)
    rows = db.execute("""
        SELECT source_id,
               snippet(source_search, 1, '[', ']', '...', 25),
               bm25(source_search)
        FROM source_search
        WHERE source_search MATCH ?
        ORDER BY bm25(source_search)
        LIMIT ?
    """, (expression, limit)).fetchall()

    db.close()
    return rows
