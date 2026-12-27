"""Testes sem rede e sem custo. Rodar: python Automation/test_methods.py"""

import sqlite3
import unittest

import collect_tavily
import method_db
import synthesize_methods as s

SOURCE_TEXT = "Write the sentence by hand.\nThen compare it   with the original text."


class MethodsTest(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        real = sqlite3.connect(f"{method_db.DB_PATH.as_uri()}?mode=ro", uri=True)
        for table in ("sources", "source_contents", "methods"):
            self.conn.execute(real.execute(
                "SELECT sql FROM sqlite_master WHERE name = ?", (table,)).fetchone()[0])
        real.close()
        self.conn.executescript(method_db.SCHEMA)

    def test_locate_returns_the_source_text_or_nothing(self):
        found = s.locate("Then compare it with the original text.", SOURCE_TEXT)
        self.assertEqual(found, "Then compare it   with the original text.")
        self.assertIn(found, SOURCE_TEXT)
        self.assertIsNone(s.locate("Then compare it with the model text.", SOURCE_TEXT))
        self.assertIsNone(s.locate("by hand.", SOURCE_TEXT))  # curto demais

    def test_save_skips_duplicates_and_short_pages(self):
        page = {"url": "https://www.example.com/a/", "title": "A", "raw_content": "x " * 300}
        self.assertEqual(len(collect_tavily.save_results(self.conn, [page])), 1)
        again = {**page, "url": "http://example.com/a"}
        short = {**page, "url": "https://example.com/b", "raw_content": "menu"}
        self.assertEqual(collect_tavily.save_results(self.conn, [again, short]), [])

    def test_method_needs_evidence_and_enters_pending(self):
        passages = [{"excerpt": "abc", "source_id": 1, "url": "u", "origin": "relato_praticante"}]
        method = {"slug": "Copy Work", "title": "t", "objective": "o", "steps": ["a", "b"],
                  "frequency": "f", "materials": "m", "limitations": "l",
                  "priority": 99, "passage_ids": [7]}
        self.assertIsNone(s.save_method(self.conn, "writing", method, passages))
        method["passage_ids"] = [1, 1]
        self.assertIsNotNone(s.save_method(self.conn, "writing", method, passages))
        self.assertIsNone(s.save_method(self.conn, "writing", method, passages))  # slug repetido
        row = self.conn.execute(
            "SELECT slug, status, evidence_level, priority, procedure FROM methods").fetchone()
        self.assertEqual(row, ("copy-work", "pending", "relato de praticante", 10, "1. a\n2. b"))


if __name__ == "__main__":
    unittest.main()
