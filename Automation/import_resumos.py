"""Importa seus resumos de Meus_Resumos/{Writing,Reading,Listening}/ (.txt ou .md).

python Automation/import_resumos.py

Nada vai para a internet. Rodar de novo não duplica; arquivo alterado vira versão nova
e a versão antiga continua no banco.
"""

import hashlib
from contextlib import closing

import method_db

FOLDER = method_db.BASE_DIR / "Meus_Resumos"
SKILLS = ("Writing", "Reading", "Listening")
SCHEMA = """
CREATE TABLE IF NOT EXISTS my_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT, path TEXT NOT NULL, skill TEXT NOT NULL,
    title TEXT NOT NULL, content TEXT NOT NULL, sha256 TEXT NOT NULL,
    imported_at TEXT DEFAULT CURRENT_TIMESTAMP);
"""


def read_notes(folder=FOLDER):
    for skill in SKILLS:
        for path in sorted((folder / skill).glob("*")):
            if path.suffix.casefold() not in (".txt", ".md") or not path.is_file():
                continue
            raw = path.read_bytes()
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = raw.decode("cp1252", errors="replace")  # Bloco de Notas antigo
            yield f"{skill}/{path.name}", skill.casefold(), path.stem, text


def import_notes(db_path=method_db.DB_PATH, folder=FOLDER):
    notes = list(read_notes(folder))
    if not notes:
        print(f"Nenhum .txt ou .md em {folder}. Nada mudou.")
        return 0
    with closing(method_db.connect(db_path)) as conn:
        conn.executescript(SCHEMA)
        added = []
        for path, skill, title, text in notes:
            sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
            last = conn.execute("SELECT sha256 FROM my_notes WHERE path = ? ORDER BY id DESC",
                                (path,)).fetchone()
            if not last or last[0] != sha:
                added.append((path, skill, title, text, sha))
        if added:
            if db_path == method_db.DB_PATH:
                print("Cópia de segurança:", method_db.copy_db("knowledge_pre_resumos"))
            with conn:
                conn.executemany("INSERT INTO my_notes (path, skill, title, content, sha256) "
                                 "VALUES (?, ?, ?, ?, ?)", added)
    print(f"{len(added)} importado(s), {len(notes) - len(added)} sem mudança.")
    return len(added)


if __name__ == "__main__":
    import_notes()
