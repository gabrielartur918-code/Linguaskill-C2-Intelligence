"""Grava o resultado de deep_c2_mastery.py no banco. Nada é apagado.

Chamado por: python Automation/deep_c2_mastery.py --gravar
"""

import json
import re
from contextlib import closing

import method_db

CACHE = method_db.BASE_DIR / "Automation" / "cache"
PRIORITY = {"SSS": 10, "SS": 8, "S": 6, "outros": 3}
SOURCE_TYPE = {"web": "web_deep", "pdf": "pdf", "youtube": "YouTube"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS method_details (
    method_id INTEGER PRIMARY KEY REFERENCES methods(id),
    run_id TEXT NOT NULL, tier TEXT NOT NULL, origin TEXT NOT NULL, why TEXT, who TEXT,
    minutes INTEGER, exam_part TEXT, measure TEXT, support TEXT NOT NULL DEFAULT '[]');
CREATE TABLE IF NOT EXISTS routine_blocks (
    id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT NOT NULL,
    phase TEXT NOT NULL CHECK (phase IN ('linguaskill', 'cpe')), weekday INTEGER NOT NULL,
    block TEXT NOT NULL, position INTEGER NOT NULL,
    method_id INTEGER NOT NULL REFERENCES methods(id), minutes INTEGER NOT NULL, note TEXT);
CREATE TABLE IF NOT EXISTS routine_log (
    day TEXT NOT NULL, routine_block_id INTEGER NOT NULL REFERENCES routine_blocks(id),
    done_at TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (day, routine_block_id));
CREATE TABLE IF NOT EXISTS c2_curriculum (
    id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT NOT NULL, skill TEXT NOT NULL,
    topic TEXT NOT NULL, explanation TEXT NOT NULL, examples TEXT NOT NULL,
    common_error TEXT, label TEXT NOT NULL, exam TEXT NOT NULL, sources TEXT NOT NULL,
    found INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS deep_sources (
    source_id INTEGER PRIMARY KEY REFERENCES sources(id), run_id TEXT NOT NULL,
    kind TEXT NOT NULL, read_as TEXT NOT NULL, summary TEXT NOT NULL);
"""


def store():
    result = json.loads((CACHE / "resultado.json").read_text(encoding="utf-8"))
    registry = json.loads((CACHE / "sources.json").read_text(encoding="utf-8"))
    run_id = result["run_id"]
    skills = {m["skill"] for m in result["methods"]}
    if not {"reading", "writing", "listening"} <= skills or not result["routine"]:
        raise SystemExit("Resultado incompleto (falta módulo ou rotina); banco não alterado.")

    print("Cópia de segurança:", method_db.copy_db("knowledge_pre_deep_c2_gravar"))
    with closing(method_db.connect(method_db.DB_PATH)) as conn:
        method_db.create_tables(method_db.DB_PATH)
        conn.executescript(SCHEMA)
        if conn.execute("SELECT 1 FROM method_details WHERE run_id = ?", (run_id,)).fetchone():
            raise SystemExit("Este resultado já foi gravado.")
        with conn:
            ids = {}

            def source(key):
                if key not in ids:
                    item = registry[key]
                    row = conn.execute("SELECT id FROM sources WHERE url = ?",
                                       (item["url"],)).fetchone()
                    ids[key] = row[0] if row else conn.execute(
                        """INSERT INTO sources (title, author, source_type, url, publication_date,
                               view_count, duration, project_scope, selection_status)
                           VALUES (?, ?, ?, ?, ?, ?, ?, 'deep_c2', 'collected')""",
                        (item["title"], item.get("channel"), SOURCE_TYPE[item["kind"]],
                         item["url"], item.get("published"), item.get("views"),
                         item.get("duration"))).lastrowid
                return ids[key]

            summaries = {k: v["summary"] for k, v in result["meta"].items()}
            for method in result["methods"]:
                for entry in method["support"]:
                    summaries.setdefault(entry["source_id"], entry["note"])
            for key, summary in summaries.items():
                conn.execute(
                    """INSERT OR IGNORE INTO deep_sources VALUES (?, ?, ?, ?, ?)""",
                    (source(key), run_id, registry[key]["kind"], registry[key]["read_as"], summary))

            old = [r[0] for r in conn.execute("SELECT id FROM methods WHERE status = 'active'")]
            method_ids = {}
            for method in result["methods"]:
                base = re.sub(r"[^a-z0-9]+", "-", method["key"].casefold()).strip("-") + "-c2"
                slug, n = base, 2
                while conn.execute("SELECT 1 FROM methods WHERE slug = ?", (slug,)).fetchone():
                    slug, n = f"{base}{n}", n + 1
                evidence = method["evidence"] + method["support"]
                urls = dict.fromkeys(registry[e["source_id"]]["url"] for e in evidence)
                notes = " ".join(
                    f"{'Apoia' if s['verdict'] == 'supports' else 'Contesta'}: {s['note']}"
                    for s in method["support"])
                method_id = conn.execute(
                    """INSERT INTO methods (slug, title, category, objective, procedure, frequency,
                           materials, evidence_level, evidence_summary, source_refs, priority, status)
                       VALUES (?, ?, ?, ?, ?, '', ?, ?, ?, ?, ?, 'active')""",
                    (slug, method["title"], method["skill"], method["objective"],
                     "\n".join(f"{i}. {s}" for i, s in enumerate(method["steps"], 1)),
                     method["materials"], method["tier"],
                     notes or ("A checagem de pesquisa ficou incompleta por limite de orçamento."
                               if method.get("unchecked") else
                               "Não encontrei pesquisa sobre este método nesta execução."),
                     "\n".join(urls), PRIORITY[method["tier"]])).lastrowid
                method_ids[method["key"]] = method_id
                support = [{**s, "url": registry[s["source_id"]]["url"]} for s in method["support"]]
                conn.execute("INSERT INTO method_details VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                             (method_id, run_id, method["tier"], method["origin"], method["why"],
                              method["who"], method["minutes"], method["exam_part"],
                              method["measure"], json.dumps(support, ensure_ascii=False)))
                for entry in evidence:
                    conn.execute(
                        "INSERT OR IGNORE INTO method_evidence (method_id, source_id, excerpt) "
                        "VALUES (?, ?, ?)",
                        (method_id, source(entry["source_id"]), entry["quote"]))

            for row in result["routine"]:
                conn.execute(
                    """INSERT INTO routine_blocks (run_id, phase, weekday, block, position,
                           method_id, minutes, note) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (run_id, row["phase"], row["weekday"], row["block"], row["position"],
                     method_ids[row["key"]], row["minutes"], row["note"]))

            for item in result["curriculum"]:
                sources = [{"url": registry[s["source_id"]]["url"],
                            "title": registry[s["source_id"]]["title"], "quote": s["quote"],
                            "id": source(s["source_id"])} for s in item["sources"]]
                conn.execute(
                    """INSERT INTO c2_curriculum (run_id, skill, topic, explanation, examples,
                           common_error, label, exam, sources, found)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (run_id, item["skill"], item["topic"], item["explanation"],
                     json.dumps(item["examples"], ensure_ascii=False), item["common_error"],
                     item["label"], item["exam"], json.dumps(sources, ensure_ascii=False),
                     item["found"]))

            conn.executemany("UPDATE methods SET status = 'archived' WHERE id = ?",
                             [(i,) for i in old])
        print("métodos novos:", len(method_ids), "| arquivados:", len(old),
              "| currículo:", len(result["curriculum"]), "| rotina:", len(result["routine"]))
        print("integridade:", conn.execute("PRAGMA integrity_check").fetchone()[0],
              "| chaves estrangeiras com erro:",
              len(conn.execute("PRAGMA foreign_key_check").fetchall()))
