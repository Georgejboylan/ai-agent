"""Tests for Bolt's JSON memory (including corrupt-file safety)."""

import json
import tempfile
import unittest
from pathlib import Path

from bolt.memory import Memory, default_data


class TestMemory(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "memory.json"
        self.memory = Memory(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_file_gives_defaults(self):
        self.assertEqual(self.memory.get_name(), None)
        self.assertEqual(self.memory.all_facts(), {})

    def test_set_and_get_name_persists(self):
        self.memory.set_name("George")
        again = Memory(self.path)
        self.assertEqual(again.get_name(), "George")

    def test_remember_and_recall_fact(self):
        self.memory.remember_fact("favourite team", "Fulham")
        self.assertEqual(self.memory.recall_fact("favourite team"), "Fulham")
        self.assertEqual(self.memory.recall_fact("FAVOURITE TEAM"), "Fulham")

    def test_forget_fact(self):
        self.memory.remember_fact("team", "Fulham")
        self.assertTrue(self.memory.forget_fact("team"))
        self.assertIsNone(self.memory.recall_fact("team"))
        self.assertFalse(self.memory.forget_fact("team"))

    def test_corrupt_file_does_not_crash(self):
        self.path.write_text("{not valid json", encoding="utf-8")
        memory = Memory(self.path)
        self.assertEqual(memory.data, default_data())

    def test_wrong_type_file_does_not_crash(self):
        self.path.write_text('["a", "list"]', encoding="utf-8")
        memory = Memory(self.path)
        self.assertEqual(memory.data, default_data())

    def test_preferences_round_trip(self):
        self.memory.set_preference("colour", "red")
        self.assertEqual(Memory(self.path).get_preference("colour"), "red")
        self.assertIsNone(Memory(self.path).get_preference("missing"))


if __name__ == "__main__":
    unittest.main()
