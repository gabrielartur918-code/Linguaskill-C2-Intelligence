import sqlite3
import json
import urllib.request
import urllib.error
import sys
import re
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DB = BASE / "Database" / "knowledge.db"
MODEL = "qwen2.5:3b"
CHUNK_SIZE = 9000
OVERLAP = 400
TIMEOUT = 600
MAX_ATTEMPTS = 2

def normalize(text):
    return re.sub(r"\s+", " ", re.sub(r"-\s+", "", text)).strip().lower()

def extract_passage(original, phrase, window=350):
    normalized = normalize(original)
    target = normalize(phrase)
    pos = normalized.find(target)
    if not target or pos < 0:
        return None
    return normalized[max(0, pos-window):min(len(normalized), pos+len(target)+window)], pos

def analyze(source_id):
    db = sqlite3.connect(DB)
    row = db.execute("""
        SELECT content FROM source_contents
        WHERE source_id=? AND content_type='full_text'
        LIMIT 1
    """, (source_id,)).fetchone()

    if not row:
        print("Texto integral não encontrado.")
        db.close()
        return

    original = row[0]
    chunks = [
        original[i:i+CHUNK_SIZE]
        for i in range(0, len(original), CHUNK_SIZE-OVERLAP)
    ]

    schema = {
        "type": "object",
        "properties": {
            "claims": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "claim": {"type": "string"},
                        "search_phrase": {"type": "string"},
                        "location": {"type": "string"}
                    },
                    "required": ["claim", "search_phrase", "location"]
                }
            }
        },
        "required": ["claims"]
    }

    output = BASE / "Research Vault" / "Analysis" / f"source_{source_id}_evidence.json"
    output.parent.mkdir(parents=True, exist_ok=True)

    for index, chunk in enumerate(chunks):
        prompt = f"""
Extraia no máximo 6 evidências substantivas deste texto.
Priorize resultados, dados quantitativos, métodos, limitações e conclusões.
Ignore referências bibliográficas e afirmações genéricas.
Não invente dados nem transforme correlação em causalidade.
search_phrase deve ser uma sequência literal de 4 a 10 palavras consecutivas.
Retorne JSON conforme o esquema.

TEXTO:
{chunk}
"""

        payload = json.dumps({
            "model": MODEL,
            "prompt": prompt,
            "format": schema,
            "stream": False,
            "options": {"temperature": 0.1, "num_ctx": 12288}
        }).encode("utf-8")

        request = urllib.request.Request(
            "http://localhost:11434/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"}
        )

        success = False

        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                    result = json.loads(response.read().decode("utf-8"))

                analysis = json.loads(result["response"])
                inserted = 0

                for item in analysis.get("claims", []):
                    claim = item.get("claim", "").strip()
                    phrase = item.get("search_phrase", "").strip()

                    if not claim or not phrase:
                        continue

                    passage = extract_passage(chunk, phrase)
                    if not passage:
                        continue

                    excerpt, local_offset = passage
                    offset = index * (CHUNK_SIZE - OVERLAP) + local_offset

                    cursor = db.execute("""
                        INSERT INTO extracted_evidence
                        (source_id, claim, source_excerpt, location,
                         source_offset, verification_status)
                        SELECT ?, ?, ?, ?, ?, 'located'
                        WHERE NOT EXISTS (
                            SELECT 1 FROM extracted_evidence
                            WHERE source_id=? AND claim=?
                        )
                    """, (
                        source_id, claim, excerpt,
                        item.get("location", ""), offset,
                        source_id, claim
                    ))

                    inserted += cursor.rowcount

                db.commit()
                success = True
                print(
                    f"Bloco {index+1}/{len(chunks)} salvo: "
                    f"{inserted} novas evidências.",
                    flush=True
                )
                break

            except Exception as error:
                db.rollback()
                print(
                    f"Bloco {index+1}: tentativa {attempt}/{MAX_ATTEMPTS} "
                    f"falhou: {error}",
                    flush=True
                )
                if attempt < MAX_ATTEMPTS:
                    time.sleep(5)

        if not success:
            print(f"Bloco {index+1} não processado.", flush=True)

    rows = db.execute("""
        SELECT claim, source_excerpt, location, source_offset,
               verification_status
        FROM extracted_evidence
        WHERE source_id=?
        ORDER BY source_offset
    """, (source_id,)).fetchall()

    results = [
        {
            "source_id": source_id,
            "claim": r[0],
            "source_excerpt": r[1],
            "location": r[2],
            "offset": r[3],
            "verified": False
        }
        for r in rows
    ]

    output.write_text(
        json.dumps(results, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("\nANÁLISE CONCLUÍDA")
    print("Total de evidências no banco:", len(results))
    print("Arquivo:", output)
    db.close()

if __name__ == "__main__":
    analyze(int(sys.argv[1]) if len(sys.argv) > 1 else 121)
