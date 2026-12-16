#!/usr/bin/env python3
"""Cross-platform launcher and CLI for the IR Visitor Counter project.

Run with no arguments for an interactive quick-start menu, or pass a subcommand:
  python run.py setup | config | build | flash | open | doctor | test
"""

from __future__ import annotations

import sys

from scripts.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
