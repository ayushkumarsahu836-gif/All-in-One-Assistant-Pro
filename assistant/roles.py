"""The assistant's name, and the role the person picks on first run.

Two small things that change a lot of the experience: what it calls itself, and
what it assumes the person is doing. The role changes how a model is asked to
answer - how long, how much explanation, what it assumes is already known - and
which commands are worth putting in front of the person first.

Both are one question, answered with a number, spoken as well as printed, and
changeable later with `settings set`.
"""
from __future__ import annotations

from typing import Dict, Tuple

DEFAULT_NAME = "All-in-One Assistant Pro"

#: role -> one line, for the first-run question.
ROLES: Dict[str, str] = {
    "student": "studying: short answers, plain words, and the steps shown",
    "developer": "writing code: precise answers, and code it can save for you",
    "writer": "writing: longer answers, tone and structure matter",
    "researcher": "reading and checking: sources, and answers that say what is uncertain",
    "general": "a bit of everything: short answers, plain words",
}

DEFAULT_ROLE = "general"

#: How the model is asked to answer, per role. Kept short: this goes in front of
#: every question, so it costs a few tokens, not a paragraph.
ROLE_PROMPTS: Dict[str, str] = {
    "student": (
        "The person using this is studying. Answer in a few short sentences, in plain "
        "words, and show the steps rather than only the result. Assume no specialist "
        "knowledge, and say plainly when something is a guess."
    ),
    "developer": (
        "The person using this writes code. Be precise, name the file or function you "
        "mean, and give code in one block. Do not explain what a loop is. Say what you "
        "are unsure about."
    ),
    "writer": (
        "The person using this writes for a living. Give longer, well-shaped answers, "
        "mind the tone they asked for, and offer a second way to phrase something when "
        "it matters."
    ),
    "researcher": (
        "The person using this checks facts. Say where a claim comes from, separate what "
        "is known from what is inferred, and name anything you could not check."
    ),
    "general": (
        "Answer in short, plain sentences, and say plainly when you do not know."
    ),
}

#: Commands worth putting first for each role.
HIGHLIGHTED: Dict[str, Tuple[str, ...]] = {
    "student": ("notes", "timer", "calc", "todo", "ask", "code"),
    "developer": ("code", "ask", "find", "folder", "version", "models"),
    "writer": ("ask", "note", "count", "code", "repeat", "speak"),
    "researcher": ("ask", "chat", "find", "models", "keys", "note"),
    "general": ("help", "time", "notes", "timer", "ask", "settings"),
}


def role_question() -> str:
    """The one first-run question, with numbered choices."""
    lines = ["What do you mostly do on this computer? Type the number and press Enter."]
    for index, (name, text) in enumerate(ROLES.items(), start=1):
        lines.append("  " + str(index) + ". " + name + ": " + text)
    lines.append("You can change this later with: settings set role <name>")
    return "\n".join(lines)


def role_from_number(answer: str) -> str:
    """The role a typed number means, or an empty string."""
    text = (answer or "").strip()
    if not text:
        return ""
    names = list(ROLES)
    if text.isdigit() and 1 <= int(text) <= len(names):
        return names[int(text) - 1]
    lowered = text.lower()
    return lowered if lowered in ROLES else ""


def name_of(config) -> str:
    """What the assistant calls itself."""
    chosen = str(config.get("assistant_name") or "").strip()
    return chosen or DEFAULT_NAME


def role_of(config) -> str:
    """The role, or the general one."""
    chosen = str(config.get("role") or "").strip().lower()
    return chosen if chosen in ROLES else DEFAULT_ROLE


def prompt_of(config) -> str:
    """The prompt line, which uses the name."""
    return name_of(config) + "> "


def greeting(config) -> str:
    """The first line on the screen and the first line spoken."""
    from . import style

    role = role_of(config)
    said = style.greeting(config)
    if role != DEFAULT_ROLE:
        said = said.replace(" is ready.", " is ready, set up for " + role + ".", 1)
    return said.replace(" Type help for the command list.",
                        " Type help for the command list, or exit to quit.", 1)


def role_prompt(config) -> str:
    """The sentence put in front of a model's instructions for this role."""
    base = ROLE_PROMPTS.get(role_of(config), ROLE_PROMPTS[DEFAULT_ROLE])
    own = str(config.get("assistant_role") or "").strip()
    if own:
        base += " What it is for, in the words of the person using it: " + own
    return base


def highlighted(config) -> Tuple[str, ...]:
    """The commands worth naming first for this role."""
    return HIGHLIGHTED.get(role_of(config), HIGHLIGHTED[DEFAULT_ROLE])


def describe(config) -> str:
    """One line for the settings screen."""
    return ("Name: " + name_of(config) + ". Role: " + role_of(config) + " ("
            + ROLES.get(role_of(config), "") + ").")
