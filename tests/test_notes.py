"""Tests for notes and reminders."""

import tempfile
import unittest
from pathlib import Path

from bolt.memory import Memory
from bolt.tools import notes as notes_tool
from bolt.tools import reminders as reminders_tool


class TestNotes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.memory = Memory(Path(self.tmp.name) / "memory.json")

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_and_list_notes(self):
        note = notes_tool.add_note(self.memory, "buy milk")
        self.assertEqual(note["id"], 1)
        self.assertEqual(len(notes_tool.list_notes(self.memory)), 1)

    def test_empty_note_rejected(self):
        with self.assertRaises(ValueError):
            notes_tool.add_note(self.memory, "   ")

    def test_search_notes_case_insensitive(self):
        notes_tool.add_note(self.memory, "Buy Milk")
        notes_tool.add_note(self.memory, "Call James")
        found = notes_tool.search_notes(self.memory, "milk")
        self.assertEqual(len(found), 1)
        self.assertIn("Milk", found[0]["text"])

    def test_delete_note(self):
        notes_tool.add_note(self.memory, "one")
        notes_tool.add_note(self.memory, "two")
        self.assertTrue(notes_tool.delete_note(self.memory, 1))
        self.assertEqual(len(notes_tool.list_notes(self.memory)), 1)
        self.assertFalse(notes_tool.delete_note(self.memory, 99))

    def test_notes_persist(self):
        notes_tool.add_note(self.memory, "remember this")
        again = Memory(self.memory.path)
        self.assertEqual(len(notes_tool.list_notes(again)), 1)


class TestReminders(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.memory = Memory(Path(self.tmp.name) / "memory.json")

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_and_list_reminders(self):
        reminder = reminders_tool.add_reminder(self.memory, "water the plants", "tomorrow")
        self.assertEqual(reminder["text"], "water the plants")
        self.assertEqual(len(reminders_tool.list_reminders(self.memory)), 1)

    def test_empty_reminder_rejected(self):
        with self.assertRaises(ValueError):
            reminders_tool.add_reminder(self.memory, " ")

    def test_complete_and_delete_reminder(self):
        reminders_tool.add_reminder(self.memory, "do homework")
        self.assertTrue(reminders_tool.complete_reminder(self.memory, 1))
        self.assertEqual(reminders_tool.list_reminders(self.memory), [])
        self.assertTrue(reminders_tool.delete_reminder(self.memory, 1))
        self.assertFalse(reminders_tool.delete_reminder(self.memory, 1))


if __name__ == "__main__":
    unittest.main()
