"""Notes tool — add, list, search and delete notes.

Notes live inside Bolt's memory (``data["notes"]``) so they are
saved to ``data/memory.json`` automatically.  Each note is a dict
with an id, text and a created timestamp.
"""

from __future__ import annotations

from datetime import datetime

from bolt.memory import Memory


def _notes(memory: Memory) -> list[dict]:
    return memory.data.setdefault("notes", [])


def _next_id(memory: Memory) -> int:
    notes = _notes(memory)
    return max((n.get("id", 0) for n in notes), default=0) + 1


def add_note(memory: Memory, text: str) -> dict:
    """Add a note and return it. Raises ValueError on empty text."""
    text = text.strip()
    if not text:
        raise ValueError("I can't save an empty note — tell me what to write!")
    note = {
        "id": _next_id(memory),
        "text": text,
        "created": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    _notes(memory).append(note)
    memory.save()
    return note


def list_notes(memory: Memory) -> list[dict]:
    """Return all notes, oldest first."""
    return list(_notes(memory))


def search_notes(memory: Memory, query: str) -> list[dict]:
    """Return notes whose text contains *query* (case-insensitive)."""
    needle = query.strip().lower()
    if not needle:
        return []
    return [n for n in _notes(memory) if needle in n.get("text", "").lower()]


def delete_note(memory: Memory, note_id: int) -> bool:
    """Delete the note with *note_id*; returns True if one was removed."""
    notes = _notes(memory)
    for i, note in enumerate(notes):
        if note.get("id") == note_id:
            del notes[i]
            memory.save()
            return True
    return False


def format_note(note: dict) -> str:
    """One-line display for a note."""
    return f"[{note['id']}] {note['text']}  ({note.get('created', '')})"
