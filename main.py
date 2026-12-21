#!/usr/bin/env python3
"""Start All-in-One Assistant Pro.

Opens the window:               python main.py
Stay in the console instead:    python main.py --console
Run one command and exit:       python main.py battery
"""
from __future__ import annotations

import sys


def _no_console_guard() -> None:
    """In a windowed build there is no console: keep a log file instead of failing."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    try:
        from assistant.config import default_config_dir

        folder = default_config_dir()
        folder.mkdir(parents=True, exist_ok=True)
        stream = open(folder / "console.log", "a", encoding="utf-8", buffering=1)
    except Exception:
        import io as _io

        stream = _io.StringIO()
    if sys.stdout is None:
        sys.stdout = stream
    if sys.stderr is None:
        sys.stderr = stream


_no_console_guard()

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
