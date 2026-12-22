"""Countdown timers."""
from __future__ import annotations

from ..registry import registry
from ..result import fail, ok
from ..timers import describe


def parse_duration(text: str):
    """Turn '5', '5m', '90s', '1h30m' into seconds. None when unreadable."""
    text = (text or "").strip().lower()
    if not text:
        return None
    if text.isdigit():
        return (int(text) * 60) or None
    units = {"h": 3600, "m": 60, "s": 1}
    total = 0
    number = ""
    for char in text:
        if char.isdigit():
            number += char
            continue
        if char in units and number:
            total += int(number) * units[char]
            number = ""
            continue
        return None
    if number:
        total += int(number) * 60
    return total or None


#: Words that name a unit on their own, straight after the number. The grammar
#: is `timer <minutes | 90s | 1h30m> [label]`, so "timer 2 minutes tea" is two
#: minutes labelled "tea", not two minutes labelled "minutes tea".
UNIT_WORDS = {
    "s": 1, "sec": 1, "secs": 1, "second": 1, "seconds": 1,
    "m": 60, "min": 60, "mins": 60, "minute": 60, "minutes": 60,
    "h": 3600, "hr": 3600, "hrs": 3600, "hour": 3600, "hours": 3600,
}


def split_duration(words):
    """The length and the label, from the words after `timer`.

    A unit word that follows a plain number belongs to the length: the label
    starts after it. Anything else keeps its old meaning, so "timer 10 tea" is
    still ten minutes labelled "tea".
    """
    words = list(words)
    if not words:
        return None, ""
    first = words[0].strip().lower()
    seconds = parse_duration(first)
    if seconds is None:
        return None, ""
    rest = words[1:]
    if rest and first.isdigit():
        unit = UNIT_WORDS.get(rest[0].strip().lower())
        if unit is not None:
            seconds = int(first) * unit
            rest = rest[1:]
    return seconds, " ".join(rest).strip()


@registry.command(
    "timer",
    "Starts a countdown that speaks when it ends. Minutes by default.",
    "timer <minutes | 90s | 1h30m> [label]",
    category="timers",
    aliases=("countdown",),
    example="timer 10 tea",
)
def cmd_timer(ctx, args):
    if not args:
        return fail("How long? For example: timer 10, or timer 90s, or timer 1h30m.")
    seconds, label = split_duration(args)
    if seconds is None:
        return fail("I could not read that time. Use minutes like 10, or 90s, or 1h30m.")
    if seconds > 24 * 3600:
        return fail("That is longer than a day. Nothing was started.")
    timer = ctx.timers.add(seconds, label)
    message = "Timer " + str(timer.number) + " set for " + describe(seconds)
    if label:
        message += ", " + label
    return ok(message + ".")


@registry.command(
    "timers",
    "Lists the timers that are still running.",
    "timers",
    category="timers",
)
def cmd_timers(ctx, args):
    active = ctx.timers.active()
    if not active:
        return ok("No timers are running.")
    lines = ["Timers running:"]
    for timer in active:
        line = "  " + str(timer.number) + ": " + describe(timer.remaining()) + " left"
        if timer.label:
            line += ", " + timer.label
        lines.append(line)
    return ok("\n".join(lines))


@registry.command(
    "canceltimer",
    "Cancels one timer by its number.",
    "canceltimer <number>",
    category="timers",
    aliases=("stoptimer",),
)
def cmd_canceltimer(ctx, args):
    if not args or not args[0].isdigit():
        return fail("Which timer? Type timers to see the numbers.")
    timer = ctx.timers.cancel(int(args[0]))
    if timer is None:
        return fail("There is no running timer with that number.")
    return ok("Timer " + str(timer.number) + " cancelled.")
