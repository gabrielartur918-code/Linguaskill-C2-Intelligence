import sqlite3
import requests
import json
import re

DB = "Database/knowledge.db"
MODEL = "llama3.2:1b"

def evaluate(title, description):
    prompt = f"""
You are a strict evaluator of educational sources.

PROJECT:
A high-quality intelligence system for reaching C2 English proficiency
and excelling in Cambridge Linguaskill Reading, Listening and Writing.

VALUE:
- Specific, applicable exam strategies.
- Effective methods supported by evidence.
- Advanced vocabulary, grammar and language mastery.
- Practical methods that improve actual ability.

DO NOT reward:
- Generic motivational advice.
- Promotional content.
- Collections of exercises or practice-only videos.
- Lists of words without a learning method.

A source can be useful even if it concerns C1, IELTS, TOEFL or general
second-language acquisition, provided its knowledge transfers to C2.

Evaluate ONLY what the title and description support.
Do not invent content. If evidence is insufficient, use low confidence.

TITLE: {title}

DESCRIPTION:
{description[:3500]}

Return valid JSON:
{{
  "relevance": 0,
  "role": "methodology",
  "reason": "One concise sentence",
  "confidence": "low"
}}

Allowed roles:
methodology, exam_strategy, language_knowledge,
practice_material, generic, irrelevant
"""

    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": MODEL,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0,
                "num_predict": 160
            }
        },
        timeout=180
    )
    response.raise_for_status()
    result = json.loads(response.json()["response"])

    if not isinstance(result.get("relevance"), int):
        raise ValueError("Relevance inválida")

    if result["role"] not in {
        "methodology", "exam_strategy", "language_knowledge",
        "practice_material", "generic", "irrelevant"
    }:
        raise ValueError("Role inválido")

    if result.get("confidence") not in {"low", "medium", "high"}:
        raise ValueError("Confidence inválida")

    return result


db = sqlite3.connect(DB)

rows = db.execute("""
    SELECT id, title, description
    FROM sources
    WHERE selection_status = 'pending'
      AND project_scope = 'core_review'
      AND ai_relevance IS NULL
    ORDER BY id
""").fetchall()

print("FONTES PARA AVALIAR:", len(rows))

for source_id, title, description in rows:
    try:
        result = evaluate(title, description or "")

        db.execute("""
            UPDATE sources
            SET ai_relevance = ?,
                ai_role = ?,
                ai_reason = ?,
                ai_confidence = ?
            WHERE id = ?
        """, (
            result["relevance"],
            result["role"],
            result["reason"],
            result["confidence"],
            source_id
        ))

        db.commit()

        print(
            f'{source_id} | {result["relevance"]}/100 | '
            f'{result["role"]} | {result["confidence"]}'
        )

    except Exception as error:
        print(f"{source_id} | ERRO: {error}")

db.close()
print("AVALIAÇÃO CONCLUÍDA.")
