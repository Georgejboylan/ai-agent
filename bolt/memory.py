"""Persistent memory for Bolt.

Memory is stored as JSON in ``data/memory.json`` (relative to the
project root by default).  Loading is defensive: a missing file,
a corrupt file, or a file containing the wrong type all result in
a fresh, empty memory instead of a crash.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


def default_data() -> dict[str, Any]:
    """Return the shape of a brand-new memory file."""
    return {
        "name": None,
        "preferences": {},
        "facts": {},
        "notes": [],
        "reminders": [],
        "history": [],
        "last_calculation": None,
        "last_reply": None,
    }


class Memory:
    """A tiny JSON-backed store for names, facts, notes and reminders."""

    def __init__(self, path: str | Path | None = None) -> None:
        if path is None:
            # Project root is the parent of the ``bolt`` package directory.
            project_root = Path(__file__).resolve().parent.parent
            path = project_root / "data" / "memory.json"
        self.path = Path(path)
        self.data: dict[str, Any] = default_data()
        self.load()

    # -- loading / saving -------------------------------------------------
    def load(self) -> dict[str, Any]:
        """Load memory from disk, falling back to defaults on any error."""
        try:
            raw = self.path.read_text(encoding="utf-8")
            parsed = json.loads(raw)
        except FileNotFoundError:
            self.data = default_data()
            return self.data
        except (OSError, json.JSONDecodeError, UnicodeDecodeError):
            self.data = default_data()
            return self.data
        if not isinstance(parsed, dict):
            self.data = default_data()
            return self.data
        # Merge over defaults so older files still get new keys.
        merged = default_data()
        merged.update(parsed)
        self.data = merged
        return self.data

    def save(self) -> None:
        """Write memory to disk, creating parent directories as needed."""
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(
                json.dumps(self.data, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            os.replace(tmp, self.path)
        except OSError:
            # Memory is a nicety, never a reason to crash the agent.
            pass

    # -- name -------------------------------------------------------------
    def set_name(self, name: str) -> None:
        self.data["name"] = name.strip() or None
        self.save()

    def get_name(self) -> str | None:
        name = self.data.get("name")
        return name if isinstance(name, str) and name else None

    # -- preferences ------------------------------------------------------
    def set_preference(self, key: str, value: Any) -> None:
        self.data.setdefault("preferences", {})[key.strip().lower()] = value
        self.save()

    def get_preference(self, key: str, default: Any = None) -> Any:
        return self.data.get("preferences", {}).get(key.strip().lower(), default)

    # -- facts ------------------------------------------------------------
    def remember_fact(self, key: str, value: str) -> None:
        self.data.setdefault("facts", {})[key.strip().lower()] = value.strip()
        self.save()

    def recall_fact(self, key: str) -> str | None:
        value = self.data.get("facts", {}).get(key.strip().lower())
        return value if isinstance(value, str) else None

    def all_facts(self) -> dict[str, str]:
        facts = self.data.get("facts", {})
        return dict(facts) if isinstance(facts, dict) else {}

    def forget_fact(self, key: str) -> bool:
        facts = self.data.get("facts", {})
        if key.strip().lower() in facts:
            del facts[key.strip().lower()]
            self.save()
            return True
        return False

    # -- conversation history / context ---------------------------------
    def record_exchange(self, user_text: str, reply: str) -> None:
        """Remember the last few exchanges so Bolt can follow up.

        Keeps only the last 10, so the file stays small.  Internal
        markers (``__EXIT__`` etc.) are not stored as a reply.
        """
        history = self.data.setdefault("history", [])
        if not isinstance(history, list):
            history = self.data["history"] = []
        history.append(
            {"you": (user_text or "").strip(), "bolt": (reply or "").strip()}
        )
        del history[: -10:]
        if reply and not reply.startswith("__"):
            self.data["last_reply"] = reply
        self.save()

    def last_exchange(self) -> dict | None:
        history = self.data.get("history") or []
        return dict(history[-1]) if history else None

    def last_reply(self) -> str | None:
        reply = self.data.get("last_reply")
        return reply if isinstance(reply, str) and reply else None

    def last_user_message(self) -> str | None:
        exchange = self.last_exchange()
        if exchange:
            return exchange.get("you") or None
        return None

    # -- last calculation -------------------------------------------------
    def set_last_calculation(self, expression: str, result: float) -> None:
        self.data["last_calculation"] = {
            "expression": expression,
            "result": result,
        }
        self.save()

    def get_last_calculation(self) -> dict | None:
        value = self.data.get("last_calculation")
        return dict(value) if isinstance(value, dict) else None
