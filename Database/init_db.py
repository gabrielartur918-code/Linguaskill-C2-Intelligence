import sqlite3
from pathlib import Path

base = Path(__file__).resolve().parent.parent
db_path = base / "Database" / "knowledge.db"

db = sqlite3.connect(db_path)
cursor = db.cursor()

cursor.executescript("""
CREATE TABLE IF NOT EXISTS sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT,
    source_type TEXT,
    url TEXT,
    publication_date TEXT,
    date_added TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS knowledge (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    summary TEXT NOT NULL,
    practical_application TEXT,
    evidence TEXT,
    limitations TEXT,
    priority INTEGER DEFAULT 0,
    status TEXT DEFAULT 'pending',
    source_id INTEGER,
    date_added TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (source_id) REFERENCES sources(id)
);

CREATE TABLE IF NOT EXISTS alternatives (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    knowledge_id INTEGER NOT NULL,
    description TEXT NOT NULL,
    best_context TEXT,
    FOREIGN KEY (knowledge_id) REFERENCES knowledge(id)
);
""")

db.commit()
db.close()

print("Knowledge database created successfully!")
