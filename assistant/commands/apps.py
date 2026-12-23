"""Opening programs, folders and files."""
from __future__ import annotations

import os

from .. import winutil
from ..registry import registry
from ..result import fail, ok

#: name -> (what to start, what to call it)
KNOWN_APPS = {
    "notepad": ("notepad.exe", "Notepad"),
    "calculator": ("calc.exe", "Calculator"),
    "explorer": ("explorer.exe", "File Explorer"),
    "files": ("explorer.exe", "File Explorer"),
    "word": ("winword", "Microsoft Word"),
    "excel": ("excel", "Microsoft Excel"),
    "powerpoint": ("powerpnt", "Microsoft PowerPoint"),
    "taskmanager": ("taskmgr.exe", "Task Manager"),
    "taskmgr": ("taskmgr.exe", "Task Manager"),
    "settings": ("ms-settings:", "Windows Settings"),
    "control": ("control.exe", "Control Panel"),
    "cmd": ("cmd.exe", "Command Prompt"),
    "paint": ("mspaint.exe", "Paint"),
    "browser": ("https://duckduckgo.com", "the web browser"),
    "edge": ("msedge", "Microsoft Edge"),
    # The browsers people actually ask for by name. Windows finds each one
    # through its own registered program name, so the short name is enough.
    "chrome": ("chrome", "Google Chrome"),
    "google chrome": ("chrome", "Google Chrome"),
    "firefox": ("firefox", "Mozilla Firefox"),
    "brave": ("brave", "Brave"),
}


def open_app(name: str):
    """Start a program by name. Returns (worked, message)."""
    key = (name or "").strip().lower()
    if not key:
        return False, "Which program?"
    if key not in KNOWN_APPS:
        return False, "I do not know a program called " + name + ". Type apps to see the list."
    if not winutil.is_windows():
        return False, "Opening programs by name needs Windows. This machine is " + os.name + "."
    target, label = KNOWN_APPS[key]
    if winutil.looks_like_url(target):
        return winutil.open_target(target)
    # A program is started by its own name. File Explorer in particular does
    # not open through the document handler, which is why asking for it used to
    # fail: explorer.exe is a program, not a document.
    if target.lower().endswith(".exe") or target.lower() in ("winword", "excel",
                                                            "powerpnt", "msedge"):
        worked, message = winutil.start_process([target])
        if worked:
            return True, "Opening " + label + "."
        return False, "Could not open " + label + ". " + message
    try:
        os.startfile(target)  # type: ignore[attr-defined]
        return True, "Opening " + label + "."
    except (AttributeError, OSError):
        worked, message = winutil.start_process([target])
        if worked:
            return True, "Opening " + label + "."
        return False, "Could not open " + label + ". " + message


@registry.command(
    "app",
    "Opens a program by name, for example app notepad.",
    "app <name>",
    category="apps",
    aliases=("openapp", "start"),
    example="app word",
)
def cmd_app(ctx, args):
    if not args:
        return fail("Which program? Type apps to see the list, or app notepad.")
    worked, message = open_app(" ".join(args))
    return ok(message) if worked else fail(message)


@registry.command(
    "apps",
    "Lists the programs this assistant can open.",
    "apps",
    category="apps",
    aliases=("programs",),
)
def cmd_apps(ctx, args):
    names = sorted({name for name in KNOWN_APPS})
    return ok("Programs you can open: " + ", ".join(names) + ". Use app followed by one of these names.")


def _program_in(words: str) -> str:
    """The program name inside what was typed, or "" when it is not a program."""
    text = " ".join((words or "").lower().split())
    for candidate in (text, text.replace("file ", ""), text.split()[-1] if text else ""):
        if candidate in KNOWN_APPS:
            return candidate
    return ""


@registry.command(
    "open",
    "Opens a folder, a file, a web address or a program by name.",
    "open <path, web address or program>",
    category="apps",
    aliases=("kholo",),
    example='open "C:\\Users\\Me\\Documents"',
)
def cmd_open(ctx, args):
    if not args:
        return fail("What should I open? Give a folder, a file or a web address.")
    asked = " ".join(args)
    # "open file explorer", "open explorer" and "open files" all mean the
    # program, not a folder called explorer, so they go the program's way.
    program = _program_in(asked)
    if program:
        worked, message = open_app(program)
        return ok(message) if worked else fail(message)
    worked, message = winutil.open_target(asked)
    return ok(message) if worked else fail(message)


def _register_app_shortcuts() -> None:
    for name in ("notepad", "calculator", "word", "excel", "powerpoint", "taskmanager", "browser"):
        label = KNOWN_APPS[name][1]

        def handler(ctx, args, _name=name):
            worked, message = open_app(_name)
            return ok(message) if worked else fail(message)

        registry.command(
            name,
            "Opens " + label + ".",
            name,
            category="apps",
        )(handler)


_register_app_shortcuts()
