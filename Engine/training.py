"""Treino da Fase 2: tabelas, revisão espaçada e histórico do Writing.

Para criar as tabelas no banco: python Engine/training.py
"""

import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "Database" / "knowledge.db"

ERROR_TYPES = (
    "palavra_desconhecida",
    "nao_reconheci_no_audio",
    "gramatica",
    "interpretacao",
    "tempo",
)

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    skill TEXT NOT NULL,
    task_type TEXT NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    explanation TEXT NOT NULL DEFAULT '',
    origin TEXT NOT NULL CHECK (origin IN ('manual', 'ia')),
    reviewed INTEGER NOT NULL DEFAULT 0 CHECK (reviewed IN (0, 1)),
    knowledge_id INTEGER REFERENCES knowledge(id),
    due_date TEXT NOT NULL,
    streak INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL REFERENCES items(id),
    done_at TEXT NOT NULL,
    correct INTEGER NOT NULL CHECK (correct IN (0, 1)),
    seconds INTEGER NOT NULL,
    confidence INTEGER NOT NULL CHECK (confidence IN (1, 2, 3)),
    error_type TEXT CHECK (error_type IN ({", ".join(f"'{e}'" for e in ERROR_TYPES)})),
    -- 1 se a questão já estava revisada quando foi respondida
    counted INTEGER NOT NULL CHECK (counted IN (0, 1))
);

CREATE TABLE IF NOT EXISTS writing_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    task_type TEXT NOT NULL CHECK (task_type IN ('email', 'essay')),
    prompt TEXT NOT NULL DEFAULT '',
    text TEXT NOT NULL,
    word_count INTEGER NOT NULL,
    seconds_elapsed INTEGER NOT NULL,
    saved_at TEXT NOT NULL
);
"""


INTERVALS = (1, 3, 7, 14)  # dias até a próxima revisão, por acertos seguidos
WRITING_TYPES = ("email", "essay")


def next_due(streak, correct, today):
    """Devolve (novos acertos seguidos, nova data). Erro volta para 1 dia."""
    if not correct:
        return 0, today + timedelta(days=INTERVALS[0])
    streak += 1
    days = INTERVALS[min(streak, len(INTERVALS)) - 1]
    return streak, today + timedelta(days=days)


def normalize(text):
    text = text.replace("\u2019", "'").casefold()
    return " ".join(text.split()).strip(" .!?;:,\"")


def is_correct(response, answer):
    """O gabarito pode ter várias respostas aceitas, separadas por |."""
    accepted = {normalize(a) for a in answer.split("|")}
    return normalize(response) in accepted - {""}


def _text(data, key, required=True):
    value = data.get(key, "")
    if not isinstance(value, str) or (required and not value.strip()):
        raise ValueError(f"Campo obrigatório: {key}")
    return value.strip()


def _int(data, key, low, high):
    value = data.get(key)
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"Valor inválido: {key}")
    return value


def add_item(conn, data, origin="manual", today=None):
    """Questão digitada por Gabriel entra revisada; a de IA, não revisada."""
    today = today or date.today()
    cursor = conn.execute(
        """INSERT INTO items (skill, task_type, question, answer, explanation,
                              origin, reviewed, due_date)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (_text(data, "skill"), _text(data, "task_type"), _text(data, "question"),
         _text(data, "answer"), _text(data, "explanation", required=False),
         origin, int(origin == "manual"), today.isoformat()),
    )
    return {"id": cursor.lastrowid}


def next_item(conn, today=None):
    """Próxima questão vencida (sem o gabarito) e os números do treino."""
    today = (today or date.today()).isoformat()
    row = conn.execute(
        """SELECT id, skill, task_type, question, origin, reviewed FROM items
           WHERE due_date <= ? ORDER BY due_date, id LIMIT 1""",
        (today,),
    ).fetchone()
    keys = ("id", "skill", "task_type", "question", "origin", "reviewed")

    def one(sql, *args):
        return conn.execute(sql, args).fetchone()[0]

    return {
        "item": dict(zip(keys, row)) if row else None,
        "due": one("SELECT COUNT(*) FROM items WHERE due_date <= ?", today),
        "total": one("SELECT COUNT(*) FROM items"),
        "next_date": one("SELECT MIN(due_date) FROM items WHERE due_date > ?", today),
        "attempts": one("SELECT COUNT(*) FROM attempts WHERE counted = 1"),
        "correct": one("SELECT COALESCE(SUM(correct), 0) FROM attempts WHERE counted = 1"),
    }


def answer_item(conn, data, today=None):
    today = today or date.today()
    item_id = _int(data, "item_id", 1, 10**12)
    response = _text(data, "response")
    confidence = _int(data, "confidence", 1, 3)
    seconds = _int(data, "seconds", 0, 86400)

    row = conn.execute(
        "SELECT answer, explanation, streak, due_date, reviewed FROM items WHERE id = ?",
        (item_id,),
    ).fetchone()
    if row is None:
        raise ValueError("Questão não encontrada")
    answer, explanation, streak, due, reviewed = row
    if due > today.isoformat():
        raise ValueError("Essa questão já foi respondida; ainda não venceu")

    correct = is_correct(response, answer)
    streak, new_due = next_due(streak, correct, today)
    conn.execute("UPDATE items SET streak = ?, due_date = ? WHERE id = ?",
                 (streak, new_due.isoformat(), item_id))
    cursor = conn.execute(
        """INSERT INTO attempts (item_id, done_at, correct, seconds, confidence, counted)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (item_id, datetime.now().isoformat(timespec="seconds"), int(correct),
         seconds, confidence, reviewed),
    )
    return {"attempt_id": cursor.lastrowid, "correct": correct,
            "answer": answer.split("|")[0], "explanation": explanation,
            "due_date": new_due.isoformat()}


def set_error_type(conn, data):
    error_type = data.get("error_type")
    if error_type not in ERROR_TYPES:
        raise ValueError("Tipo de erro inválido")
    cursor = conn.execute(
        "UPDATE attempts SET error_type = ? WHERE id = ? AND correct = 0",
        (error_type, _int(data, "attempt_id", 1, 10**12)),
    )
    if not cursor.rowcount:
        raise ValueError("Tentativa errada não encontrada")
    return {"success": True}


def mark_reviewed(conn, data):
    cursor = conn.execute("UPDATE items SET reviewed = 1 WHERE id = ?",
                          (_int(data, "item_id", 1, 10**12),))
    if not cursor.rowcount:
        raise ValueError("Questão não encontrada")
    return {"success": True}


def save_writing(conn, data):
    """Cada salvamento é uma linha nova; nada é sobrescrito."""
    task_type = data.get("task_type")
    if task_type not in WRITING_TYPES:
        raise ValueError("task_type deve ser email ou essay")
    text = _text(data, "text")
    words = len(text.split())
    cursor = conn.execute(
        """INSERT INTO writing_versions (session_id, task_type, prompt, text,
                                         word_count, seconds_elapsed, saved_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (_text(data, "session_id"), task_type, _text(data, "prompt", required=False),
         text, words, _int(data, "seconds_elapsed", 0, 10**7),
         datetime.now().isoformat(timespec="seconds")),
    )
    return {"id": cursor.lastrowid, "word_count": words}


def writing_history(conn):
    keys = ("id", "session_id", "task_type", "prompt", "text",
            "word_count", "seconds_elapsed", "saved_at")
    rows = conn.execute(
        f"SELECT {', '.join(keys)} FROM writing_versions ORDER BY id DESC LIMIT 100")
    return [dict(zip(keys, row)) for row in rows]


def create_tables(db_path=DB_PATH):
    # mode=rw: nunca cria um banco vazio por engano
    uri = Path(db_path).resolve().as_uri() + "?mode=rw"
    with closing(sqlite3.connect(uri, uri=True)) as conn:
        conn.executescript(SCHEMA)


if __name__ == "__main__":
    create_tables()
    print("Tabelas prontas:", DB_PATH)
