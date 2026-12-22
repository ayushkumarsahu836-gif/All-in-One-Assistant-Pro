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


def acknowledge(config, doing: str) -> str:
    """A short line said just before a quick action, such as opening a program."""
    return "OK " + title_for(config) + ", " + doing + "."


def started(config) -> str:
    """The line said just before a task starts, in his words."""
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
