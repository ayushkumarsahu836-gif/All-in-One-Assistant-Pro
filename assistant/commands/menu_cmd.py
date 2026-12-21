"""The settings screen: numbers, spoken prompts, keyboard only.

Nothing here needs a mouse or a working screen. Every choice is a number,
every question is spoken as well as printed, and an empty answer always
closes the screen without changing anything.
"""
from __future__ import annotations

from typing import List

from .. import speech
from ..registry import registry
from ..result import fail, ok

CHOICES = 5


def voice_state(ctx) -> str:
    return "on" if ctx.speaker.enabled else "off"


def voice_name(ctx) -> str:
    chosen = str(ctx.config.get("speech_voice") or "")
    return chosen if chosen else "the default voice"


def screen_text(ctx) -> str:
    """The whole screen, as words, in the order it is spoken."""
    return "\n".join(
        [
            "Settings. Type a number and press Enter.",
            "  1. Voice: " + voice_state(ctx),
            "  2. Voice to use: " + voice_name(ctx),
            "  3. Speaking speed: " + str(ctx.config.get("speech_rate")),
            "  4. Read out every setting",
            "  5. Close the settings screen",
        ]
    )


def _save(ctx, key: str, value) -> str:
    """Store one setting and say plainly what happened."""
    try:
        stored = ctx.config.set(key, value)
    except (KeyError, ValueError) as exc:
        return "That value could not be used: " + str(exc) + ". Nothing was changed."
    try:
        ctx.config.save()
    except OSError:
        return "Changed for this session only: the settings file could not be saved."
    return key + " is now " + str(stored) + "."


def _toggle_voice(ctx) -> str:
    if ctx.speaker.enabled:
        ctx.speaker.enabled = False
        message = _save(ctx, "speech_enabled", False)
        return "The voice is off. Answers are still printed as text. " + message
    if not ctx.speaker.backend.available:
        return "No voice was found on this machine, so there is nothing to turn on. Text output still works."
    ctx.speaker.enabled = True
    return "The voice is on. " + _save(ctx, "speech_enabled", True)


def _choose_voice(ctx) -> str:
    voices = speech.list_voices()
    if not voices:
        return (
            "This machine does not offer a choice of voice. On Windows the list comes from "
            "the installed voices; here the assistant uses whatever voice it found."
        )
    lines = ["Voices on this machine. Type the number you want, or 0 for the default."]
    for index, name in enumerate(voices, start=1):
        lines.append("  " + str(index) + ". " + name)
    ctx.emit("\n".join(lines))
    answer = ctx.ask("Voice number: ").strip()
    if not answer:
        return "Nothing was changed."
    if answer == "0":
        ctx.speaker.apply(voice="")
        return "Using the default voice. " + _save(ctx, "speech_voice", "")
    if not answer.isdigit() or not 1 <= int(answer) <= len(voices):
        return "That is not one of the numbers on the screen. Nothing was changed."
    chosen = voices[int(answer) - 1]
    changed = ctx.speaker.apply(voice=chosen)
    message = _save(ctx, "speech_voice", chosen)
    if not changed:
        message += " It takes effect when you start the assistant again."
    return message


def _choose_rate(ctx) -> str:
    ctx.emit("Speaking speed. Type a number from minus 10, the slowest, to 10, the fastest. Zero is normal.")
    answer = ctx.ask("Speed: ").strip().lower()
    if not answer:
        return "Nothing was changed."
    if answer in {"slower", "slow"}:
        answer = str(max(-10, int(ctx.config.get("speech_rate")) - 1))
    if answer in {"faster", "fast"}:
        answer = str(min(10, int(ctx.config.get("speech_rate")) + 1))
    if answer in {"normal", "default"}:
        answer = "0"
    try:
        number = int(answer)
    except ValueError:
        return "That is not a number. Nothing was changed."
    if not -10 <= number <= 10:
        return "The speed has to be between minus 10 and 10. Nothing was changed."
    changed = ctx.speaker.apply(rate=number)
    message = _save(ctx, "speech_rate", number)
    if not changed:
        message += " It takes effect when you start the assistant again."
    return message


def _read_everything(ctx) -> str:
    from .core import SETTING_HELP

    lines = ["Every setting, and where it is kept."]
    for key in ctx.config.keys():
        lines.append("  " + key + " = " + str(ctx.config.get(key)))
        help_text = SETTING_HELP.get(key, "")
        if help_text:
            lines.append("      " + help_text)
    lines.append("Settings file: " + str(ctx.config.path))
    return "\n".join(lines)


@registry.command(
    "menu",
    "Opens the settings screen: numbered choices, spoken prompts, keyboard only.",
    "menu",
    category="settings",
    aliases=("setup", "configure"),
    example="menu",
)
def cmd_menu(ctx, args):
    """One number at a time until the screen is closed."""
    changes: List[str] = []
    while True:
        ctx.emit(screen_text(ctx))
        answer = ctx.ask("Number: ").strip().lower()
        if answer in {"", "5", "close", "exit", "quit", "band"}:
            break
        made_a_change = answer in {"1", "2", "3"}
        if answer == "1":
            said = _toggle_voice(ctx)
        elif answer == "2":
            said = _choose_voice(ctx)
        elif answer == "3":
            said = _choose_rate(ctx)
        elif answer == "4":
            said = _read_everything(ctx)
        else:
            said = "Please type a number from 1 to " + str(CHOICES) + "."
        ctx.emit(said)
        if made_a_change and "Nothing was changed" not in said:
            changes.append(said)
    closing = "The settings screen is closed."
    if changes:
        closing += " " + str(len(changes)) + " change" + ("" if len(changes) == 1 else "s") + " made in this visit."
    else:
        closing += " Nothing was changed."
    return ok(closing)


@registry.command(
    "voices",
    "Lists the voices this machine offers.",
    "voices",
    category="settings",
    aliases=("voicelist",),
)
def cmd_voices(ctx, args):
    names = speech.list_voices()
    if not names:
        return ok(
            "This machine does not report a list of voices. "
            "On Windows the list comes from the installed voices; "
            "elsewhere the assistant uses whatever voice it found."
        )
    lines = ["Voices on this machine:"]
    for name in names:
        lines.append("  " + name)
    lines.append("Choose one with: menu, then 2.")
    return ok("\n".join(lines))
