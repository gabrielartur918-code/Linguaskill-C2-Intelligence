"""Testes do treino, num banco em memória. Rodar: python Engine/test_training.py"""

import sqlite3
import unittest
from datetime import date, timedelta

import training

QUESTION = {"skill": "reading", "task_type": "lacuna_aberta",
            "question": "It must ___ done.", "answer": "be", "explanation": "x"}


class TrainingTest(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.executescript(training.SCHEMA)
        self.day = date(2026, 12, 28)

    def answer(self, item_id, response, day):
        return training.answer_item(self.conn, {
            "item_id": item_id, "response": response,
            "confidence": 2, "seconds": 10}, today=day)

    def test_intervals_1_3_7_14_and_error(self):
        item = training.add_item(self.conn, QUESTION, today=self.day)["id"]
        day = self.day
        for gap in (1, 3, 7, 14, 14):
            result = self.answer(item, " BE. ", day)
            self.assertTrue(result["correct"])
            before = day + timedelta(days=gap - 1)
            day += timedelta(days=gap)
            self.assertEqual(result["due_date"], day.isoformat())
            self.assertIsNone(training.next_item(self.conn, before)["item"])
            self.assertEqual(training.next_item(self.conn, day)["item"]["id"], item)
        result = self.answer(item, "been", day)
        self.assertFalse(result["correct"])
        self.assertEqual(result["due_date"], (day + timedelta(days=1)).isoformat())

    def test_no_answer_key_and_no_double_answer(self):
        item = training.add_item(self.conn, QUESTION, today=self.day)["id"]
        self.assertNotIn("answer", training.next_item(self.conn, self.day)["item"])
        self.answer(item, "be", self.day)
        with self.assertRaises(ValueError):
            self.answer(item, "be", self.day)

    def test_unreviewed_does_not_count(self):
        item = training.add_item(self.conn, QUESTION, "ia", self.day)["id"]
        self.answer(item, "be", self.day)
        training.mark_reviewed(self.conn, {"item_id": item})
        self.assertEqual(training.next_item(self.conn, self.day)["attempts"], 0)
        self.answer(item, "be", self.day + timedelta(days=1))
        self.assertEqual(training.next_item(self.conn, self.day)["attempts"], 1)

    def test_error_type_only_on_wrong_answer(self):
        item = training.add_item(self.conn, QUESTION, today=self.day)["id"]
        wrong = self.answer(item, "is", self.day)["attempt_id"]
        training.set_error_type(self.conn, {"attempt_id": wrong, "error_type": "gramatica"})
        right = self.answer(item, "be", self.day + timedelta(days=1))["attempt_id"]
        with self.assertRaises(ValueError):
            training.set_error_type(self.conn, {"attempt_id": right, "error_type": "tempo"})

    def test_writing_keeps_every_version(self):
        base = {"session_id": "s1", "task_type": "essay", "seconds_elapsed": 60}
        training.save_writing(self.conn, {**base, "text": "one two"})
        second = training.save_writing(self.conn, {**base, "text": "one two  three\nfour"})
        self.assertEqual(second["word_count"], 4)
        history = training.writing_history(self.conn)
        self.assertEqual([v["word_count"] for v in history], [4, 2])


if __name__ == "__main__":
    unittest.main()
