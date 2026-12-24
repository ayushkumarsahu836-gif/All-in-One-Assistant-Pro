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
import os
import platform
import sys
from pathlib import Path

#: The folder the log lives in, named so it can be said out loud and found
#: without help: "All-in-One-Assistant-Logs" in the home folder.
FOLDER_NAME = "All-in-One-Assistant-Logs"

#: One megabyte per file, three older ones kept: a few days of ordinary use.
MAX_BYTES = 1_000_000
BACKUPS = 3
NAME = "assistant.log"


def folder_for(config=None) -> Path:
    """The log folder: plainly named, in the home folder, made at first use.

    Not beside the settings: on a packaged build that is a path under a package
    name, which nobody can be told over a voice interface and expect to find. The
    home folder always exists and is the one place a person can be walked to.
    """
    home = Path(os.path.expanduser("~"))
    candidate = home / FOLDER_NAME
    try:
        # Only he can read it: it holds what he said, and a log is not for
        # anyone else on the machine.
        candidate.mkdir(mode=0o700, parents=True, exist_ok=True)
        if os.name != "nt":
            os.chmod(str(candidate), 0o700)
        return candidate
    except OSError:
        pass
    if config is not None:
        try:
            fallback = Path(str(config.path.parent))
            fallback.mkdir(parents=True, exist_ok=True)
            return fallback
        except Exception:
            pass
    return Path(str(home))


def log_path(folder) -> Path:
    """Where the log lives inside its folder."""
    return Path(str(folder)) / NAME


def reset() -> None:
    """Kept so a caller that reset the old handler still works."""
    return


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


def _rotate(base: Path) -> None:
    """Move the old files along, oldest last, so the log cannot grow forever."""
    try:
        if not base.exists() or base.stat().st_size < MAX_BYTES:
            return
    except OSError:
        return
    oldest = Path(str(base) + "." + str(BACKUPS))
    try:
        if oldest.exists():
            oldest.unlink()
        for number in range(BACKUPS - 1, 0, -1):
            older = Path(str(base) + "." + str(number))
            if older.exists():
                os.replace(str(older), str(base) + "." + str(number + 1))
        os.replace(str(base), str(base) + ".1")
    except OSError:
        pass


def record(folder, event: str, **fields) -> None:
    """Write one line about something that happened.

    The file is opened, written and closed every time, never held open. On
    Windows an open file cannot be deleted or moved, and a log that locks a
    folder is worse than no log.
    """
    base = log_path(folder)
    try:
        base.parent.mkdir(parents=True, exist_ok=True)
        _rotate(base)
        from datetime import datetime

        if not base.exists():
            # Made so only he can read it, before anything is written into it.
            handle = os.open(str(base), os.O_CREAT | os.O_WRONLY | os.O_APPEND, 0o600)
            os.close(handle)
        with base.open("a", encoding="utf-8") as stream:
            stream.write(datetime.now().isoformat(timespec="seconds") + " "
                         + _line(event, **fields) + "\n")
    except OSError:
        # A machine where the folder cannot be written must still run.
        return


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
