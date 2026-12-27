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


def create_tables(db_path=DB_PATH):
    # mode=rw: nunca cria um banco vazio por engano
    uri = Path(db_path).resolve().as_uri() + "?mode=rw"
    with closing(sqlite3.connect(uri, uri=True)) as conn:
        conn.executescript(SCHEMA)


if __name__ == "__main__":
    create_tables()
    print("Tabelas prontas:", DB_PATH)
