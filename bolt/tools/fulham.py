"""Fulham FC helper — facts and fixtures.

All data here is static and bundled with Bolt, so it works offline.
Live scores and up-to-date league tables need the web, and Bolt
says so instead of inventing them.
"""

from __future__ import annotations

from datetime import date

CLUB = "Fulham FC"
NICKNAME = "The Cottagers"
STADIUM = "Craven Cottage"
FOUNDED = 1879
MANAGER = "Marco Silva"

FACTS: dict[str, str] = {
    "nickname": "The Cottagers",
    "stadium": "Craven Cottage, on the banks of the River Thames in Fulham, south-west London",
    "founded": "1879 — the oldest professional football club in London",
    "manager": "Marco Silva",
    "colours": "White shirts, black shorts, white socks (home); black and red for the 2026/27 away kit",
    "rivals": "Chelsea and Queens Park Rangers are the big local rivals",
    "record signing": "Emile Smith Rowe, signed from Arsenal in 2024",
}

FIXTURES: list[dict[str, str]] = [
    {
        "date": "2026-11-29",
        "opponent": "AFC Bournemouth",
        "competition": "Premier League, Matchweek 12",
        "venue": "Craven Cottage (home)",
        "kickoff": "14:05 GMT",
        "note": "Live on Sky Sports+ in the UK. Fulham unbeaten in five; Bournemouth had won their last five.",
    },
    {
        "date": "2026-12-06",
        "opponent": "Manchester City",
        "competition": "Premier League, Matchweek 13",
        "venue": "Etihad Stadium (away)",
        "kickoff": "16:30 GMT",
        "note": "Tough trip to the champions.",
    },
    {
        "date": "2026-12-13",
        "opponent": "Burnley",
        "competition": "Premier League, Matchweek 14",
        "venue": "Craven Cottage (home)",
        "kickoff": "15:00 GMT",
        "note": "Home game under the lights at the Cottage.",
    },
]

RECENT_FORM = "WWDDW in the five games before the Bournemouth match (unbeaten in five)."


def get_fact(topic: str) -> str | None:
    """Return a Fulham fact for *topic*, or None if unknown."""
    return FACTS.get(topic.strip().lower())


def next_fixture(today: date | None = None) -> dict[str, str]:
    """Return the next fixture on or after *today*.

    The old version always returned the first fixture in the list,
    even after that match had been played — which is why Bolt kept
    saying Bournemouth on 29 November long after it was over.
    """
    anchor = today or date.today()
    for fixture in FIXTURES:
        try:
            fixture_date = date.fromisoformat(fixture["date"])
        except (KeyError, ValueError):
            continue
        if fixture_date >= anchor:
            return fixture
    return FIXTURES[-1]


def fixture_for(opponent: str) -> dict[str, str] | None:
    """Return the fixture against *opponent*, if one is bundled."""
    needle = opponent.strip().lower()
    if not needle:
        return None
    for fixture in FIXTURES:
        if needle in fixture["opponent"].lower():
            return fixture
    return None


def fixtures_text(today: date | None = None) -> str:
    """All bundled fixtures, with the next one marked."""
    nxt = next_fixture(today)
    lines = ["Fulham fixtures:"]
    for fixture in FIXTURES:
        mark = "  ← next" if fixture is nxt else ""
        lines.append(
            f"  {fixture['date']} — {CLUB} v {fixture['opponent']}, "
            f"{fixture['kickoff']}, {fixture['venue']}{mark}"
        )
    return "\n".join(lines)


def days_until_next_fixture(today: date | None = None) -> int:
    """Whole days until the next fixture (0 if it is today)."""
    anchor = today or date.today()
    fixture_date = date.fromisoformat(next_fixture(anchor)["date"])
    return (fixture_date - anchor).days


def fixture_summary(fixture: dict[str, str] | None = None) -> str:
    """One-line summary of a fixture."""
    fixture = fixture or next_fixture()
    return (
        f"{CLUB} v {fixture['opponent']} — {fixture['competition']}, "
        f"{fixture['date']} at {fixture['kickoff']}, {fixture['venue']}."
    )


def facts_text() -> str:
    """All bundled facts as a readable block."""
    lines = [f"{CLUB} — {NICKNAME}", f"Stadium: {STADIUM}", f"Founded: {FOUNDED}"]
    for key, value in FACTS.items():
        lines.append(f"{key.capitalize()}: {value}")
    lines.append(f"Recent form: {RECENT_FORM}")
    lines.append("Note: live scores and the current league table need the web — I can't fetch them offline.")
    return "\n".join(lines)
