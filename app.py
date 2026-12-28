
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.parse import urlparse
from http.server import HTTPServer, BaseHTTPRequestHandler

from Engine import study, training

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "Database" / "knowledge.db"

TRAINING_GET = {
    "/api/train/next": training.next_item,
    "/api/writing/history": training.writing_history,
    "/api/hoje": study.today,
    "/api/curriculo": study.curriculum,
    "/api/fontes": study.sources,
    "/api/resumos": study.notes,
}
TRAINING_POST = {
    "/api/train/items": training.add_item,
    "/api/train/answer": training.answer_item,
    "/api/train/error": training.set_error_type,
    "/api/train/review": training.mark_reviewed,
    "/api/writing/save": training.save_writing,
    "/api/hoje/check": study.check,
}

# Só estes arquivos podem ser entregues pelo servidor.
ESTUDO_PATH = BASE_DIR / "dados-estudo.json"

PAGES = {
    "/": BASE_DIR / "Interface" / "painel.html",
    "/Interface/index.html": BASE_DIR / "Interface" / "index.html",
    "/treino": BASE_DIR / "Interface" / "treino.html",
    "/escrita": BASE_DIR / "Interface" / "escrita.html",
}


class Handler(BaseHTTPRequestHandler):

    def send_body(self, body, content_type, status=200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def send_json(self, data, status=200):
        response = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_body(response, "application/json; charset=utf-8", status)

    def local_hosts(self):
        port = self.server.server_address[1]
        return {f"127.0.0.1:{port}", f"localhost:{port}"}

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if self.headers.get("Host") not in self.local_hosts():
            return self.send_json({"error": "Forbidden"}, 403)

        path = urlparse(self.path).path

        if path in TRAINING_GET:
            try:
                with closing(sqlite3.connect(DB_PATH)) as conn, conn:
                    return self.send_json(TRAINING_GET[path](conn))
            except sqlite3.Error as error:
                return self.send_json({"error": str(error)}, 500)

        if path == "/api/estudo":
            # Somente leitura: entrega exatamente dados-estudo.json.
            try:
                data = json.loads(ESTUDO_PATH.read_text(encoding="utf-8"))
                return self.send_json(data)
            except (OSError, json.JSONDecodeError) as error:
                return self.send_json({"error": str(error)}, 500)

        if path.startswith("/api/"):
            try:
                with sqlite3.connect(DB_PATH) as conn:
                    conn.row_factory = sqlite3.Row

                    if path == "/api/stats":
                        sources = conn.execute(
                            "SELECT COUNT(*) FROM sources"
                        ).fetchone()[0]

                        knowledge = conn.execute(
                            "SELECT COUNT(*) FROM knowledge WHERE status='active'"
                        ).fetchone()[0]

                        return self.send_json({
                            "sources": sources,
                            "knowledge": knowledge
                        })

                    if path == "/api/sources":
                        rows = conn.execute(
                            "SELECT * FROM sources ORDER BY id DESC"
                        ).fetchall()
                        return self.send_json([dict(row) for row in rows])

                    if path == "/api/methods":
                        rows = conn.execute("""
                            SELECT id, slug, title, category, objective,
                                   procedure, frequency, materials,
                                   evidence_summary, source_refs, priority
                            FROM methods
                            WHERE status = 'active'
                            ORDER BY priority DESC, id
                        """).fetchall()
                        return self.send_json([dict(row) for row in rows])

                    if path == "/api/knowledge":
                        rows = conn.execute("""
                            SELECT id, title, category, summary,
                                   practical_application, evidence,
                                   limitations, priority, source_id
                            FROM knowledge
                            WHERE status = 'active'
                            ORDER BY priority DESC, id
                        """).fetchall()
                        return self.send_json([dict(row) for row in rows])

                return self.send_json({"error": "Endpoint not found"}, 404)

            except sqlite3.Error as error:
                return self.send_json({"error": str(error)}, 500)

        if path == "/favicon.ico":
            return self.send_body(b"", "image/x-icon", 204)

        page = PAGES.get(path)
        if page is None:
            return self.send_json({"error": "Not found"}, 404)

        return self.send_body(page.read_bytes(), "text/html; charset=utf-8")

    def do_POST(self):
        if self.headers.get("Host") not in self.local_hosts():
            return self.send_json({"error": "Forbidden"}, 403)

        origin = self.headers.get("Origin")
        if origin and origin not in {f"http://{h}" for h in self.local_hosts()}:
            return self.send_json({"error": "Forbidden"}, 403)

        if self.headers.get_content_type() != "application/json":
            return self.send_json({"error": "Content-Type must be application/json"}, 415)

        path = urlparse(self.path).path

        if path != "/api/sources" and path not in TRAINING_POST:
            return self.send_json({"error": "Endpoint not found"}, 404)

        try:
            length = int(self.headers.get("Content-Length", 0))

            if length <= 0 or length > 100000:
                return self.send_json({"error": "Invalid request size"}, 400)

            data = json.loads(self.rfile.read(length).decode("utf-8"))

            if not isinstance(data, dict):
                return self.send_json({"error": "Invalid JSON"}, 400)

            if path in TRAINING_POST:
                try:
                    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
                        result = TRAINING_POST[path](conn, data)
                except ValueError as error:
                    return self.send_json({"error": str(error)}, 400)
                return self.send_json(result)

            title = str(data.get("title", "")).strip()

            if not title:
                return self.send_json({"error": "Title is required"}, 400)

            with sqlite3.connect(DB_PATH) as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO sources
                    (title, author, source_type, url, publication_date)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        title,
                        data.get("author"),
                        data.get("source_type"),
                        data.get("url"),
                        data.get("publication_date")
                    )
                )

                source_id = cursor.lastrowid

            return self.send_json({
                "success": True,
                "id": source_id,
                "title": title
            }, 201)

        except (json.JSONDecodeError, UnicodeDecodeError):
            return self.send_json({"error": "Invalid JSON"}, 400)

        except (sqlite3.Error, ValueError) as error:
            return self.send_json({"error": str(error)}, 500)


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8000), Handler)

    print("LINGUASKILL C2 INTELLIGENCE", flush=True)
    print("Servidor iniciado!", flush=True)
    print("http://localhost:8000", flush=True)

    server.serve_forever()
