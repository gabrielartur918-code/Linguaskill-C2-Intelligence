"""Dados das quatro abas: rotina de hoje, currículo, fontes e resumos."""

import json
from datetime import date

LINGUASKILL_DATE = date(2027, 2, 1)


def rows(conn, sql, params=()):
    cursor = conn.execute(sql, params)
    names = [c[0] for c in cursor.description]
    return [dict(zip(names, row)) for row in cursor.fetchall()]


def exists(conn, table):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE name = ?", (table,)).fetchone()


def today(conn, day=None):
    day = day or date.today()
    phase = "linguaskill" if day <= LINGUASKILL_DATE else "cpe"
    result = {"date": day.isoformat(), "phase": phase, "items": [], "methods": [],
              "days_left": (LINGUASKILL_DATE - day).days}
    if not exists(conn, "routine_blocks"):
        return result
    result["items"] = rows(conn, """
        SELECT b.id, b.block, b.minutes, b.note, b.method_id,
               EXISTS (SELECT 1 FROM routine_log l
                       WHERE l.routine_block_id = b.id AND l.day = ?) AS done
        FROM routine_blocks b
        WHERE b.phase = ? AND b.weekday = ?
          AND b.run_id = (SELECT MAX(run_id) FROM routine_blocks)
        ORDER BY b.position, b.id""", (day.isoformat(), phase, day.weekday()))
    methods = rows(conn, """
        SELECT m.id, m.title, m.category AS skill, m.objective, m.procedure, m.materials,
               m.evidence_summary, m.source_refs, d.tier, d.origin, d.why, d.who,
               d.exam_part, d.measure, d.minutes
        FROM methods m JOIN method_details d ON d.method_id = m.id
        WHERE m.status = 'active' ORDER BY m.priority DESC, m.id""")
    result["methods"] = methods
    return result


def check(conn, data):
    block_id, done = data.get("id"), data.get("done")
    if not isinstance(block_id, int) or not isinstance(done, bool):
        raise ValueError("Pedido inválido")
    if not conn.execute("SELECT 1 FROM routine_blocks WHERE id = ?", (block_id,)).fetchone():
        raise ValueError("Item não encontrado")
    day = date.today().isoformat()
    if done:
        conn.execute("INSERT OR IGNORE INTO routine_log (day, routine_block_id) VALUES (?, ?)",
                     (day, block_id))
    else:
        # desmarcar é a única remoção: desfaz um clique de hoje
        conn.execute("DELETE FROM routine_log WHERE day = ? AND routine_block_id = ?",
                     (day, block_id))
    return {"ok": True}


def curriculum(conn):
    if not exists(conn, "c2_curriculum"):
        return []
    items = rows(conn, """SELECT * FROM c2_curriculum
        WHERE run_id = (SELECT MAX(run_id) FROM c2_curriculum) ORDER BY id""")
    for item in items:
        item["examples"] = json.loads(item["examples"])
        item["sources"] = json.loads(item["sources"])
    return items


def sources(conn):
    if not exists(conn, "deep_sources"):
        return []
    found = rows(conn, """SELECT s.title, s.url, s.author, d.kind, d.read_as, d.summary,
            '' AS skill
        FROM deep_sources d JOIN sources s ON s.id = d.source_id""")
    videos = rows(conn, """SELECT title, url, author, 'youtube' AS kind,
            'título e descrição (busca anterior)' AS read_as, ai_reason AS summary,
            ai_role AS skill
        FROM sources WHERE selection_status = 'selected' AND source_type LIKE 'YouTube%'
          AND id NOT IN (SELECT source_id FROM deep_sources)""")
    # área da fonte = áreas dos métodos que a citam
    skills = {}
    for row in conn.execute("""SELECT s.url, m.category FROM method_evidence e
            JOIN methods m ON m.id = e.method_id JOIN sources s ON s.id = e.source_id
            WHERE m.status = 'active'"""):
        skills.setdefault(row[0], set()).add(row[1])
    for item in found:
        item["skill"] = " ".join(sorted(skills.get(item["url"], ())))
    return found + videos


def notes(conn):
    if not exists(conn, "my_notes"):
        return []
    return rows(conn, """SELECT title, skill, content, imported_at FROM my_notes
        WHERE id IN (SELECT MAX(id) FROM my_notes GROUP BY path)
        ORDER BY skill, title""")
