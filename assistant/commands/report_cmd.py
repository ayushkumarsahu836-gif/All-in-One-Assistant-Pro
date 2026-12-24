"""A problem report he can paste into a GitHub issue.

It collects what a person helping would ask for: the version, the machine, the
voice, what he typed, what he heard, the checks that failed, and the last error
from the log. It leaves out the things that are nobody's business: the home
folder is shortened to %USERPROFILE%, and no address, name or note is included.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import List

from .. import __version__, updates
from ..commands.core import CONTACT_EMAIL
from ..commands.doctor_cmd import checks
from ..registry import registry
from ..result import fail, ok

MAX_ANSWER = 300
MAX_ERROR_LINES = 25
LAST_ERROR_LINES = 40


def shorten(text: str, home: Path, limit: int = MAX_ANSWER) -> str:
    """Hide the home folder, and keep the text short."""
    cleaned = (text or "").strip()
    home_text = str(home)
    if home_text and home_text not in {"", "."}:
        cleaned = cleaned.replace(home_text, "%USERPROFILE%")
    if len(cleaned) > limit:
        cleaned = cleaned[:limit].rstrip() + "..."
    return cleaned


def last_error(ctx, home: Path) -> List[str]:
    """The tail of errors.log, with the home folder hidden."""
    path = Path(ctx.config.path).parent / "errors.log"
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    tail = lines[-LAST_ERROR_LINES:]
    return [shorten(line, home, 200) for line in tail[-MAX_ERROR_LINES:]]


def build_report(ctx) -> str:
    home = Path.home()
    rows = checks(ctx)
    problems = [label for label, state, _detail in rows if state in {"MISSING", "WARNING"}]

    lines = ["All-in-One Assistant Pro " + __version__ + " problem report", ""]
    lines.append("What happened:")
    lines.append("  (one line here: what you expected, and what happened instead)")
    lines.append("")
    last_line = getattr(ctx, "last_line", "") or "(nothing yet)"
    lines.append("What I typed: " + shorten(str(last_line), home, 200))
    answer = getattr(ctx, "last_answer", None)
    if answer is not None and answer.text:
        lines.append("What I heard: " + shorten(answer.text, home))
    lines.append("")
    lines.append("Python: " + sys.version.split()[0])
    lines.append("Voice engine: " + ctx.speaker.backend.name + (" (on)" if ctx.speaker.enabled else " (off)"))
    if problems:
        lines.append("Checks worth knowing: " + ", ".join(problems))
    else:
        lines.append("Checks: everything needed is in place")
    lines.append("Commands loaded: " + str(len(registry)))
    lines.append("Settings file: " + shorten(str(ctx.config.path), home))
    lines.append("")

    errors = last_error(ctx, home)
    if errors:
        lines.append("Last lines of the error log:")
        for line in errors:
            lines.append("  " + line)
    else:
        lines.append("The error log is empty: no command has crashed on this machine.")
    lines.append("")
    lines.append("The project page, for an issue: " + updates.PROJECT_URL + "/issues")
    return "\n".join(lines)


@registry.command(
    "report",
    "Builds a short report about a problem, ready to paste into a GitHub issue.",
    "report",
    category="help",
    aliases=("problem", "bug", "bugreport"),
    example="report",
)
def cmd_report(ctx, args):
    text = build_report(ctx)
    path = Path(ctx.config.path).parent / "problem-report.txt"
    saved = ""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + "\n", encoding="utf-8")
        saved = str(path)
    except OSError:
        saved = ""
    if saved:
        text += "\n\nThe same report was saved to: " + saved
    return ok(
        text,
        speak="The problem report is on the screen. The first line says where to write what happened.",
    )


@registry.command(
    "sendlog",
    "Puts the log in one file on the Desktop, says the full path, and opens the "
    "folder with it selected. Nothing is sent anywhere, ever.",
    "sendlog",
    category="help",
    aliases=("log", "send log", "sharelog"),
    example="sendlog",
)
def cmd_sendlog(ctx, args):
    """One file he can hand over, found without help."""
    from datetime import datetime

    from .. import applog, sendlog

    # The log folder, not the settings folder. They are different places, and
    # passing the settings folder here sent him to a folder with no log in it.
    folder = applog.folder_for(ctx.config)
    when = datetime.now().strftime("%Y-%m-%d-%H%M")
    path, said = sendlog.bundle(folder, when)
    if path is None:
        return fail(said)
    ctx.emit(said)
    opened = sendlog.reveal(path)
    if opened:
        said += " The folder is open with it selected."
    else:
        said += (" Open that folder to find it: it is named " + path.name + ".")
    said += (" It holds what you said, what the assistant understood, what ran, and any "
             "error, so a bug can be read back instead of remembered. It has not been sent "
             "anywhere, and this program never sends it: it is one file you can attach to a "
             "message to whoever is helping you.")
    return ok(said)
