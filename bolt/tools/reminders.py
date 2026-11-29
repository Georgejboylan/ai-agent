"""Reminders tool — a simple list of things to remember.

Reminders are stored in memory (``data["reminders"]``).  Bolt is a
command-line agent, so it cannot pop up alerts on its own; it lists
your reminders whenever you ask, which is the honest version of
this feature.  Each reminder has an id, text and an optional "when".
"""

from __future__ import annotations

from datetime import datetime

from bolt.memory import Memory


def _reminders(memory: Memory) -> list[dict]:
    return memory.data.setdefault("reminders", [])


def _next_id(memory: Memory) -> int:
    items = _reminders(memory)
    return max((r.get("id", 0) for r in items), default=0) + 1


def add_reminder(memory: Memory, text: str, when: str = "") -> dict:
    """Add a reminder and return it. Raises ValueError on empty text."""
    text = text.strip()
    if not text:
        raise ValueError("what should I remind you about?")
    reminder = {
        "id": _next_id(memory),
        "text": text,
        "when": when.strip(),
        "created": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "done": False,
    }
    _reminders(memory).append(reminder)
    memory.save()
    return reminder


def list_reminders(memory: Memory, include_done: bool = False) -> list[dict]:
    """Return reminders, oldest first (open ones by default)."""
    items = _reminders(memory)
    if include_done:
        return list(items)
    return [r for r in items if not r.get("done")]


def complete_reminder(memory: Memory, reminder_id: int) -> bool:
    """Mark a reminder done; returns True if one was found."""
    for reminder in _reminders(memory):
        if reminder.get("id") == reminder_id:
            reminder["done"] = True
            memory.save()
            return True
    return False


def delete_reminder(memory: Memory, reminder_id: int) -> bool:
    """Delete a reminder; returns True if one was removed."""
    items = _reminders(memory)
    for i, reminder in enumerate(items):
        if reminder.get("id") == reminder_id:
            del items[i]
            memory.save()
            return True
    return False


def format_reminder(reminder: dict) -> str:
    """One-line display for a reminder."""
    when = f" — {reminder['when']}" if reminder.get("when") else ""
    mark = "✓" if reminder.get("done") else "•"
    return f"{mark} [{reminder['id']}] {reminder['text']}{when}"
