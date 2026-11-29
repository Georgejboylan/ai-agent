"""Bolt's command-line agent — the chat loop.

Run it with ``python -m bolt`` or ``python main.py``.  It reads
lines from stdin, hands them to the brain, and handles the
interactive bits (trivia quiz, guessing game, notes, reminders)
that need more than a one-line reply.
"""

from __future__ import annotations

import random
import re
import sys

from bolt.brain import Brain, random_trivia_question
from bolt.memory import Memory
from bolt.tools import notes as notes_tool
from bolt.tools import reminders as reminders_tool
from bolt.tools.fun import GuessingGame, check_trivia_answer


class BoltAgent:
    """The interactive agent.  ``input_fn``/``print_fn`` are injectable
    so the loop can be driven from tests and scripted demos."""

    def __init__(self, memory: Memory | None = None, rng: random.Random | None = None) -> None:
        self.memory = memory or Memory()
        self.rng = rng or random.Random()
        self.brain = Brain(self.memory, rng=self.rng)
        self.running = True

    # -- greeting ----------------------------------------------------------
    def greeting(self) -> str:
        name = self.memory.get_name()
        if name:
            return f"Hello again, {name}! I'm Bolt, your friendly AI agent. Type 'help' to see what I can do."
        return (
            "Hello! I'm Bolt, your friendly AI agent. "
            "What's your name? (Or just type 'help' to see what I can do.)"
        )

    # -- main loop ---------------------------------------------------------
    def run(self, input_fn=input, print_fn=print) -> None:  # type: ignore[assignment]
        print_fn(self.greeting())
        while self.running:
            try:
                user_input = input_fn("You: ")
            except (EOFError, KeyboardInterrupt):
                print_fn("\nBolt: Goodbye! It was lovely chatting with you.")
                break
            if user_input is None:
                break
            reply = self.handle(user_input)
            if reply == "__EXIT__":
                print_fn("Bolt: Goodbye! It was lovely chatting with you.")
                break
            if reply == "__TRIVIA__":
                self.play_trivia(input_fn=input_fn, print_fn=print_fn)
                continue
            if reply == "__GUESS__":
                self.play_guessing_game(input_fn=input_fn, print_fn=print_fn)
                continue
            if reply:
                print_fn(f"Bolt: {reply}")

    # -- one line ----------------------------------------------------------
    def handle(self, text: str) -> str:
        """Handle one line of input and return Bolt's reply."""
        cleaned = (text or "").strip()
        lowered = cleaned.lower()

        # Notes ------------------------------------------------------------
        if lowered.startswith("note add "):
            try:
                note = notes_tool.add_note(self.memory, cleaned[9:])
                return f"Note saved as [{note['id']}]: {note['text']}"
            except ValueError as exc:
                return str(exc)
        if lowered in ("notes", "list notes", "show notes"):
            all_notes = notes_tool.list_notes(self.memory)
            if not all_notes:
                return "You have no notes yet. Try 'note add buy milk'."
            return "Your notes:\n" + "\n".join(notes_tool.format_note(n) for n in all_notes)
        if lowered.startswith("note search "):
            found = notes_tool.search_notes(self.memory, cleaned[12:])
            if not found:
                return f"No notes mention '{cleaned[12:]}'."
            return "\n".join(notes_tool.format_note(n) for n in found)
        if lowered.startswith("note delete "):
            try:
                note_id = int(cleaned.split()[-1])
            except ValueError:
                return "Give me the note's number, e.g. 'note delete 2'."
            return (
                f"Note {note_id} deleted."
                if notes_tool.delete_note(self.memory, note_id)
                else f"There's no note with id {note_id}."
            )

        # Reminders ---------------------------------------------------------
        if lowered.startswith("remind me to "):
            reminder = reminders_tool.add_reminder(self.memory, cleaned[12:])
            return f"Okay, I'll remind you to {reminder['text']}. Type 'reminders' to see them all."
        if lowered.startswith("remind me "):
            reminder = reminders_tool.add_reminder(self.memory, cleaned[10:])
            return f"Okay, I'll remind you to {reminder['text']}."
        if lowered in ("reminders", "list reminders", "show reminders"):
            items = reminders_tool.list_reminders(self.memory)
            if not items:
                return "No reminders right now. Try 'remind me to water the plants'."
            return "Your reminders:\n" + "\n".join(reminders_tool.format_reminder(r) for r in items)
        if lowered.startswith("reminder done "):
            try:
                rid = int(cleaned.split()[-1])
            except ValueError:
                return "Give me the reminder's number, e.g. 'reminder done 1'."
            return (
                f"Reminder {rid} done. Nice one!"
                if reminders_tool.complete_reminder(self.memory, rid)
                else f"There's no reminder with id {rid}."
            )
        if lowered.startswith("reminder delete "):
            try:
                rid = int(cleaned.split()[-1])
            except ValueError:
                return "Give me the reminder's number, e.g. 'reminder delete 1'."
            return (
                f"Reminder {rid} deleted."
                if reminders_tool.delete_reminder(self.memory, rid)
                else f"There's no reminder with id {rid}."
            )

        # Interactive games — need the loop, so signal back with a marker
        # that run() turns into a sub-loop.  handle() alone returns the
        # marker; run_interactive() is used by the demo / tests instead.
        if lowered in ("trivia", "quiz"):
            return "__TRIVIA__"
        if lowered in ("guess", "guessing game", "number game"):
            return "__GUESS__"

        reply = self.brain.reply(cleaned)
        return reply

    # -- interactive helpers (used by run loop via markers) ---------------
    def play_trivia(self, input_fn=input, print_fn=print, rounds: int = 5) -> int:  # type: ignore[assignment]
        """Run a trivia quiz; returns the score."""
        print_fn("Bolt: Trivia time! 5 questions — answer with the word, a letter, or a number.")
        asked: list[dict] = []
        score = 0
        for i in range(rounds):
            question = random_trivia_question(self.rng)
            while question in asked:
                question = random_trivia_question(self.rng)
            asked.append(question)
            options = "\n".join(
                f"  {chr(97 + j)}) {opt}" for j, opt in enumerate(question["options"])  # type: ignore[arg-type]
            )
            print_fn(f"Bolt: Q{i + 1}: {question['question']}\n{options}")
            try:
                answer = input_fn("Your answer: ")
            except (EOFError, KeyboardInterrupt):
                print_fn("\nBolt: Quiz stopped.")
                break
            if check_trivia_answer(question, answer or ""):
                score += 1
                print_fn("Bolt: Correct! 🎉")
            else:
                print_fn(f"Bolt: Not quite — the answer was {question['answer']}.")
        print_fn(f"Bolt: You scored {score} out of {len(asked)}!")
        return score

    def play_guessing_game(self, input_fn=input, print_fn=print) -> int:  # type: ignore[assignment]
        """Run the number-guessing game; returns attempts used."""
        game = GuessingGame(rng=self.rng)
        print_fn("Bolt: I'm thinking of a number between 1 and 100. Take a guess!")
        while not game.won:
            try:
                raw = input_fn("Your guess: ")
            except (EOFError, KeyboardInterrupt):
                print_fn("\nBolt: Game stopped.")
                break
            try:
                number = int((raw or "").strip())
            except ValueError:
                print_fn("Bolt: That's not a number — try again!")
                continue
            if not 1 <= number <= 100:
                print_fn("Bolt: Pick a number between 1 and 100.")
                continue
            print_fn(f"Bolt: {game.hint(number)}")
        return game.attempts


def run_interactive_loop(agent: BoltAgent) -> None:
    """Run the agent, expanding trivia/guess markers into sub-games."""
    print(agent.greeting())
    while agent.running:
        try:
            user_input = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print("\nBolt: Goodbye! It was lovely chatting with you.")
            break
        reply = agent.handle(user_input)
        if reply == "__EXIT__":
            print("Bolt: Goodbye! It was lovely chatting with you.")
            break
        if reply == "__TRIVIA__":
            agent.play_trivia()
            continue
        if reply == "__GUESS__":
            agent.play_guessing_game()
            continue
        if reply:
            print(f"Bolt: {reply}")


def main() -> None:
    """Entry point for ``python -m bolt`` and ``python main.py``."""
    run_interactive_loop(BoltAgent())


if __name__ == "__main__":
    main()
