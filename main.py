#!/usr/bin/env python3
"""Start All-in-One Assistant Pro.

Run this file with Python:      python main.py
Run one command and exit:       python main.py battery
"""
from __future__ import annotations

import sys

from assistant.cli import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
