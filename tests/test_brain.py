"""Tests for Bolt's brain: intents, small talk, facts, maths."""

import random
import tempfile
import unittest
from pathlib import Path

from bolt.brain import Brain
from bolt.memory import Memory


class TestBrain(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.memory = Memory(Path(self.tmp.name) / "memory.json")
        self.brain = Brain(self.memory, rng=random.Random(42))

    def tearDown(self):
        self.tmp.cleanup()

    def test_empty_input(self):
        self.assertIn("didn't say anything", self.brain.reply("   "))

    def test_greeting(self):
        self.assertIn("Hello", self.brain.reply("hello"))

    def test_greeting_uses_remembered_name(self):
        self.memory.set_name("George")
        self.assertIn("George", self.brain.reply("hello"))

    def test_remember_fact(self):
        reply = self.brain.reply("remember that my favourite team is Fulham")
        self.assertIn("Fulham", reply)
        self.assertEqual(self.memory.recall_fact("favourite team"), "Fulham")

    def test_recall_fact(self):
        self.memory.remember_fact("favourite team", "Fulham")
        self.assertIn("Fulham", self.brain.reply("what is my favourite team?"))

    def test_recall_unknown_fact(self):
        self.assertIn("don't know", self.brain.reply("what is my favourite food?"))

    def test_name_setting(self):
        self.assertIn("George", self.brain.reply("my name is George"))
        self.assertEqual(self.memory.get_name(), "George")

    def test_calculator_intent(self):
        self.assertEqual(self.brain.reply("calc 6 * 7"), "6 * 7 = 42")

    def test_bad_calculation_is_friendly(self):
        self.assertIn("divide by zero", self.brain.reply("calc 1 / 0"))

    def test_joke_intent(self):
        joke = self.brain.reply("tell me a joke")
        self.assertTrue(len(joke) > 10)

    def test_unknown_input_points_to_help(self):
        self.assertIn("help", self.brain.reply("flibberty gibbet wobble"))

    def test_help_lists_commands(self):
        help_text = self.brain.reply("help")
        for word in ("calc", "joke", "trivia", "fulham", "notes"):
            self.assertIn(word, help_text)

    def test_exit_marker(self):
        self.assertEqual(self.brain.reply("exit"), "__EXIT__")

    def test_fulham_fixture(self):
        # Next fixture is date-aware: on 2026-12-06 the Bournemouth
        # game (2026-11-29) is in the past, so Bolt should say Man City.
        reply = self.brain.reply("fulham fixture")
        self.assertIn("Manchester City", reply)
        self.assertIn("2026-12-06", reply)


if __name__ == "__main__":
    unittest.main()
