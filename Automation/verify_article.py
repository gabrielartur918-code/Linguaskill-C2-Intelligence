import sqlite3
import re
import requests
from pathlib import Path

db = sqlite3.connect("Database/knowledge.db")

text = db.execute("""
    SELECT content FROM source_contents
    WHERE source_id = 121 AND content_type = 'full_text'
""").fetchone()[0]

pages = re.split(r'\[PAGE (\d+)\]', text)
selected = []

for i in range(1, len(pages), 2):
    number = int(pages[i])
    if 13 <= number <= 19:
        selected.append(f"[PDF PAGE {number}]\n{pages[i+1]}")

article = "\n\n".join(selected)

prompt = """
You are an academic evidence analyst.

Analyze ONLY the supplied pages of this published research paper.
These pages contain empirical results, discussion, pedagogical
implications, limitations and conclusion.

Produce a rigorous factual report in English with these sections:

1. Main findings
2. Exact statistical results
3. Interpretation by the authors
4. Pedagogical implications explicitly proposed
5. Study limitations
6. Future research
7. Relevance to advanced English listening
8. Relevance to Cambridge Linguaskill C2: distinguish direct
evidence from cautious application and unsupported claims.

STRICT RULES:
- This is a completed empirical study. Never describe it as a planned study.
- Preserve every important numerical result accurately.
- Distinguish correlation, prediction and causation.
- Do not claim the study proves that an intervention improves listening.
- Do not claim it studied C2 learners or Linguaskill.
- Do not invent participant details absent from these pages.
- Cite the PDF page number for every statistical finding.
- If a detail is absent, explicitly say it is absent.
- Do not repeat the same conclusion in multiple sections.
- Do not invent references or statistics.

ARTICLE EXCERPT:
"""

print("Enviando páginas 13–19 ao Qwen...")

response = requests.post(
    "http://localhost:11434/api/generate",
    json={
        "model": "qwen2.5:3b",
        "prompt": prompt + article,
        "stream": False,
        "options": {"temperature": 0.05, "num_ctx": 8192}
    },
    timeout=600
)
response.raise_for_status()

analysis = response.json()["response"]

output = Path("Research Vault/Analysis/source_121_verified_analysis.txt")
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(analysis, encoding="utf-8")

db.execute("""
    INSERT INTO source_contents
        (source_id, content_type, content, retrieval_method)
    VALUES (121, 'verified_analysis', ?, 'Qwen2.5:3b - pages 13-19')
    ON CONFLICT(source_id, content_type)
    DO UPDATE SET
        content = excluded.content,
        retrieval_method = excluded.retrieval_method,
        captured_at = CURRENT_TIMESTAMP
""", (analysis,))

db.commit()
db.close()

print("\nANÁLISE CORRIGIDA SALVA.")
print(f"Caracteres: {len(analysis):,}")
print(f"Arquivo: {output}")
print("\n", analysis[:5000])
