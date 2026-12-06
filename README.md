# Bolt ⚡

**Bolt** is a friendly personal AI agent that runs on your own computer.
Chat with it in the terminal: it remembers your name and facts you tell
it, does sums, tells jokes, keeps notes and reminders, quizzes you, plays
games, and knows a thing or two about Fulham FC.

It is written in **Python 3, standard library only** — no API keys, no
accounts, no internet needed. Everything it remembers is stored locally
in `data/memory.json`.

## Smarter now

Bolt used to only understand exact phrases. Now it:

- understands natural phrasing — just say `my favourite team is Fulham`, no `remember that` needed
- handles typos — `helo`, `tell me a jok` still work
- does word maths and percentages — `what's 12 times 8?`, `two plus three`, `what is 10% of 200?`, or just `6 * 7`
- follows up on maths — after a sum, say `double it`, `half it`, or `add 5`
- remembers the conversation — `repeat that`, `what did I just say?`
- lists and forgets facts — `what do you remember?`, `forget my favourite food`
- suggests the closest command when it doesn't understand you
- knows Fulham's *next* fixture by date, so it won't show you a game that's already been played

> Inspired by Muse, but Bolt is its own thing: small, honest about what
> it doesn't know, and easy to extend.

## Quick start

```bash
# You need Python 3.10 or newer
python --version

# Run it (either way works)
python main.py
python -m bolt
```

There is nothing to install: `requirements.txt` is intentionally empty.

## Example conversation

```
Bolt: Hello! I'm Bolt, your friendly AI agent. What's your name?
You: my name is George
Bolt: Nice to meet you, George! I'll remember that.
You: remember that my favourite team is Fulham
Bolt: Got it — I'll remember that your favourite team is Fulham.
You: calc 12 * 8 + 3
Bolt: 12 * 8 + 3 = 99
You: tell me a joke
Bolt: Why did the footballer bring string to the game? So he could tie the score!
You: fulham fixture
Bolt: Fulham FC v AFC Bournemouth — Premier League, Matchweek 12, 2026-11-29 at 14:05 GMT, Craven Cottage (home).
You: note add buy milk
Bolt: Note saved as [1]: buy milk
You: exit
Bolt: Goodbye! It was lovely chatting with you.
```

Next time you start Bolt, it greets you by name and still knows your
favourite team — memory is saved between sessions.

## Every command

| Command | What it does |
|---|---|
| `hello` / `hi` / `hey` | Say hello |
| `help` | Show all commands |
| `my name is <name>` | Tell Bolt your name (it remembers) |
| `what is my name?` | Ask Bolt what it calls you |
| `remember that my <thing> is <value>` | Remember a fact, e.g. `remember that my favourite team is Fulham` |
| `my <thing> is <value>` | Same as above, just say it naturally |
| `what is my <thing>?` | Recall a fact you taught it |
| `what do you remember?` | List everything Bolt knows about you |
| `forget my <thing>` | Forget a fact |
| `calc <sum>` | Safe calculator, e.g. `calc (12 + 3) * 2`, `calc sqrt(16)` |
| `what's 12 times 8?` / `two plus three` / `6 * 7` | Maths in words, or just type the sum |
| `what is 10% of 200?` | Percentages |
| `double it` / `half it` / `add 5` | Follow up on your last calculation |
| `repeat that` | Hear Bolt's last reply again |
| `what time is it?` | Current date and time |
| `what date is it?` | Today's date |
| `joke` | A (hopefully funny) joke |
| `flip a coin` | Heads or tails |
| `roll` / `roll 2d6` | Roll dice |
| `rps rock` / `rps paper` / `rps scissors` | Rock-paper-scissors |
| `trivia` | A 5-question quiz |
| `guess` | Number-guessing game (1–100) |
| `note add <text>` | Save a note |
| `notes` | List your notes |
| `note search <word>` | Search your notes |
| `note delete <id>` | Delete a note |
| `remind me to <thing>` | Add a reminder |
| `reminders` | List open reminders |
| `reminder done <id>` | Mark a reminder done |
| `reminder delete <id>` | Delete a reminder |
| `fulham` | Fulham FC facts |
| `fulham fixture` | Next Fulham match |
| `exit` / `quit` / `bye` | Say goodbye |

Bolt also handles small talk ("how are you?", "thank you") and answers
"I don't know" instead of making things up. Live scores need the web,
so Bolt says so rather than inventing a score.

## Project structure

```
ai-agent/
├── main.py                 # Entry point: `python main.py`
├── bolt/
│   ├── __init__.py         # Package version + convenience exports
│   ├── __main__.py         # Entry point: `python -m bolt`
│   ├── agent.py            # The chat loop, notes/reminders commands,
│   │                       # trivia and guessing-game sub-loops
│   ├── brain.py            # Intent matching, small talk, fact memory,
│   │                       # help text
│   ├── memory.py           # Safe JSON memory (data/memory.json)
│   └── tools/
│       ├── __init__.py
│       ├── calculator.py   # Safe AST-based calculator
│       ├── datetime_tool.py# Date/time helpers
│       ├── fun.py          # Jokes, coin, dice, RPS, trivia, guessing game
│       ├── notes.py        # Notes (add/list/search/delete)
│       ├── reminders.py    # Reminders
│       └── fulham.py       # Fulham FC facts + fixtures
├── tests/
│   ├── test_calculator.py
│   ├── test_memory.py
│   ├── test_brain.py
│   ├── test_notes.py
│   └── test_games.py
├── data/
│   └── memory.json         # Created on first run (git-ignored)
├── README.md
├── LICENSE                 # MIT
├── requirements.txt        # Standard library only (empty)
└── .gitignore
```

## How memory works

`bolt/memory.py` loads `data/memory.json` on start-up and saves after
every change. If the file is missing, empty, or corrupt, Bolt starts
with fresh defaults instead of crashing — your old notes are only at
risk if the file itself was overwritten, which is why `data/` is in
`.gitignore` (don't commit your personal memory to GitHub).

Memory stores:

- `name` — what to call you
- `preferences` — key/value preferences
- `facts` — things you told Bolt to remember
- `notes` — your notes, with ids and timestamps
- `reminders` — your reminders, with done flags

## How to add a new tool

1. Create a file in `bolt/tools/`, e.g. `bolt/tools/weather.py`, with a
   plain function that does the work and returns a string or a value.
   Keep the logic testable — no `input()`/`print()` inside the tool.
2. Import it in `bolt/brain.py` (for one-line replies) or in
   `bolt/agent.py` (for commands that need arguments or a sub-loop).
3. Add the new command to `Brain.help_text()` in `bolt/brain.py`.
4. Add a test in `tests/`, e.g. `tests/test_weather.py`, and run the
   suite (below).

Example tool:

```python
# bolt/tools/weather.py
"""A very honest weather tool."""

def forecast() -> str:
    return "I can't see the sky from here — check outside!"
```

## Running the tests

```bash
python -m unittest discover -s tests -v
```

Tests use only `unittest` from the standard library. They cover the
calculator (including a code-injection attempt), memory (including a
corrupt file), brain intents, notes, reminders, games, and Fulham facts.

## Troubleshooting

- **`python: command not found`** — try `python3` instead of `python`.
- **Bolt forgot my name** — check `data/memory.json` exists; deleting it
  resets Bolt's memory (that's by design).
- **A command does nothing** — type `help` to see the exact wording Bolt
  expects; unknown input gets a friendly "try help" reply, never a crash.

## License

MIT — see `LICENSE`. Use it, break it, improve it, share it.
