"""A self-check: what works on this machine, and what to install.

One command that answers the first question of every bug report: which parts
of the assistant work here, and which do not. Everything it reports is
something it just tried, not something it assumes.
"""
from __future__ import annotations

import os
import platform
import sys
import tempfile
from pathlib import Path
from typing import List, Tuple

from .. import hearing, modeltools, updates, winutil
from ..registry import registry
from ..result import ok

OK = "OK"
WARN = "WARNING"
MISSING = "MISSING"


def _folder_is_writable(folder: Path) -> bool:
    try:
        folder.mkdir(parents=True, exist_ok=True)
        handle, path = tempfile.mkstemp(dir=str(folder), suffix=".doctor")
        os.close(handle)
        os.unlink(path)
        return True
    except OSError:
        return False


def _python_row() -> Tuple[str, str, str]:
    version = sys.version_info
    text = ".".join(str(part) for part in version[:3])
    if version >= (3, 9):
        return "Python", OK, text
    return "Python", MISSING, text + " is too old. Install 3.9 or newer from python.org."


def _voice_row(ctx) -> Tuple[str, str, str]:
    backend = ctx.speaker.backend
    if not backend.available:
        return (
            "Voice",
            WARN,
            "no voice was found on this machine. Answers are printed as text, and a screen reader can read them.",
        )
    state = "on" if ctx.speaker.enabled else "off"
    return "Voice", OK, backend.name + ", " + state


def _hearing_row(ctx) -> Tuple[str, str, str]:
    """Whether anything can hear, in the same words `hearing` and `listen` use."""
    ready, _why = hearing.local_ready()
    api, _api_why = hearing.api_ready(ctx.config)
    state = OK if (ready or api) else WARN
    return "Hearing", state, hearing.describe(ctx.config)


def _package_rows() -> List[Tuple[str, str, str]]:
    rows = []
    packages = (
        ("psutil", "the battery level on Windows", "pip install psutil"),
        ("send2trash", "deleting a file to the Recycle Bin", "pip install send2trash"),
        ("pyautogui", "typing into another window", "pip install pyautogui"),
    )
    for module, what_for, install in packages:
        if winutil.have_module(module):
            rows.append((module, OK, "installed"))
        else:
            rows.append((module, WARN, "not installed, needed for " + what_for + ". " + install))
    return rows


def _voice_package_row() -> Tuple[str, str, str]:
    if winutil.have_module("win32com"):
        return "pywin32", OK, "installed, the fastest Windows voice"
    if winutil.have_module("pyttsx3"):
        return "pyttsx3", OK, "installed"
    if winutil.is_windows():
        return "pywin32", WARN, "not installed. The built-in PowerShell voice is used instead. pip install pywin32 for the fastest voice"
    return "pywin32", WARN, "not installed, and it is Windows only"


def _folder_row(ctx) -> Tuple[str, str, str]:
    folder = Path(ctx.config.path).parent
    if _folder_is_writable(folder):
        return "Settings folder", OK, "writable: " + str(folder)
    return "Settings folder", MISSING, "cannot be written: " + str(folder) + ". Settings will not be saved."


def _update_row(ctx) -> Tuple[str, str, str]:
    reader = getattr(ctx, "fetch", None) or updates.fetch_json
    try:
        tag, _link = updates.latest(reader)
    except updates.NoRelease:
        return "GitHub", OK, "reachable. There is no published release yet."
    except updates.UpdateError as exc:
        return "GitHub", WARN, "could not be reached: " + str(exc) + ". Only the update check needs a connection."
    return "GitHub", OK, "reachable, newest published version " + tag


def _model_names_row(ctx) -> Tuple[str, str, str]:
    """Whether the model names this assistant suggests still exist at the provider.

    The list is only as good as the day it was written, and a retired name turns
    into "the provider has no such model" on his screen. Where a provider
    publishes its list without a key, the names are checked against it here, so
    the self-check catches a dead one instead of him.
    """
    from .. import catalog

    reader = getattr(ctx, "fetch", None)
    try:
        checked, stale = catalog.stale_models(timeout=4.0, fetch=reader)
    except Exception as exc:
        return "Model names", WARN, "could not be checked just now: " + str(exc)
    if not checked:
        return ("Model names", WARN,
                "could not be checked just now: the provider's own list did not answer. "
                "Nothing is wrong with the names; they are simply unconfirmed.")
    if not stale:
        return ("Model names", OK,
                "every name suggested for " + " and ".join(checked)
                + " is still on the provider's own list")
    said = [provider + " no longer has " + ", ".join(names) for provider, names in stale]
    return ("Model names", WARN,
            "retired at the provider: " + "; ".join(said) + ". Choose another with: use")


def checks(ctx) -> List[Tuple[str, str, str]]:
    """Every check, in the order it is worth reading."""
    rows = [_python_row(), ("System", OK, platform.platform()), _voice_row(ctx),
            _hearing_row(ctx), _voice_package_row()]
    rows.extend(_package_rows())
    rows.append(_folder_row(ctx))
    rows.append(_update_row(ctx))
    rows.append(_model_names_row(ctx))
    rows.append(("Commands", OK, str(len(registry)) + " loaded"))
    rows.extend(_tool_rows(ctx))
    return rows


def _tool_rows(ctx) -> List[Tuple[str, str, str]]:
    """Run the read-only commands a model may use, so the list is proven here."""
    from ..cli import dispatch

    runner = modeltools.runner_for(dispatch, ctx)
    rows = []
    for tool, worked, words in modeltools.self_check(runner):
        first = (words or "").strip().splitlines()[0] if words else ""
        rows.append(("Model tool " + tool, OK if worked else WARN,
                     (first[:90] if first else "it answered with nothing")))
    rows.append(("Model tools, the rest", OK,
                 "add_note, set_timer, open_app, open_folder and find_files are not run by a check: "
                 "they add something or open something, so they run only when a person asks"))
    return rows


def report(rows: List[Tuple[str, str, str]]) -> str:
    lines = ["What works on this machine.", ""]
    for label, state, detail in rows:
        lines.append("  " + state.ljust(7) + "  " + label + ": " + detail)
    missing = [label for label, state, _detail in rows if state == MISSING]
    warnings = [label for label, state, _detail in rows if state == WARN]
    lines.append("")
    if not missing:
        lines.append("Everything the assistant needs is in place.")
    else:
        lines.append("Needs attention: " + ", ".join(missing) + ".")
    if warnings:
        lines.append("Optional or worth knowing: " + ", ".join(warnings) + ".")
    return "\n".join(lines)


def spoken_summary(rows: List[Tuple[str, str, str]]) -> str:
    missing = [label for label, state, _detail in rows if state == MISSING]
    if missing:
        return "Something needs attention: " + ", ".join(missing) + ". The details are on the screen."
    return "Everything the assistant needs is in place. The full report is on the screen."


@registry.command(
    "doctor",
    "Checks what works on this machine, and what to install.",
    "doctor",
    category="help",
    aliases=("checkup", "selftest"),
    example="doctor",
)
def cmd_doctor(ctx, args):
    rows = checks(ctx)
    return ok(report(rows), speak=spoken_summary(rows))
