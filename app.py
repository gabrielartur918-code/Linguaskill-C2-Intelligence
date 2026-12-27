
import json
import sqlite3
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from http.server import HTTPServer, SimpleHTTPRequestHandler

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "Database" / "knowledge.db"


class Handler(SimpleHTTPRequestHandler):

    def send_json(self, data, status=200):
        response = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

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

        if path == "/":
            self.path = "/Interface/index.html"

        return super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path

        if path != "/api/sources":
            return self.send_json({"error": "Endpoint not found"}, 404)

        try:
            length = int(self.headers.get("Content-Length", 0))

            if length <= 0 or length > 100000:
                return self.send_json({"error": "Invalid request size"}, 400)

            data = json.loads(self.rfile.read(length).decode("utf-8"))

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
    server = HTTPServer(("localhost", 8000), Handler)

    print("LINGUASKILL C2 INTELLIGENCE", flush=True)
    print("Servidor iniciado!", flush=True)
    print("http://localhost:8000", flush=True)

    server.serve_forever()
