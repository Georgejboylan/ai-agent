#!/usr/bin/env python3
"""Bolt entry point — run with ``python main.py``.

This is a thin wrapper so the agent can be started from the
project root without remembering the module path.
"""

from bolt.agent import main

if __name__ == "__main__":
    main()
