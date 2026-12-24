"""One log on his own machine, written so a bug can be read back later.

What goes in it: the version and the platform at start, every line he says or
types, what it was understood as, what ran, whether it worked, any exception with
its full traceback, and the freeze watchdog's lines. His own words are kept on
purpose: a log without the phrase that was misunderstood cannot reproduce the
misunderstanding.

What never happens: it is never uploaded. It sits beside his settings, it rotates
so it cannot grow without limit, and it leaves the machine only when he chooses to
send it.
"""
from __future__ import annotations

import json
import logging
import logging.handlers
import platform
import sys
from pathlib import Path
from typing import Optional

#: One megabyte per file, three older ones kept: a few days of ordinary use.
MAX_BYTES = 1_000_000
BACKUPS = 3
NAME = "assistant.log"

_loggers: dict = {}


def log_path(folder) -> Path:
    """Where the log lives: beside his settings, never anywhere shared."""
    return Path(str(folder)) / NAME


def get(folder) -> logging.Logger:
    """The log for this settings folder, set up once per folder."""
    key = str(Path(str(folder)))
    if key in _loggers:
        return _loggers[key]
    logger = logging.getLogger("assistant:" + key)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    target = log_path(folder)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.handlers.RotatingFileHandler(
            str(target), maxBytes=MAX_BYTES, backupCount=BACKUPS, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
        logger.addHandler(handler)
    except OSError:
        # A machine where the folder cannot be written must still run: the log
        # is a convenience, not a condition.
        logger.addHandler(logging.NullHandler())
    _loggers[key] = logger
    return logger


def reset() -> None:
    """Forget every log that was set up, so a test can use its own folder."""
    for logger in list(_loggers.values()):
        for handler in list(logger.handlers):
            try:
                handler.close()
            except Exception:
                pass
            logger.removeHandler(handler)
    _loggers.clear()


def _line(event: str, **fields) -> str:
    parts = [event]
    for key, value in fields.items():
        if value is None or value == "":
            continue
        text = str(value)
        if any(character in text for character in ' "\n\t='):
            text = json.dumps(text, ensure_ascii=False)
        parts.append(key + "=" + text)
    return " ".join(parts)


def record(folder, event: str, **fields) -> None:
    """Write one line about something that happened."""
    try:
        get(folder).info(_line(event, **fields))
    except Exception:
        pass


def started(folder, version: str) -> None:
    """The first line of a run: what version, on what machine."""
    record(folder, "start", version=version, system=platform.system(),
           release=platform.release(), python=platform.python_version(),
           frozen=bool(getattr(sys, "frozen", False)))


def said(folder, words: str, understood: str = "") -> None:
    """A line he said or typed, and what it was understood as."""
    record(folder, "heard", words=words, understood=understood)


def ran(folder, command: str, ok_result: bool, text: str = "") -> None:
    """A command that ran, and how it ended."""
    record(folder, "ran", command=command, ok=ok_result, text=(text or "")[:300])


def failed(folder, command: str, exc: BaseException) -> None:
    """A command that threw, with the whole traceback."""
    import traceback

    record(folder, "failed", command=command,
           error="".join(traceback.format_exception(type(exc), exc, exc.__traceback__)))


def froze(folder, seconds: float, doing: str = "", stack: str = "") -> None:
    """A window that stopped answering."""
    record(folder, "freeze", seconds=round(float(seconds), 1), doing=doing, stack=stack)
