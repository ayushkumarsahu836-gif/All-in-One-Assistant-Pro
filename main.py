#!/usr/bin/env python3
"""Start All-in-One Assistant Pro.

Opens the window:               python main.py
Stay in the console instead:    python main.py --console
Run one command and exit:       python main.py battery
"""
from __future__ import annotations

import sys

from assistant.cli import main


def start(argv):
    """The window when there is one, the console otherwise, and always a fallback."""
    words = [word for word in argv if not word.startswith("-")]
    if "--console" in argv or "-c" in argv:
        return main([word for word in argv if word not in ("--console", "-c")])
    if not words:
        from assistant import window

        if window.AVAILABLE:
            try:
                return window.main()
            except Exception:
                pass
    return main(argv)


if __name__ == "__main__":
    sys.exit(start(sys.argv[1:]))
