"""Bolt's brain — intent matching, small talk, and fact memory.

Smarter than the first version: it understands natural phrasing
("my favourite team is Fulham", "what's 12 times 8?", "double it"),
handles typos with fuzzy matching, remembers the last few
exchanges so it can follow up ("repeat that", "what did I just
say?"), learns facts in several forms, and suggests the closest
command instead of just saying "I don't know".

It still never pretends to know things it doesn't, and it stores
facts the user tells it in memory so it can recall them later.
"""

from __future__ import annotations

import difflib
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
    "sad": [
        "Sorry to hear that. Want a joke to cheer you up, or a game to take your mind off it?",
    ],
    "happy": [
        "Love to hear it! What's making today a good one?",
    ],
    "tired": [
        "Take it easy — maybe a quick game or a joke? Or I can keep your notes and reminders while you rest.",
    ],
}

GREETINGS = ("hello", "hi", "hey", "yo", "good morning", "good afternoon", "good evening")

# Words Bolt understands as commands, for "did you mean …?" suggestions.
_COMMAND_WORDS = (
    "hello", "help", "joke", "trivia", "quiz", "guess", "fulham",
    "calc", "calculate", "notes", "reminders", "coin", "dice", "roll",
    "rock", "paper", "scissors", "time", "date",
)

_WORD_NUMBERS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40,
    "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80,
    "ninety": 90, "hundred": 100,
}

_WORD_OPERATORS = (
    (r"\bplus\b", "+"),
    (r"\badd\b", "+"),
    (r"\bminus\b", "-"),
    (r"\btake away\b", "-"),
    (r"\btimes\b", "*"),
    (r"\bmultiplied by\b", "*"),
    (r"\bmultiply by\b", "*"),
    (r"\bdivided by\b", "/"),
    (r"\bdivide by\b", "/"),
    (r"\bover\b", "/"),
)


def _normalise(text: str) -> str:
    """Lower-case, tidy punctuation and spacing for matching."""
    lowered = text.lower().strip()
    lowered = re.sub(r"[?!.,;]+$", "", lowered)
    return re.sub(r"\s+", " ", lowered)


def _close_word(word: str, choices: tuple[str, ...]) -> str | None:
    """Closest match for a (possibly misspelled) word, or None."""
    matches = difflib.get_close_matches(word, choices, n=1, cutoff=0.75)
    return matches[0] if matches else None


class Brain:
    """Intent matcher over a :class:`Memory` store, with context."""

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
        lowered = _normalise(cleaned)

        if lowered in ("exit", "quit", "bye", "goodbye", "see you", "see ya"):
            return "__EXIT__"

        reply = self._reply_inner(cleaned, lowered)
        # Remember the exchange (unless it's an exit / game marker) so
        # Bolt can answer "repeat that" and follow up on maths.
        if reply not in ("__EXIT__", "__TRIVIA__", "__GUESS__"):
            try:
                self.memory.record_exchange(cleaned, reply)
            except Exception:
                pass
        return reply

    def _reply_inner(self, cleaned: str, lowered: str) -> str:
        # Follow-ups on the last thing Bolt said / did -------------------
        if lowered in ("repeat that", "say that again", "what did you say",
                       "what was that", "say it again", "pardon", "what"):
            last = self.memory.last_reply()
            return f"I said: {last}" if last else "I haven't said anything yet!"
        if lowered in ("what did i just say", "what did i say", "what did i ask"):
            last = self.memory.last_user_message()
            # last_user_message is the *previous* exchange, because the
            # current one is only recorded after this reply.
            return f"You just said: \"{last}\"" if last else "You haven't said anything yet!"
        if lowered in ("who am i", "who am i again"):
            name = self.memory.get_name()
            return f"You're {name}!" if name else "You haven't told me your name yet — say 'my name is ...'!"

        follow_up = self._follow_up_maths(lowered)
        if follow_up is not None:
            return follow_up

        # Forget / list what Bolt knows -----------------------------------
        if lowered in ("what do you remember", "what do you know about me",
                       "what have i told you", "what do you know",
                       "list my facts", "show my facts", "what are my facts"):
            return self._list_facts()
        forget = self._forget_fact(lowered)
        if forget is not None:
            return forget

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
            # Don't swallow a fact like "I'm happy" as a name.
            if name.lower() not in ("happy", "sad", "tired", "bored", "ok", "okay", "fine", "good"):
                self.memory.set_name(name)
                return f"Nice to meet you, {name}! I'll remember that."

        if "what is my name" in lowered or "what's my name" in lowered:
            name = self.memory.get_name()
            return f"You're {name}!" if name else "You haven't told me your name yet — say 'my name is ...'!"

        # Greetings / small talk (with typo tolerance) --------------------
        if lowered in GREETINGS or lowered.startswith(("hello ", "hi ", "hey ")):
            name = self.memory.get_name()
            return f"Hello{', ' + name if name else ''}! How can I help today?"
        # "helo", "hii", "heyy" and friends.
        first_word = lowered.split()[0] if lowered.split() else ""
        if _close_word(first_word, GREETINGS) and len(lowered.split()) <= 2:
            name = self.memory.get_name()
            return f"Hello{', ' + name if name else ''}! How can I help today?"
        for key, replies in SMALL_TALK.items():
            if key in lowered:
                return self.rng.choice(replies)
        # Misspelled small-talk keywords, e.g. "how are u".
        if "how are" in lowered:
            return self.rng.choice(SMALL_TALK["how are you"])

        # Help ------------------------------------------------------------
        if lowered in ("help", "commands", "what can you do", "?",
                       "what can u do", "show commands"):
            return self.help_text()

        # Calculator -------------------------------------------------------
        maths = self._maths_reply(cleaned, lowered)
        if maths is not None:
            return maths

        # Date / time ------------------------------------------------------
        if "time" in lowered:
            return f"It's {datetime_tool.now_string()}."
        if "date" in lowered or "today" in lowered or "what day is it" in lowered:
            return f"Today is {datetime_tool.today_string()}."

        # Jokes / coin / dice / rps ---------------------------------------
        # Also catch typos anywhere in the sentence, e.g. "tell me a jok".
        if "joke" in lowered or any(
            _close_word(word, ("joke",)) == "joke" for word in lowered.split()
        ):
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
            return self._fulham_reply(lowered)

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

        return self._unknown_reply(lowered)

    # -- maths -------------------------------------------------------------
    def _maths_reply(self, cleaned: str, lowered: str) -> str | None:
        # "what is 10% of 200" / "10 percent of 200"
        pct = re.search(
            r"(\d+(?:\.\d+)?)\s*(?:%|percent)\s+of\s+(\d+(?:\.\d+)?)", lowered
        )
        if pct:
            percent, whole = float(pct.group(1)), float(pct.group(2))
            result = whole * percent / 100
            expr = f"{pct.group(1)}% of {pct.group(2)}"
            self.memory.set_last_calculation(expr, result)
            return format_result(expr, result)

        expr = None
        for prefix in ("calc ", "calculate ", "what is ", "what's ",
                       "how much is ", "how many is ", "work out "):
            if lowered.startswith(prefix):
                expr = cleaned[len(prefix):].rstrip("?").strip()
                break
        if expr is None:
            # A bare sum, e.g. "12 * 8 + 3" or "2 plus 3".
            candidate = self._words_to_maths(lowered)
            if re.fullmatch(r"[\d\s\.\+\-\*/\%\(\)]+", candidate or "") and any(
                op in candidate for op in ("+", "-", "*", "/", "%")
            ) and any(ch.isdigit() for ch in candidate):
                expr = candidate.strip()
            else:
                return None
        if not expr:
            return None
        expr = self._words_to_maths(expr)
        try:
            result = calculate(expr)
        except CalculatorError as exc:
            # "what is my favourite team?" reaches here only if recall
            # missed it — don't answer a fact question with a maths error.
            if any(word in lowered for word in ("favourite", "favorite", "my ")):
                return None
            return str(exc)
        except ZeroDivisionError:
            return "You can't divide by zero — even I can't do that one!"
        self.memory.set_last_calculation(expr, result)
        return format_result(expr, result)

    @staticmethod
    def _words_to_maths(text: str) -> str:
        """Turn "two plus three" / "12 times 8" into "2 + 3" / "12 * 8"."""
        out = text
        for pattern, symbol in _WORD_OPERATORS:
            out = re.sub(pattern, f" {symbol} ", out)
        for word, number in _WORD_NUMBERS.items():
            out = re.sub(rf"\b{word}\b", str(number), out)
        out = out.replace("squared", "** 2").replace("cubed", "** 3")
        return re.sub(r"\s+", " ", out).strip()

    def _follow_up_maths(self, lowered: str) -> str | None:
        """Handle "double it", "add 5", "times 2" after a calculation."""
        last = self.memory.get_last_calculation()
        if not last:
            return None
        value = last.get("result")
        if value is None:
            return None
        expr = last.get("expression", "that")
        if lowered in ("double it", "double that", "double"):
            result = value * 2
            new_expr = f"({expr}) * 2"
        elif lowered in ("half it", "halve it", "half that"):
            result = value / 2
            new_expr = f"({expr}) / 2"
        else:
            match = re.match(
                r"(?:add|plus|\+)\s+([\d\.]+)$", lowered
            ) or re.match(r"(?:times|multiply by|\*)\s+([\d\.]+)$", lowered)
            if not match:
                return None
            number = float(match.group(1))
            if lowered.startswith(("add", "plus", "+")):
                result, new_expr = value + number, f"({expr}) + {number:g}"
            else:
                result, new_expr = value * number, f"({expr}) * {number:g}"
        self.memory.set_last_calculation(new_expr, result)
        return format_result(new_expr, result)

    # -- Fulham ------------------------------------------------------------
    def _fulham_reply(self, lowered: str) -> str:
        if "fixture" in lowered or "fixtures" in lowered:
            if "fixtures" in lowered or "all" in lowered or "list" in lowered:
                return fulham.fixtures_text()
            fixture = fulham.next_fixture()
            days = fulham.days_until_next_fixture()
            when = "today" if days == 0 else f"in {days} day{'s' if days != 1 else ''}"
            return f"{fulham.fixture_summary(fixture)} That's {when}."
        if "next" in lowered or "match" in lowered or "playing" in lowered or "who are" in lowered:
            fixture = fulham.next_fixture()
            days = fulham.days_until_next_fixture()
            when = "today" if days == 0 else f"in {days} day{'s' if days != 1 else ''}"
            return f"{fulham.fixture_summary(fixture)} That's {when}."
        # "fulham vs man city" — look up that opponent.
        match = re.search(r"fulham (?:v|vs|versus)\s+(.+)$", lowered)
        if match:
            fixture = fulham.fixture_for(match.group(1))
            if fixture:
                return fulham.fixture_summary(fixture)
        if "fact" in lowered:
            return fulham.facts_text()
        return fulham.facts_text()

    # -- facts ------------------------------------------------------------
    def _remember_fact(self, cleaned: str, lowered: str) -> str | None:
        patterns = [
            r"remember that (.+?) (?:is|are) (.+)$",
            r"remember my (.+?) (?:is|are) (.+)$",
            r"remember that my (.+?) (?:is|are) (.+)$",
        ]
        for pattern in patterns:
            match = re.match(pattern, cleaned, flags=re.I)
            if match:
                key, value = match.group(1).strip(), match.group(2).strip()
                return self._store_fact(key, value)
        # Plain statements: "my favourite team is Fulham",
        # "my birthday is 2 January", "I like pizza".
        match = re.match(r"my (.+?) (?:is|are) (.+)$", cleaned, flags=re.I)
        if match:
            key, value = match.group(1).strip(), match.group(2).strip()
            if len(key.split()) <= 5 and key.lower() not in ("name",):
                return self._store_fact(key, value)
        match = re.match(r"i (?:like|love) (.+)$", cleaned, flags=re.I)
        if match:
            value = match.group(1).strip()
            if value:
                self.memory.remember_fact("likes", value)
                return f"Got it — I'll remember that you like {value}."
        match = re.match(r"my favourite (.+?) is (.+)$", cleaned, flags=re.I)
        if match:
            key = f"favourite {match.group(1).strip()}"
            return self._store_fact(key, match.group(2).strip())
        return None

    def _store_fact(self, key: str, value: str) -> str | None:
        if not key or not value:
            return None
        key = re.sub(r"^my\s+", "", key, flags=re.I).strip().lower()
        if not key or len(key.split()) > 6:
            return None
        self.memory.remember_fact(key, value)
        return f"Got it — I'll remember that your {key} is {value}."

    def _recall_fact(self, lowered: str) -> str | None:
        match = re.match(
            r"(?:what(?:'s| is)|do you remember|tell me) my (.+?)\??$", lowered
        )
        if not match:
            match = re.match(r"what is my favourite (.+?)\??$", lowered)
            if match:
                match = re.match(r"(.+)", f"favourite {match.group(1)}")
        if not match:
            return None
        key = match.group(1).strip()
        value = self.memory.recall_fact(key)
        if value is None:
            return f"I don't know your {key} yet — tell me with 'remember that my {key} is ...'."
        return f"Your {key} is {value}."

    def _forget_fact(self, lowered: str) -> str | None:
        match = re.match(r"forget (?:that )?my (.+?)$", lowered)
        if not match:
            return None
        key = match.group(1).strip()
        if self.memory.forget_fact(key):
            return f"Okay, I've forgotten your {key}."
        return f"I didn't know your {key} anyway, so there's nothing to forget."

    def _list_facts(self) -> str:
        facts = self.memory.all_facts()
        name = self.memory.get_name()
        lines: list[str] = []
        if name:
            lines.append(f"Your name is {name}.")
        if facts:
            lines.extend(f"Your {key} is {value}." for key, value in facts.items())
        if not lines:
            return "You haven't told me anything about yourself yet — try 'my favourite team is Fulham'!"
        return "Here's what I remember about you:\n" + "\n".join(lines)

    def _unknown_reply(self, lowered: str) -> str:
        words = re.findall(r"[a-z]+", lowered)
        suggestion = None
        for word in words:
            suggestion = _close_word(word, _COMMAND_WORDS)
            if suggestion:
                break
        if suggestion:
            return (
                f"Hmm, I'm not sure what you mean by that. "
                f"Did you mean '{suggestion}'? Type 'help' to see everything I can do!"
            )
        return (
            "Hmm, I'm not sure what you mean by that. "
            "Type 'help' to see everything I can do!"
        )

    # -- help --------------------------------------------------------------
    @staticmethod
    def help_text() -> str:
        return (
            "Here's what I can do:\n"
            "  hello / hi — say hello (I understand typos like 'helo')\n"
            "  help — show this list\n"
            "  my name is <name> — tell me your name\n"
            "  my favourite <thing> is <value> — just say it, no 'remember that' needed\n"
            "  remember that my <thing> is <value> — remember a fact\n"
            "  what is my <thing>? — recall a fact\n"
            "  what do you remember? — list everything I know about you\n"
            "  forget my <thing> — forget a fact\n"
            "  calc <sum> — e.g. calc 12 * 8 + 3, or just 'what's 12 times 8?' or '2 plus 3'\n"
            "  what is 10% of 200? — percentages too\n"
            "  double it / half it / add 5 — follow up on your last calculation\n"
            "  repeat that — hear my last reply again\n"
            "  what time is it? / what date is it?\n"
            "  joke — hear a joke\n"
            "  flip a coin / roll / roll 2d6 — dice and coins\n"
            "  rps rock|paper|scissors — rock-paper-scissors\n"
            "  trivia — a 5-question quiz\n"
            "  guess — number-guessing game (1-100)\n"
            "  note add <text> / notes / note search <word> / note delete <id>\n"
            "  remind me to <thing> / reminders / reminder done <id>\n"
            "  fulham — Fulham FC facts\n"
            "  fulham fixture — next Fulham match (now date-aware, so it won't show old games)\n"
            "  fulham fixtures — all the fixtures I know\n"
            "  exit — say goodbye"
        )


def random_trivia_question(rng: random.Random | None = None) -> dict:
    """Pick a random trivia question."""
    return (rng or random).choice(TRIVIA)
