"""Everything the app can do, grouped the way a person thinks about it.

He asks for "everything" and deserves to see what he has, so this is the list
that answers it: one group per thing a person actually does, every command in
exactly one group, and the build each one arrived in. A test holds both rules,
so the list cannot quietly lose a command or invent one.

The builds are worked out from the tagged builds of this project by
`tools/make_inventory.py`, which writes `builds.py` beside this file and the
same list as `docs/EVERYTHING.md`.
"""
from __future__ import annotations

from typing import List, Sequence, Tuple

from . import __version__
from .builds import BUILDS
from .registry import registry

#: The groups, in the order a person meets them, with every command in one of
#: them. The words are the ones he would use, not the names of the code folders.
GROUPS: Tuple[Tuple[str, Sequence[str]], ...] = (
    ("Everyday things", (
        "spell", "convert", "until", "worldtime", "random", "percent", "slower",
        "faster",
    )),
    ("Programs and windows", (
        "open", "app", "apps", "browser", "calculator", "notepad", "word", "excel",
        "powerpoint", "taskmanager", "install", "appnote", "switchto", "closewindow",
        "window",
    )),
    ("The screen and the pointer", (
        "numbers", "click", "doubleclick", "tripleclick", "rightclick", "scroll",
        "brightness", "clear", "front", "readwindow", "screenshot", "clipboard",
    )),
    ("Typing and editing", (
        "type", "typein", "press", "keyboard", "count", "calc",
    )),
    ("Speaking, hearing and sound", (
        "speak", "bolo", "stop", "voices", "preview", "volume", "media", "mic",
        "hearing", "listen", "names",
    )),
    ("The machine", (
        "battery", "disk", "ip", "network", "processes", "sleep", "lock", "restart",
        "shutdown", "wifi", "time", "today",
    )),
    ("Files, notes and timers", (
        "files", "find", "folder", "delete", "note", "todo", "timer", "timers",
        "canceltimer",
    )),
    ("The web and the weather", (
        "search", "news", "weather", "place",
    )),
    ("Asking a model", (
        "ask", "chat", "code", "model", "models", "aimodel", "use", "download", "pull",
        "setup", "keys", "apikey", "openclo", "plan", "propose", "skills",
    )),
    ("The app itself", (
        "help", "everything", "phrases", "voiceaccess", "doctor", "offline", "version", "update",
        "settings",
        "menu", "role", "intro", "feedback", "report", "sendlog", "shortcuts",
        "licence", "privacy", "repeat", "exit",
    )),
)

#: The build a command that is not in the tagged list arrived in: this one.
THIS_BUILD = "8.0"


def build_of(name: str) -> str:
    """The build a command arrived in, as a plain version number."""
    return BUILDS.get(name, THIS_BUILD)


def group_names() -> List[str]:
    return [title for title, _commands in GROUPS]


def commands_in(title: str) -> List[str]:
    """The commands in one group, in the order they are listed."""
    for name, commands in GROUPS:
        if name == title:
            return list(commands)
    return []


def find_group(asked: str) -> str:
    """The group a person means by those words, or "" when nothing matches."""
    said = " ".join((asked or "").lower().split())
    if not said:
        return ""
    for title in group_names():
        if said == title.lower() or said in title.lower():
            return title
    for title in group_names():
        words = [word for word in title.lower().split() if len(word) > 3]
        if any(word in said for word in words):
            return title
    return ""


def summary() -> str:
    """The whole list, group by group: what he has, and since when."""
    lines = ["Everything, in " + str(len(GROUPS)) + " groups:"]
    for title, commands in GROUPS:
        lines.append("  " + title + ": " + str(len(commands)) + " commands.")
    lines.append("Say everything and a group to hear each one, for example: "
                 "everything the screen and the pointer.")
    return "\n".join(lines)


def one_group(title: str) -> str:
    """One group, every command with the build it arrived in."""
    commands = commands_in(title)
    if not commands:
        return "I do not have a group called " + (title or "that") + ". The groups are: " \
            + ", ".join(group_names()) + "."
    lines = [title + ", " + str(len(commands)) + " commands."]
    for name in commands:
        command = registry.get(name)
        if command is None:
            continue
        lines.append("  " + command.usage + ", since " + build_of(name) + ".")
    return "\n".join(lines)


def spoken_summary() -> str:
    """The same summary as one sentence, for when it is read out loud."""
    parts = [title + ", " + str(len(commands)) for title, commands in GROUPS]
    return ("Everything, in " + str(len(GROUPS)) + " groups: " + "; ".join(parts)
            + ". Say everything and a group to hear each one.")


def version_now() -> str:
    return __version__
