import sqlite3, requests, json, time
from pathlib import Path
from datetime import datetime

BASE = Path(__file__).resolve().parent.parent
DB = BASE / "Database" / "knowledge.db"
API = "https://api.openalex.org/works"

QUERIES = [
    "Linguaskill English test reading listening",
    "second language reading comprehension lexical grammar knowledge",
    "second language listening comprehension lexical processing segmentation",
    "second language vocabulary acquisition retrieval spaced practice",
    "second language grammar processing automaticity proficiency",
    "CEFR C1 C2 English proficiency assessment reading listening"
]

def abstract_text(index):
    if not isinstance(index, dict):
        return ""
    words = {}
    for word, positions in index.items():
        for pos in positions:
            words[pos] = word
    return " ".join(words[k] for k in sorted(words))

def main():
    db = sqlite3.connect(DB)
    db.execute("PRAGMA foreign_keys=ON")
    source_cols = {r[1] for r in db.execute("PRAGMA table_info(sources)")}
    content_cols = {r[1] for r in db.execute("PRAGMA table_info(source_contents)")}

    added = 0
    abstracts = 0
    open_access = 0
    seen = set()
    discovered = []

    for query in QUERIES:
        print("\nBUSCA:", query, flush=True)
        params = {
            "search": query,
            "filter": "from_publication_date:1990-01-01,is_retracted:false,language:en",
            "per-page": 15,
            "sort": "relevance_score:desc",
            "select": "id,doi,title,publication_year,publication_date,type,authorships,abstract_inverted_index,open_access,best_oa_location,cited_by_count,language,is_retracted,relevance_score"
        }

        try:
            response = requests.get(API, params=params, timeout=35)
            response.raise_for_status()
            works = response.json().get("results", [])
        except Exception as e:
            print("ERRO NA BUSCA:", str(e)[:250], flush=True)
            continue

        for work in works:
            title = (work.get("title") or "").strip()
            work_type = work.get("type", "")
            if not title or work_type not in ("article", "review"):
                continue
            if work.get("is_retracted"):
                continue

            doi = work.get("doi")
            url = doi or work.get("id")
            if not url or url in seen:
                continue
            seen.add(url)

            authors = [
                a.get("author", {}).get("display_name", "")
                for a in work.get("authorships", [])
            ]
            author = "; ".join(x for x in authors[:8] if x)

            publication_date = work.get("publication_date") or str(
                work.get("publication_year") or ""
            )
            abstract = abstract_text(work.get("abstract_inverted_index"))
            oa = work.get("best_oa_location") or {}
            pdf_url = oa.get("pdf_url") or ""
            landing_url = oa.get("landing_page_url") or ""
            if pdf_url:
                open_access += 1

            existing = db.execute(
                "SELECT id FROM sources WHERE url=?",
                (url,)
            ).fetchone()

            if existing:
                source_id = existing[0]
            else:
                values = {
                    "title": title,
                    "author": author,
                    "source_type": work_type,
                    "url": url,
                    "publication_date": publication_date,
                    "language": "en",
                    "relevance_score": int(work.get("relevance_score") or 0),
                    "project_scope": "Linguaskill C2",
                    "content_role": "candidate"
                }
                values = {k: v for k, v in values.items() if k in source_cols}
                columns = list(values)
                sql = (
                    f"INSERT INTO sources ({','.join(columns)}) "
                    f"VALUES ({','.join('?' for _ in columns)})"
                )
                cur = db.execute(sql, [values[k] for k in columns])
                source_id = cur.lastrowid
                added += 1

            if abstract and "content_type" in content_cols:
                exists_abs = db.execute(
                    "SELECT 1 FROM source_contents "
                    "WHERE source_id=? AND content_type='abstract' LIMIT 1",
                    (source_id,)
                ).fetchone()

                if not exists_abs:
                    vals = {
                        "source_id": source_id,
                        "content_type": "abstract",
                        "content": abstract,
                        "retrieval_method": "OpenAlex API",
                        "captured_at": datetime.now().isoformat(timespec="seconds")
                    }
                    vals = {k:v for k,v in vals.items() if k in content_cols}
                    cols = list(vals)
                    db.execute(
                        f"INSERT INTO source_contents ({','.join(cols)}) "
                        f"VALUES ({','.join('?' for _ in cols)})",
                        [vals[k] for k in cols]
                    )
                    abstracts += 1

            metadata = {
                "openalex_id": work.get("id"),
                "doi": doi,
                "type": work_type,
                "year": work.get("publication_year"),
                "cited_by_count": work.get("cited_by_count"),
                "pdf_url": pdf_url or None,
                "landing_url": landing_url or None,
                "discovered_by": query
            }

            if "content_type" in content_cols:
                exists_meta = db.execute(
                    "SELECT 1 FROM source_contents "
                    "WHERE source_id=? AND content_type='discovery_metadata' LIMIT 1",
                    (source_id,)
                ).fetchone()
                if not exists_meta:
                    vals = {
                        "source_id": source_id,
                        "content_type": "discovery_metadata",
                        "content": json.dumps(metadata, ensure_ascii=False),
                        "retrieval_method": "OpenAlex API",
                        "captured_at": datetime.now().isoformat(timespec="seconds")
                    }
                    vals = {k:v for k,v in vals.items() if k in content_cols}
                    cols = list(vals)
                    db.execute(
                        f"INSERT INTO source_contents ({','.join(cols)}) "
                        f"VALUES ({','.join('?' for _ in cols)})",
                        [vals[k] for k in cols]
                    )

            discovered.append((
                source_id, work.get("publication_year"),
                work_type, title, bool(pdf_url)
            ))

        db.commit()
        time.sleep(0.25)

    db.commit()
    print("\n==============================")
    print("NOVAS FONTES:", added)
    print("RESUMOS SALVOS:", abstracts)
    print("FONTES COM PDF ABERTO:", open_access)
    print("REGISTROS ENCONTRADOS:", len(discovered))
    print("\nAMOSTRA:")
    for item in discovered[:15]:
        print(f"[{item[0]}] {item[1]} | {item[2]} | PDF={item[4]} | {item[3]}")

    print("\nTOTAL NO BANCO:", db.execute(
        "SELECT COUNT(*) FROM sources"
    ).fetchone()[0])
    print("INTEGRIDADE:", db.execute("PRAGMA integrity_check").fetchone()[0])
    db.close()

if __name__ == "__main__":
    main()
