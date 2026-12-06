"""Tests for Bolt's games: coin, dice, rock-paper-scissors,
number guessing, trivia, and Fulham facts."""

import random
import unittest

from bolt.tools import fulham
from bolt.tools.fun import (
    TRIVIA,
    GuessingGame,
    check_trivia_answer,
    flip_coin,
    play_rps,
    roll_dice,
)


class TestGames(unittest.TestCase):
    def test_coin_flip_is_heads_or_tails(self):
        for _ in range(20):
            self.assertIn(flip_coin(random.Random(1)), ("heads", "tails"))

    def test_dice_in_range(self):
        results = roll_dice(3, 6, random.Random(7))
        self.assertEqual(len(results), 3)
        self.assertTrue(all(1 <= r <= 6 for r in results))

    def test_dice_rejects_bad_counts(self):
        with self.assertRaises(ValueError):
            roll_dice(0)
        with self.assertRaises(ValueError):
            roll_dice(1, 1)

    def test_rps_draw(self):
        # Seeded RNG: just check the result is always one of the three.
        outcome = play_rps("rock", random.Random(3))
        self.assertIn(outcome["result"], ("win", "lose", "draw"))
        self.assertEqual(outcome["user"], "rock")

    def test_rps_rejects_bad_choice(self):
        with self.assertRaises(ValueError):
            play_rps("lizard")

    def test_rps_logic_is_consistent(self):
        # Force Bolt's choice by seeding, then verify win/lose/draw math.
        for seed in range(30):
            outcome = play_rps("rock", random.Random(seed))
            beats = {"rock": "scissors", "paper": "rock", "scissors": "paper"}
            if outcome["bolt"] == "rock":
                self.assertEqual(outcome["result"], "draw")
            elif beats["rock"] == outcome["bolt"]:
                self.assertEqual(outcome["result"], "win")
            else:
                self.assertEqual(outcome["result"], "lose")

    def test_guessing_game_hints(self):
        game = GuessingGame(secret=50)
        self.assertEqual(game.guess(25), "higher")
        self.assertEqual(game.guess(75), "lower")
        self.assertEqual(game.guess(50), "correct")
        self.assertTrue(game.won)
        self.assertEqual(game.attempts, 3)

    def test_trivia_answer_by_text_and_letter(self):
        question = TRIVIA[0]  # Red Planet — Mars
        self.assertTrue(check_trivia_answer(question, "Mars"))
        self.assertTrue(check_trivia_answer(question, "mars"))
        self.assertTrue(check_trivia_answer(question, "b"))
        self.assertFalse(check_trivia_answer(question, "Venus"))
        self.assertFalse(check_trivia_answer(question, "a"))

    def test_trivia_has_enough_questions(self):
        self.assertGreaterEqual(len(TRIVIA), 8)
        for q in TRIVIA:
            self.assertIn(q["answer"], q["options"])


class TestFulham(unittest.TestCase):
    def test_next_fixture_is_date_aware(self):
        from datetime import date

        # On 2026-11-28 the next game was Bournemouth; on 2026-12-06
        # that game is past, so the next one is Man City.
        self.assertEqual(
            fulham.next_fixture(date(2026, 11, 28))["opponent"], "AFC Bournemouth"
        )
        self.assertEqual(
            fulham.next_fixture(date(2026, 12, 6))["opponent"], "Manchester City"
        )

    def test_fixture_summary_mentions_match(self):
        summary = fulham.fixture_summary()
        self.assertIn("Fulham", summary)
        self.assertIn("Manchester City", summary)

    def test_facts_include_stadium(self):
        self.assertIn("Craven Cottage", fulham.get_fact("stadium"))


if __name__ == "__main__":
    unittest.main()
