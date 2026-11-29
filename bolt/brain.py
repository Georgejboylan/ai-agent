"""Bolt's brain — intent matching, small talk, and fact memory.

The brain is deliberately simple and transparent: it looks at what
the user typed, works out which intent it matches, and returns a
reply.  It never pretends to know things it doesn't, and it stores
facts the user tells it ("remember that ...") in memory so it can
recall them later in the same session — or in a later one.
"""

from __future__ import annotations

import random
import re

from bolt.memory import Memory
from bolt.tools import datetime_tool, fulham
from bolt.tools.calculator import CalculatorError, calculate, format_result
from bolt.tools.fun import (
    TRIVIA,
    check_trivia_answer,
    flip_coin,
    play_rps,
    random_joke,
    roll_dice,
    rps_message,
)

SMALL_TALK: dict[str, list[str]] = {
    "how are you": [
        "I'm doing great, thanks for asking! All my circuits are buzzing.",
        "Running smoothly! Ready to help with whatever you've got.",
    ],
    "thank": [
        "You're very welcome!",
        "Anytime — that's what I'm here for!",
        "Happy to help!",
    ],
    "who are you": [
        "I'm Bolt — a friendly little AI agent who lives on your computer. I can chat, calculate, tell jokes, keep notes, and quiz you!",
    ],
    "your name": [
        "I'm Bolt! What should I call you?",
    ],
    "i love you": [
        "That's very kind! I like chatting with you too.",
    ],
    "bored": [
        "Let's fix that! Type 'joke' for a joke, 'trivia' for a quiz, 'guess' for a number game, or 'rps' for rock-paper-scissors.",
    ],
}

GREETINGS = ("hello", "hi", "hey", "yo", "good morning", "good afternoon", "good evening")


class Brain:
    """Stateless-ish intent matcher over a :class:`Memory` store."""

    def __init__(self, memory: Memory, rng: random.Random | None = None) -> None:
        self.memory = memory
        self.rng = rng or random.Random()

    # -- public entry point ----------------------------------------------
    def reply(self, text: str) -> str:
        """Return Bolt's reply to one line of user input."""
        raw = text or ""
        cleaned = raw.strip()
        if not cleaned:
            return "You didn't say anything — try typing something, or 'help' to see what I can do!"
        lowered = cleaned.lower()

        if lowered in ("exit", "quit", "bye", "goodbye", "see you"):
            return "__EXIT__"

        # Remember / recall facts ----------------------------------------
        fact = self._remember_fact(cleaned, lowered)
        if fact is not None:
            return fact
        recalled = self._recall_fact(lowered)
        if recalled is not None:
            return recalled

        # Name handling ---------------------------------------------------
        name_match = re.match(r"(?:my name is|call me|i am|i'm)\s+(.+)$", lowered)
        if name_match and len(cleaned.split()) <= 5:
            name = name_match.group(1).strip().title()
            self.memory.set_name(name)
            return f"Nice to meet you, {name}! I'll remember that."

        if "what is my name" in lowered or "what's my name" in lowered:
            name = self.memory.get_name()
            return f"You're {name}!" if name else "You haven't told me your name yet — say 'my name is ...'!"

        # Greetings / small talk -----------------------------------------
        if lowered in GREETINGS or lowered.startswith(("hello ", "hi ", "hey ")):
            name = self.memory.get_name()
            greeting = f"Hello{', ' + name if name else ''}! How can I help today?"
            return greeting
        for key, replies in SMALL_TALK.items():
            if key in lowered:
                return self.rng.choice(replies)

        # Help ------------------------------------------------------------
        if lowered in ("help", "commands", "what can you do", "?"):
            return self.help_text()

        # Calculator -------------------------------------------------------
        if lowered.startswith(("calc ", "calculate ", "what is ", "what's ")):
            expr = re.sub(r"^(calc(ulate)?|what is|what's)\s+", "", cleaned, flags=re.I)
            expr = expr.rstrip("?").strip()
            try:
                return format_result(expr, calculate(expr))
            except CalculatorError as exc:
                return str(exc)
            except ZeroDivisionError:
                return "You can't divide by zero — even I can't do that one!"

        # Date / time ------------------------------------------------------
        if "time" in lowered:
            return f"It's {datetime_tool.now_string()}."
        if "date" in lowered or "today" in lowered:
            return f"Today is {datetime_tool.today_string()}."

        # Jokes / coin / dice / rps ---------------------------------------
        if "joke" in lowered:
            return random_joke(self.rng)
        if "coin" in lowered or "flip" in lowered:
            return f"The coin landed on {flip_coin(self.rng)}!"
        if lowered.startswith("dice") or lowered.startswith("roll"):
            try:
                parts = lowered.replace("dice", "").replace("roll", "").strip().split("d")
                count = int(parts[0]) if parts and parts[0] else 1
                sides = int(parts[1]) if len(parts) > 1 and parts[1] else 6
                results = roll_dice(count, sides, self.rng)
                total = sum(results)
                return f"You rolled {results} — total {total}!"
            except (ValueError, IndexError):
                return "Try 'roll' or 'roll 2d6' — that's two six-sided dice."
        if lowered.startswith("rps") or "rock" in lowered or "paper" in lowered or "scissors" in lowered:
            choice = next((c for c in ("rock", "paper", "scissors") if c in lowered), None)
            if choice is None and lowered.startswith("rps"):
                return "Pick one: rock, paper or scissors — e.g. 'rps rock'."
            try:
                return rps_message(play_rps(choice or "", self.rng))
            except ValueError as exc:
                return str(exc)

        # Fulham -----------------------------------------------------------
        if "fulham" in lowered:
            if "fixture" in lowered or "next" in lowered or "match" in lowered:
                return fulham.fixture_summary()
            if "fact" in lowered:
                return fulham.facts_text()
            return fulham.facts_text()

        # Notes / reminders are handled by the agent loop (they need
        # multi-word arguments), but give a pointer here too.
        if lowered.startswith(("note", "notes")):
            return "Notes: 'note add <text>', 'notes', 'note search <word>', 'note delete <id>'."
        if lowered.startswith("remind"):
            return "Reminders: 'remind me to <thing>', 'reminders', 'reminder done <id>'."

        # Trivia / guessing are interactive — the agent loop owns them.
        if "trivia" in lowered or "quiz" in lowered:
            return "__TRIVIA__"
        if "guess" in lowered or "guessing game" in lowered:
            return "__GUESS__"

        return (
            "Hmm, I'm not sure what you mean by that. "
            "Type 'help' to see everything I can do!"
        )

    # -- facts ------------------------------------------------------------
    def _remember_fact(self, cleaned: str, lowered: str) -> str | None:
        # Match on the original text (case-insensitive) so the value
        # keeps the user's capitalisation, e.g. "Fulham".
        match = re.match(r"remember that (.+?) (?:is|are) (.+)$", cleaned, flags=re.I)
        if not match:
            return None
        key, value = match.group(1).strip(), match.group(2).strip()
        if not key or not value:
            return None
        key = re.sub(r"^my\s+", "", key, flags=re.I).strip().lower()
        if not key:
            return None
        self.memory.remember_fact(key, value)
        return f"Got it — I'll remember that your {key} is {value}."

    def _recall_fact(self, lowered: str) -> str | None:
        match = re.match(r"what(?:'s| is) my (.+?)\??$", lowered)
        if not match:
            return None
        key = match.group(1).strip()
        value = self.memory.recall_fact(key)
        if value is None:
            return f"I don't know your {key} yet — tell me with 'remember that my {key} is ...'."
        return f"Your {key} is {value}."

    # -- help --------------------------------------------------------------
    @staticmethod
    def help_text() -> str:
        return (
            "Here's what I can do:\n"
            "  hello / hi — say hello\n"
            "  help — show this list\n"
            "  my name is <name> — tell me your name\n"
            "  remember that my <thing> is <value> — remember a fact\n"
            "  what is my <thing>? — recall a fact\n"
            "  calc <sum> — e.g. calc 12 * 8 + 3\n"
            "  what time is it? / what date is it?\n"
            "  joke — hear a joke\n"
            "  flip a coin / roll / roll 2d6 — dice and coins\n"
            "  rps rock|paper|scissors — rock-paper-scissors\n"
            "  trivia — a 5-question quiz\n"
            "  guess — number-guessing game (1-100)\n"
            "  note add <text> / notes / note search <word> / note delete <id>\n"
            "  remind me to <thing> / reminders / reminder done <id>\n"
            "  fulham — Fulham FC facts\n"
            "  fulham fixture — next Fulham match\n"
            "  exit — say goodbye"
        )


def random_trivia_question(rng: random.Random | None = None) -> dict:
    """Pick a random trivia question."""
    return (rng or random).choice(TRIVIA)
