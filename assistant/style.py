"""How the assistant speaks to him: title, greeting, acknowledgements.

Every line here is short on purpose. One sentence at a time, never while the
microphone is open, and nothing that repeats what the screen already says.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

#: The greeting for each part of the day, in order of the hour it starts.
PARTS = ((5, "Good morning"), (12, "Good afternoon"), (17, "Good evening"))


def title_for(config) -> str:
    """What it calls him: his own word for himself, else sir or ma'am.

    The setting is his own title - "Ayush", "boss", "doctor" - and is used
    exactly as he typed it. With nothing set, the gender setting decides
    between sir and ma'am.
    """
    chosen = str(config.get("user_title") or "").strip()
    if chosen:
        return chosen
    gender = str(config.get("assistant_gender") or "").strip().lower()
    return "ma'am" if gender == "female" else "sir"


def part_of_day(now: Optional[datetime] = None) -> str:
    """Good morning, good afternoon or good evening, by the clock."""
    hour = (now or datetime.now()).hour
    said = PARTS[0][1]
    for starts, words in PARTS:
        if hour >= starts:
            said = words
    return said


def greeting(config, now: Optional[datetime] = None, weather: str = "",
             news: str = "") -> str:
    """The first thing it says, by itself, when it starts.

    It does not describe itself: a greeting and a question, nothing more.
    """
    said = part_of_day(now) + ", " + title_for(config) + ". How can I help you?"
    if weather:
        said += " " + weather
    if news:
        said += " " + news
    return said


#: How it announces that it is awake. "full" is the whole line, "short" is the
#: one word, "silent" says nothing at all and is what live listening did before.
WAKE_MODES = ("full", "short", "silent")

#: The line itself, in one place, so changing his wording changes it everywhere.
WAKE_WORDS = "Active. What is your command, {title}?"


def wake_mode(config) -> str:
    chosen = str(config.get("wake_line") or "full").strip().lower()
    return chosen if chosen in WAKE_MODES else "full"


def wake_line(config, mode: str = "", name: str = "") -> str:
    """What it says when it is woken: its name, the line, and him.

    Fixed text, never written by a model, so it is the same with a model on this
    machine, a hosted model, or no network at all.
    """
    chosen = (mode or wake_mode(config) or "full").strip().lower()
    if chosen == "silent":
        return ""
    if chosen == "short":
        return "Active."
    from . import roles

    spoken_name = (name or "").strip() or roles.name_of(config)
    line = WAKE_WORDS.format(title=title_for(config))
    return (spoken_name + ". " if spoken_name else "") + line


def acknowledge(config, doing: str) -> str:
    """A short line said just before a quick action, such as opening a program."""
    return "OK " + title_for(config) + ", " + doing + "."


#: The words that name each piece of work, as it starts and once it is done.
#: {name} is filled from what he typed, or from the program's own label. A
#: command with no words here keeps the plain pair rather than inventing a
#: phrase, because a wrong name is worse than a general one.
WORK = {
    "download": ("downloading the file", "The file is downloaded"),
    "pull": ("pulling the project", "The project is up to date"),
    "install": ("installing it", "It is installed"),
    "update": ("checking for updates", "The update check is done"),
    "openclo": ("connecting to OpenClaw", "OpenClaw is connected"),
    "voiceaccess": ("setting up Voice Access", "Voice Access is set up"),
    "hearing": ("setting up hearing", "Hearing is set up"),
    "menu": ("opening the menu", "The menu is open"),
    "setup": ("setting things up", "It is set up"),
    "skills": ("looking at the skills", "The skills are listed"),
    "app": ("opening {name}", "{name} is open"),
    "open": ("opening {name}", "{name} is open"),
}


def _named(name: str, words: str) -> str:
    """What to call the thing being worked on: the program's label, else his words."""
    from .commands.apps import KNOWN_APPS

    typed = (words or "").strip()
    label = KNOWN_APPS.get(typed.lower(), ("", ""))[1]
    if label:
        return label
    return typed or "it"


def action_for(name: str, words: str = "") -> str:
    """The words that name the work as it starts: "opening Notepad"."""
    pair = WORK.get((name or "").strip().lower())
    if not pair:
        return ""
    return pair[0].replace("{name}", _named(name, words))


def finished_for(name: str, words: str = "") -> str:
    """The words that name the work once it is done: "Notepad is open"."""
    pair = WORK.get((name or "").strip().lower())
    if not pair:
        return ""
    return pair[1].replace("{name}", _named(name, words))


def doing(config, action: str) -> str:
    """The line before work starts, naming it: "OK sir, opening Notepad.".

    A command with no name of its own falls back to the plain line, so the
    pair is always there even when the words are not.
    """
    if not action:
        return started(config)
    return "OK " + title_for(config) + ", " + action + "."


def started(config) -> str:
    """The line said just before a task starts when it has no name of its own."""
    return "OK " + title_for(config) + ", I am doing this work."


def completed(config, did: str = "") -> str:
    """The line after the work is done: past tense about what is now true.

    "Notepad is open, sir" rather than "opening Notepad" said twice, and
    "It is done, sir" when the action has no better past tense of its own.
    """
    if did:
        return did + ", " + title_for(config) + "."
    return "It is done, " + title_for(config) + "."


def introduction(config) -> str:
    """Kept for callers that still ask; it no longer describes itself."""
    return "How can I help you, " + title_for(config) + "?"


def news_enabled(config) -> bool:
    """News is off unless he turns it on."""
    return bool(config.get("news_enabled"))
