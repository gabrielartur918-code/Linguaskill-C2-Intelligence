import sqlite3
import requests
import json

db = sqlite3.connect("Database/knowledge.db")

rows = db.execute("""
    SELECT id, title, description
    FROM sources
    WHERE selection_status = 'pending'
      AND project_scope = 'core_review'
      AND source_type = 'YouTube | CAMBRIDGE_LINGUASKILL'
    ORDER BY id
    LIMIT 5
""").fetchall()

for source_id, title, description in rows:
    prompt = f"""
Evaluate this source for a serious Linguaskill C2 learning intelligence system.

The project focuses on:
- Reading, Listening and Writing performance
- Advanced vocabulary, grammar and language mastery
- Evidence-based learning methods
- Practical strategies that improve real language ability

Do NOT reward a source merely for mentioning Cambridge or C2.
Distinguish useful methodology from exam practice, promotional content,
lists of vocabulary, and generic advice.

TITLE: {title}
DESCRIPTION: {description}

Return only valid JSON:
{{
  "relevance": 0,
  "role": "methodology | exam_strategy | language_knowledge | practice_material | generic | irrelevant",
  "reason": "One concise sentence",
  "confidence": "low | medium | high"
}}
"""

    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "llama3.2:1b",
                "prompt": prompt,
                "stream": False,
                "format": "json",
                "options": {"temperature": 0}
            },
            timeout=180
        )
        response.raise_for_status()
        result = json.loads(response.json()["response"])

        print(f"\nID: {source_id} | {title}")
        print(json.dumps(result, indent=2, ensure_ascii=False))

    except Exception as error:
        print(f"\nID: {source_id} | ERRO: {error}")

db.close()
