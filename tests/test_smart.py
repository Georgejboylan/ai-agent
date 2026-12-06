"""Tests for Bolt's smarter brain: natural phrasing, typos,
follow-ups, percentages, word maths, and date-aware Fulham."""

import random
import tempfile
import unittest
from datetime import date
from pathlib import Path

from bolt.brain import Brain
from bolt.memory import Memory
from bolt.tools import fulham


class TestSmartBrain(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.memory = Memory(Path(self.tmp.name) / "memory.json")
        self.brain = Brain(self.memory, rng=random.Random(42))

    def tearDown(self):
        self.tmp.cleanup()

    def test_plain_fact_statement(self):
        reply = self.brain.reply("my favourite team is Fulham")
        self.assertIn("Fulham", reply)
        self.assertEqual(self.memory.recall_fact("favourite team"), "Fulham")

    def test_plain_fact_recall_variants(self):
        self.memory.remember_fact("favourite food", "pizza")
        self.assertIn("pizza", self.brain.reply("what's my favourite food?"))
        self.assertIn("pizza", self.brain.reply("do you remember my favourite food"))

    def test_forget_fact(self):
        self.memory.remember_fact("favourite food", "pizza")
        self.assertIn("forgotten", self.brain.reply("forget my favourite food"))
        self.assertIsNone(self.memory.recall_fact("favourite food"))

    def test_list_facts(self):
        self.brain.reply("my name is George")
        self.brain.reply("my favourite team is Fulham")
        reply = self.brain.reply("what do you remember?")
        self.assertIn("George", reply)
        self.assertIn("Fulham", reply)

    def test_typo_greeting(self):
        self.assertIn("Hello", self.brain.reply("helo"))

    def test_word_maths(self):
        self.assertEqual(self.brain.reply("what's 12 times 8?"), "12 * 8 = 96")
        self.assertEqual(self.brain.reply("two plus three"), "2 + 3 = 5")

    def test_bare_maths(self):
        self.assertEqual(self.brain.reply("6 * 7"), "6 * 7 = 42")

    def test_percentage(self):
        self.assertEqual(self.brain.reply("what is 10% of 200?"), "10% of 200 = 20")

    def test_follow_up_maths(self):
        self.brain.reply("calc 10 + 5")
        self.assertIn("= 30", self.brain.reply("double it"))
        self.assertIn("= 15", self.brain.reply("half it"))

    def test_repeat_that(self):
        self.brain.reply("tell me a joke")
        reply = self.brain.reply("repeat that")
        self.assertIn("I said:", reply)
        self.assertTrue(len(reply) > 10)

    def test_typo_joke_tells_a_joke(self):
        # "jok" is close enough that Bolt should just tell a joke.
        joke = self.brain.reply("tell me a jok")
        self.assertTrue(len(joke) > 10)
        self.assertNotIn("did you mean", joke.lower())

    def test_unknown_suggests_closest_command(self):
        reply = self.brain.reply("calcc 2 + 2")
        self.assertIn("calc", reply.lower())

    def test_fulham_next_not_past(self):
        # 2026-12-06: Bournemouth (29 Nov) is past, Man City is next.
        fixture = fulham.next_fixture(date(2026, 12, 6))
        self.assertEqual(fixture["opponent"], "Manchester City")
        self.assertEqual(fulham.days_until_next_fixture(date(2026, 12, 6)), 0)

    def test_fulham_fixtures_list(self):
        reply = self.brain.reply("fulham fixtures")
        self.assertIn("Manchester City", reply)
        self.assertIn("Burnley", reply)


if __name__ == "__main__":
    unittest.main()
