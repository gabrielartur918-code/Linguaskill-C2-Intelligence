"""Banco da biblioteca de métodos offline: tabela de evidências e cópias de segurança."""

import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "Database" / "knowledge.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS method_evidence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    method_id INTEGER NOT NULL REFERENCES methods(id),
    source_id INTEGER NOT NULL REFERENCES sources(id),
    excerpt TEXT NOT NULL,  -- trecho copiado literalmente do texto da fonte
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (method_id, source_id, excerpt)
);
"""


def connect(db_path):
    # mode=rw: nunca cria um banco vazio por engano
    uri = Path(db_path).resolve().as_uri() + "?mode=rw"
    return sqlite3.connect(uri, uri=True)


def copy_db(prefix, source=DB_PATH):
    """Copia o banco para Backups/ e confirma que a cópia abre."""
    target = BASE_DIR / "Backups" / f"{prefix}_{datetime.now():%Y%m%d_%H%M%S}.db"
    target.parent.mkdir(exist_ok=True)
    if target.exists():
        raise FileExistsError(target)
    with closing(connect(source)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)
    with closing(connect(target)) as check:
        if check.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError(f"Cópia com problema: {target}")
    return target


def create_tables(db_path):
    with closing(connect(db_path)) as conn:
        conn.executescript(SCHEMA)
