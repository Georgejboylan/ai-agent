"""Fun tools: jokes, coin flip, dice, rock-paper-scissors,
number-guessing game, and a trivia quiz.

Game logic is kept in pure functions (easy to test) while the
stateful guessing game lives in a small class.
"""

from __future__ import annotations

import random

JOKES: list[str] = [
    "Why did the footballer bring string to the game? So he could tie the score!",
    "Why don't scientists trust atoms? Because they make up everything!",
    "I told my computer I needed a break, and now it won't stop sending me KitKat ads.",
    "Why did the scarecrow win an award? Because he was outstanding in his field!",
    "What do you call a fish without eyes? A fsh!",
    "Why did the maths book look sad? It had too many problems.",
    "What does a cloud wear under its raincoat? Thunderwear!",
    "Why did the bicycle fall over? It was two-tired!",
    "How does a penguin build its house? Igloos it together!",
    "What did one wall say to the other? I'll meet you at the corner!",
    "Why did the golfer bring two pairs of trousers? In case he got a hole in one!",
    "What's orange and sounds like a parrot? A carrot!",
]

TRIVIA: list[dict[str, str | list[str]]] = [
    {
        "question": "Which planet is known as the Red Planet?",
        "options": ["Venus", "Mars", "Jupiter", "Saturn"],
        "answer": "Mars",
    },
    {
        "question": "How many players are on a football team on the pitch at once?",
        "options": ["9", "10", "11", "12"],
        "answer": "11",
    },
    {
        "question": "What is the capital of France?",
        "options": ["Berlin", "Madrid", "Paris", "Rome"],
        "answer": "Paris",
    },
    {
        "question": "Which animal is the largest land mammal?",
        "options": ["Hippo", "Giraffe", "African elephant", "Rhino"],
        "answer": "African elephant",
    },
    {
        "question": "How many sides does a hexagon have?",
        "options": ["5", "6", "7", "8"],
        "answer": "6",
    },
    {
        "question": "What is the chemical symbol for water?",
        "options": ["O2", "CO2", "H2O", "NaCl"],
        "answer": "H2O",
    },
    {
        "question": "Which club plays at Craven Cottage?",
        "options": ["Chelsea", "Fulham", "Brentford", "QPR"],
        "answer": "Fulham",
    },
    {
        "question": "What is 9 x 8?",
        "options": ["72", "81", "64", "76"],
        "answer": "72",
    },
    {
        "question": "Which ocean is the largest?",
        "options": ["Atlantic", "Indian", "Arctic", "Pacific"],
        "answer": "Pacific",
    },
    {
        "question": "How many minutes are in a full football match (excluding extra time)?",
        "options": ["80", "90", "100", "120"],
        "answer": "90",
    },
]

RPS_CHOICES = ("rock", "paper", "scissors")
_RPS_BEATS = {"rock": "scissors", "paper": "rock", "scissors": "paper"}


def random_joke(rng: random.Random | None = None) -> str:
    """Return a random joke."""
    return (rng or random).choice(JOKES)


def flip_coin(rng: random.Random | None = None) -> str:
    """Return ``"heads"`` or ``"tails"``."""
    return (rng or random).choice(["heads", "tails"])


def roll_dice(count: int = 1, sides: int = 6, rng: random.Random | None = None) -> list[int]:
    """Roll *count* dice with *sides* sides (1-10 dice, 2-100 sides)."""
    if not 1 <= count <= 10:
        raise ValueError("roll between 1 and 10 dice")
    if not 2 <= sides <= 100:
        raise ValueError("dice need between 2 and 100 sides")
    roller = rng or random
    return [roller.randint(1, sides) for _ in range(count)]


def play_rps(user_choice: str, rng: random.Random | None = None) -> dict[str, str]:
    """Play one round of rock-paper-scissors.

    Returns a dict with the user's choice, Bolt's choice and the
    result: ``"win"``, ``"lose"`` or ``"draw"`` (from the user's view).
    """
    choice = user_choice.strip().lower()
    if choice not in RPS_CHOICES:
        raise ValueError("pick rock, paper or scissors")
    bolt_choice = (rng or random).choice(list(RPS_CHOICES))
    if choice == bolt_choice:
        result = "draw"
    elif _RPS_BEATS[choice] == bolt_choice:
        result = "win"
    else:
        result = "lose"
    return {"user": choice, "bolt": bolt_choice, "result": result}


def rps_message(outcome: dict[str, str]) -> str:
    """Turn a :func:`play_rps` result into a friendly sentence."""
    verb = {"win": "You win!", "lose": "I win!", "draw": "It's a draw!"}[outcome["result"]]
    return f"You picked {outcome['user']}, I picked {outcome['bolt']}. {verb}"


def check_trivia_answer(question: dict, answer: str) -> bool:
    """Return True when *answer* matches the question's answer.

    Accepts the answer text (case-insensitive) or the option letter
    (a/b/c/d) or number (1-4).
    """
    given = answer.strip().lower()
    correct = str(question["answer"]).strip().lower()
    if given == correct:
        return True
    options = [str(o).lower() for o in question["options"]]  # type: ignore[arg-type]
    if given in options:
        return given == correct
    letters = "abcd"
    if len(given) == 1 and given in letters:
        return options[letters.index(given)] == correct
    if given.isdigit() and 1 <= int(given) <= len(options):
        return options[int(given) - 1] == correct
    return False


class GuessingGame:
    """Number-guessing game: guess a number between 1 and 100."""

    def __init__(self, secret: int | None = None, rng: random.Random | None = None) -> None:
        self.rng = rng or random.Random()
        self.secret = secret if secret is not None else self.rng.randint(1, 100)
        self.attempts = 0
        self.won = False

    def guess(self, number: int) -> str:
        """Make a guess; returns 'higher', 'lower' or 'correct'."""
        if self.won:
            return "correct"
        self.attempts += 1
        if number < self.secret:
            return "higher"
        if number > self.secret:
            return "lower"
        self.won = True
        return "correct"

    def hint(self, number: int) -> str:
        """Friendly feedback for a guess."""
        result = self.guess(number)
        if result == "correct":
            return f"Correct! You got it in {self.attempts} {'try' if self.attempts == 1 else 'tries'}!"
        return f"Too {'low' if result == 'higher' else 'high'} — try {'higher' if result == 'higher' else 'lower'}!"
