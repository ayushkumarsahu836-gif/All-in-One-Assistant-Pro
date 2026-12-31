"""Opening programs, folders and files."""
from __future__ import annotations

import os

from .. import followup, winutil
from ..registry import registry
from ..result import fail, ok

#: name -> (what to start, what to call it)
KNOWN_APPS = {
    "notepad": ("notepad.exe", "Notepad"),
    "calculator": ("calc.exe", "Calculator"),
    "explorer": ("explorer.exe", "File Explorer"),
    "files": ("explorer.exe", "File Explorer"),
    # The names people actually say. "open file explorer" reached the program
    # command with the words "file explorer", which were not on this list, and
    # then the program could not be found by that name - which is what he saw.
    "file explorer": ("explorer.exe", "File Explorer"),
    "windows explorer": ("explorer.exe", "File Explorer"),
    "file manager": ("explorer.exe", "File Explorer"),
    "my files": ("explorer.exe", "File Explorer"),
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


#: The names that mean a program already on the list. "open file explorer"
#: reaches the program command with those two words, so they have to land on
#: the same entry as "explorer" rather than looking for a folder of that name.
PROGRAM_ALIASES = {
    "file explorer": "explorer",
    "windows explorer": "explorer",
    "file manager": "explorer",
    "my files": "explorer",
}


def open_app(name: str):
    """Start a program by name. Returns (worked, message).

    A program that is installed is not necessarily a program the PATH knows:
    Office installs itself into its own folder and registers with Windows, not
    with the PATH. So the name is resolved properly first (see
    winutil.find_program), and a name that is not on the fixed list is looked
    for too, because the list can only ever be a guess about what people have.
    """
    key = " ".join((name or "").split()).strip().lower()
    key = PROGRAM_ALIASES.get(key, key)
    if not key:
        return False, "Which program?"
    if len(key.replace(" ", "")) < 2:
        # One letter is a word the recogniser lost, not a program. Searching for
        # it is how the wrong thing opened, so it is refused in words he can act
        # on instead.
        return False, ("I heard only \"" + name.strip() + "\", which is too short to be a "
                       "program name. Say the whole name again, or type it.")
    if not winutil.is_windows():
        return False, "Opening programs by name needs Windows. This machine is " + os.name + "."
    known = KNOWN_APPS.get(key)
    label = known[1] if known else name.strip()
    if known and winutil.looks_like_url(known[0]):
        return winutil.open_target(known[0])

    # The names to try, best first: what this program calls it, then what he
    # called it. "word" is winword.exe; "microsoft word" is not.
    candidates = []
    if known:
        candidates.append(known[0])
    candidates.append(name.strip())
    if known and known[1]:
        candidates.append(known[1])
    for candidate in list(candidates):
        if " " in candidate.strip():
            candidates.append(candidate.replace(" ", ""))

    tried = []
    for candidate in candidates:
        text = candidate.strip()
        if not text or text in tried:
            continue
        tried.append(text)
        found = winutil.find_program(text)
        if not found:
            continue
        # A shortcut is opened the way a person opens it, by double-clicking.
        if found.lower().endswith(".lnk"):
            try:
                os.startfile(found)  # type: ignore[attr-defined]
                return True, "Opening " + label + ", from its shortcut."
            except (AttributeError, OSError):
                pass
        worked, message = winutil.start_process([found])
        if worked:
            how = winutil.how_it_was_found(text)
            return True, "Opening " + label + ("." if not how else ", found " + how + ".")
        return False, "I found " + label + " at " + found + " but could not start it. " + message

    if known:
        return False, "I could not find " + label + " on this machine. " + winutil.not_found_message(
            known[0])
    return False, ("I could not find a program called " + name.strip() + " on this machine. "
                   + _nearly(name) + winutil.not_found_message(name.strip())
                   + " Type apps to see the programs this assistant knows by name.")


def _nearly(name: str) -> str:
    """One short question when the name is one letter from a program it knows.

    This is the end he actually hit: a name heard wrong enough that nothing
    opened, and no way to tell whether the app misheard him or the program is not
    installed. Naming the near miss costs one sentence and turns a dead end into
    the next thing to say.
    """
    try:
        from .. import vocabulary

        near = vocabulary.candidates(name, vocabulary.words())
    except Exception:
        return ""
    if len(near) != 1:
        return ""
    return "Did you mean " + near[0] + "? Say open " + near[0] + " to open it."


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
    asked = " ".join(args)
    worked, message = open_app(asked)
    return ok(followup.after_opening(asked, message)) if worked else fail(message)


@registry.command(
    "apps",
    "Lists the programs this assistant can open.",
    "apps",
    category="apps",
    aliases=("programs",),
    slow=True,
)
def cmd_apps(ctx, args):
    """The names this assistant knows, and which of them are really here."""
    names = sorted({name for name in KNOWN_APPS})
    if not winutil.is_windows():
        return ok("Programs you can open: " + ", ".join(names)
                  + ". Use app followed by one of these names. Opening programs by name "
                    "needs Windows, and this machine is " + os.name + ".")
    here, missing = [], []
    for name in names:
        target = KNOWN_APPS[name][0]
        if winutil.looks_like_url(target) or winutil.find_program(target) or winutil.find_program(name):
            here.append(name)
        else:
            missing.append(name)
    lines = ["Programs you can open: " + ", ".join(names) + "."]
    if here:
        lines.append("Found on this machine: " + ", ".join(here) + ".")
    if missing:
        lines.append("Not found on this machine: " + ", ".join(missing)
                     + ". Any other program can still be opened by its name, or by the full "
                       "path to it.")
    return ok(" ".join(lines))


def _program_in(words: str) -> str:
    """The program name inside what was typed, or "" when it is not a program."""
    text = " ".join((words or "").lower().split())
    for candidate in (text, text.replace("file ", ""), text.split()[-1] if text else ""):
        if candidate in KNOWN_APPS:
            return PROGRAM_ALIASES.get(candidate, candidate)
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
        # The program's own question, not a general one: "open excel" is
        # answered about Excel's work, and the browser's question stays the
        # browser's.
        return ok(followup.after_opening(program, message)) if worked else fail(message)
    worked, message = winutil.open_target(asked)
    return ok(message) if worked else fail(message)


def _register_app_shortcuts() -> None:
    for name in ("notepad", "calculator", "word", "excel", "powerpoint", "taskmanager", "browser"):
        label = KNOWN_APPS[name][1]

        def handler(ctx, args, _name=name):
            worked, message = open_app(_name)
            return (ok(followup.after_opening(_name, message)) if worked
                    else fail(message))

        registry.command(
            name,
            "Opens " + label + ".",
            name,
            category="apps",
        )(handler)


_register_app_shortcuts()
