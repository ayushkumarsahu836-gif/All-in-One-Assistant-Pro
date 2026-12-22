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
    """How to address him: sir, or ma'am when the gender setting is female."""
    gender = str(config.get("assistant_gender") or config.get("user_title") or "").strip().lower()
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
    """The first thing it says, by itself, when it starts."""
    from . import roles

    when = part_of_day(now)
    title = title_for(config)
    said = when + ", " + title + ". " + roles.name_of(config) + " is ready."
    if weather:
        said += " " + weather
    if news:
        said += " " + news
    return said + " Type help for the command list."


def acknowledge(config, doing: str) -> str:
    """A short line said just before a quick action, such as opening a program."""
    return "OK " + title_for(config) + ", " + doing + "."


def started(config) -> str:
    """The line said just before a task starts, in his words."""
    return "OK " + title_for(config) + ", I am doing this work."


def completed(config) -> str:
    """The line after something that took a moment."""
    return "Task completed, " + title_for(config) + "."


def introduction(config) -> str:
    """Who it is and what it does, in two sentences, when asked."""
    from . import roles

    return (roles.name_of(config) + " is your assistant on this computer. It answers "
            "questions, opens programs, keeps notes and timers, reads the weather, and "
            "speaks every answer, and it asks before it changes anything.")


def news_enabled(config) -> bool:
    """News is off unless he turns it on."""
    return bool(config.get("news_enabled"))
