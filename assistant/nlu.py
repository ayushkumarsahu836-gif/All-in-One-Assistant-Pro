"""Understanding ordinary sentences.

The command registry only knows its own command words. This module sits in
front of it and recognises the way people actually ask for the same things:
"what is the time", "how much battery is left", "set a timer for ten
minutes", "search for train times".

Two rules keep it safe:

* it only ever maps to a command that exists, and
* it never maps to a command marked dangerous. Deleting a file, shutting
  down, typing into another window and turning permissions on still need
  their own words typed on purpose, with their own confirmation.

Anything it does not understand falls through untouched, so the assistant
answers with the same "I do not know that command" message and suggestions
it always gave.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, List, Optional, Sequence, Tuple

#: Words that are both commands and the start of a sentence. For these the
#: sentence layer is asked first, because "open notepad" means the app, not a
#: file called notepad.
OPENERS = frozenset({"open", "kholo", "start", "launch", "run", "find", "search", "note", "say"})

#: Commands the intent layer must never reach, whatever the sentence says.
NEVER = frozenset({"delete", "remove", "shutdown", "poweroff", "restart", "reboot", "lock", "type", "typeinto"})


@dataclass(frozen=True)
class Mapping:
    """A sentence understood as a command."""

    command: str
    args: Tuple[str, ...] = ()
    phrase: str = ""


NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
    "seventy": 70, "eighty": 80, "ninety": 90, "a": 1, "an": 1,
}

UNITS = {
    "second": 1, "seconds": 1, "sec": 1, "secs": 1,
    "minute": 60, "minutes": 60, "min": 60, "mins": 60,
    "hour": 3600, "hours": 3600, "hr": 3600, "hrs": 3600,
}

SPECIAL_DURATIONS = (
    ("half an hour", 1800),
    ("half hour", 1800),
    ("quarter of an hour", 900),
    ("quarter hour", 900),
    ("an hour and a half", 5400),
    ("one and a half hours", 5400),
    ("hour and a half", 5400),
)

POLITE_PREFIXES = (
    "please", "hey", "ok", "okay", "hi", "hello", "assistant",
    "can you", "could you", "would you", "will you", "do you know",
    "tell me", "show me", "give me", "i want to", "i need to", "help me",
)


def parse_duration(text: str) -> Tuple[Optional[int], str]:
    """(seconds, what is left over) from '10 minutes', 'ninety seconds', 'half an hour'.

    A bare number means minutes, exactly like the timer command.
    """
    spoken = " ".join((text or "").replace("-", " ").split())
    if not spoken:
        return None, ""
    lowered = spoken.lower()
    for phrase, seconds in SPECIAL_DURATIONS:
        if lowered.startswith(phrase):
            rest = spoken[len(phrase):].strip()
            rest = re.sub(r"^(and|for)\s+", "", rest, flags=re.IGNORECASE).strip()
            return seconds, rest
    tokens = spoken.split()
    total = 0
    number: Optional[int] = None
    used = 0
    for token in tokens:
        word = token.lower()
        if used == 0 and word in {"for", "in", "after", "about", "around"}:
            used += 1
            continue
        if token.isdigit():
            number = (number or 0) + int(token)
            used += 1
            continue
        if word in NUMBER_WORDS:
            number = (number or 0) + NUMBER_WORDS[word]
            used += 1
            continue
        if word in UNITS and number is not None:
            total += number * UNITS[word]
            number = None
            used += 1
            continue
        if word == "and" and total:
            used += 1
            continue
        break
    if total == 0 and number is not None:
        total = number * 60
    if total <= 0:
        return None, lowered
    rest = " ".join(tokens[used:]).strip()
    rest = re.sub(r"^(for|and)\s+", "", rest, flags=re.IGNORECASE).strip()
    return total, rest


def prepare(line: str) -> Tuple[str, str]:
    """(what was typed, in its own case, and the same text in lower case).

    Politeness and trailing punctuation are removed from both, so the two
    strings line up character for character. Matching uses the lower case
    copy; anything taken out of the sentence, such as a search or a path, is
    read from the original, so its capitals survive.
    """
    text = " ".join((line or "").strip().split())
    text = text.strip(" ?.!,;:")
    changed = True
    while changed:
        changed = False
        for prefix in POLITE_PREFIXES:
            lowered = text.lower()
            if lowered == prefix:
                continue
            if lowered.startswith(prefix + " ") or lowered.startswith(prefix + ","):
                text = text[len(prefix) + 1:].strip(" ?.!,;:")
                changed = True
    return text, text.lower()


def normalise(line: str) -> str:
    """The lower case form used for matching."""
    return prepare(line)[1]


def _slice(match: "re.Match", original: str, group: int = 1) -> str:
    """The matched group, taken from the original text so capitals survive."""
    start, end = match.span(group)
    if start < 0:
        return ""
    return original[start:end].strip()


def _plain(command: str, args: Sequence[str] = ()) -> Callable[..., Mapping]:
    def handler(match: re.Match, line: str, original: str = "") -> Mapping:
        return Mapping(command, tuple(args), line)

    return handler


def _search(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    query = _slice(match, original or line).strip("\"'")
    if not query:
        return Mapping("search", (), line)
    return Mapping("search", tuple(query.split()), line)


def _note(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    text = _slice(match, original or line)
    if not text:
        return Mapping("note", ("add",), line)
    return Mapping("note", ("add",) + tuple(text.split()), line)


def _timer(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    rest = _slice(match, original or line)
    seconds, label = parse_duration(rest)
    if seconds is None:
        return Mapping("timer", (), line)
    if seconds > 24 * 3600:
        return Mapping("timer", (str(seconds) + "s",), line)
    args: List[str] = [str(seconds) + "s"]
    if label:
        args.extend(label.split())
    return Mapping("timer", tuple(args), line)


def _volume(match: re.Match, line: str, original: str = "") -> Mapping:
    word = ""
    for group in match.groups():
        if group:
            word = group.lower()
            break
    if word in {"up", "louder", "badhao"}:
        return Mapping("volume", ("up",), line)
    if word in {"down", "quieter", "softer", "kam"}:
        return Mapping("volume", ("down",), line)
    return Mapping("volume", ("mute",), line)


def _speak(match: re.Match, line: str, original: str = "") -> Mapping:
    word = ""
    for group in match.groups():
        if group:
            word = group.lower()
            break
    if word == "on":
        return Mapping("speak", ("on",), line)
    return Mapping("speak", ("off",), line)


def _open(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    target = _slice(match, original or line).strip("\"'").strip()
    if not target:
        return None
    lowered = target.lower()
    if lowered in {"settings", "settings menu", "settings screen", "the settings"}:
        return Mapping("menu", (), line)
    from .commands.apps import KNOWN_APPS

    if lowered in KNOWN_APPS:
        return Mapping("app", (lowered,), line)
    if re.search(r"\s+(folder|directory)$", lowered):
        name = re.sub(r"\s+(folder|directory)$", "", target).strip()
        return Mapping("files", (name,), line) if name else Mapping("files", (), line)
    if any(char in target for char in ("\\", "/")) or lowered.startswith(("http", "www.")):
        return Mapping("open", (target,), line)
    if re.search(r"\.[a-z0-9]{2,4}$", lowered):
        return Mapping("open", (target,), line)
    return Mapping("app", (target,), line)


PATTERNS: Tuple[Tuple[re.Pattern, Callable[[re.Match, str], Optional[Mapping]]], ...] = (
    (re.compile(r"^(?:what(?:'s| is)? the (?:time|date)(?: now)?|what time is it|what(?:'s| is)? today(?:\'s date)?|(?:the )?(?:time|date)(?: now| please)?|current (?:time|date)|tell the time|kitne baje(?: hain?)?|samay kya hai)$"), _plain("time")),
    (re.compile(r"^(?:what(?:'s| is)? the battery(?: level| percentage| status| charge)?|how much battery(?: is left| do i have| percentage)?|battery(?: level| status| percentage| charge)?|battery kitni(?: hai)?)$"), _plain("battery")),
    (re.compile(r"^(?:how much (?:disk )?space(?: is (?:there )?(?:free|left))?|how much (?:free )?space(?: is (?:free|left))?|(?:free )?disk space|free space|storage(?: space)?)$"), _plain("disk")),
    (re.compile(r"^(?:what(?:'s| is)? my (?:ip|ip address|network address)|my ip(?: address)?|network address)$"), _plain("ip")),
    (re.compile(r"^(?:what(?:'s| is)? (?:the |my )?version|which version(?: is this)?|what version is this|version number)$"), _plain("version")),
    (re.compile(r"^(?:check (?:for )?(?:an? )?(?:update|updates|new version)|is there (?:a )?new(?:er)? version|any (?:new )?updates?|update check)$"), _plain("update")),
    (re.compile(r"^(?:what can you do|what do you do|show (?:the )?(?:commands|command list)|list (?:the )?commands|what are (?:your|the) commands)$"), _plain("help")),
    (re.compile(r"^(?:what can i say|what (?:sentences|phrases)(?: can i say| work)?|which sentences(?: work)?|list (?:the )?(?:sentences|phrases))$"), _plain("phrases")),
    (re.compile(r"^(?:check everything|run (?:a )?(?:checkup|self ?test)|what works(?: here| on this machine)?|self ?test|checkup)$"), _plain("doctor")),
    (re.compile(r"^(?:repeat(?: that)?|say that again|say it again|again|what did you say|kya kaha)$"), _plain("repeat")),
    (re.compile(r"^(?:list (?:my )?timers|show (?:my )?timers|what timers(?: are running)?|timers? running|how (?:much|long) (?:time )?(?:is )?left(?: on (?:my|the) timers?)?|time left on (?:my|the) timers?|what(?:\'s| is)? left(?: on (?:my|the) timers?)?)$"), _plain("timers")),
    (re.compile(r"^(?:cancel|stop|delete) (?:the|my) timers?$"), _plain("canceltimer")),
    (re.compile(r"^(?:list (?:my )?notes|show (?:my )?notes|read (?:my )?notes|what are my notes|any notes)$"), _plain("note", ("list",))),
    (re.compile(r"^(?:open (?:the )?settings(?: menu| screen)?|settings (?:menu|screen)|change (?:the )?settings|configure(?: the assistant)?|menu)$"), _plain("menu")),
    (re.compile(r"^(?:search(?: the web)? for|search|google for|google|look up|dhundo)\s+(.+)$"), _search),
    (re.compile(r"^(?:make a note(?: that| saying)?|add a note(?: that| saying)?|note that|note down|likho)\s+(.+)$"), _note),
    (re.compile(r"^(?:set (?:a |the )?timer(?: for)?|start (?:a |the )?timer(?: for)?|timer for|remind me (?:in|after))\s*(.*)$"), _timer),
    (re.compile(r"^(?:turn (?:the )?(?:volume|sound) (up|down)|(?:volume|sound) (up|down)|(louder|quieter|softer)|(?:mute|unmute)(?: the (?:volume|sound))?|awaaz (badhao|kam karo))$"), _volume),
    (re.compile(r"^(?:turn (?:the )?voice (on|off)|voice (on|off)|speak (on|off)|stop talking|be quiet)$"), _speak),
    (re.compile(r"^(?:open|start|launch|run|kholo)\s+(?:the\s+|my\s+)?(.+?)$"), _open),
)


def interpret(line: str, registry=None) -> Optional[Mapping]:
    """Understand one typed line as a command, or return None."""
    original, lowered = prepare(line)
    if not lowered:
        return None
    for pattern, handler in PATTERNS:
        match = pattern.match(lowered)
        if match is None:
            continue
        mapping = handler(match, lowered, original)
        if mapping is None:
            continue
        if mapping.command in NEVER:
            continue
        if registry is not None:
            command = registry.get(mapping.command)
            if command is None or command.danger:
                continue
        return mapping
    return None


def examples() -> List[Tuple[str, str]]:
    """Sentences that work, and the command each one runs."""
    return [
        ("what is the time", "time"),
        ("what is the date", "time"),
        ("what's the battery", "battery"),
        ("how much battery is left", "battery"),
        ("how much disk space is free", "disk"),
        ("what is my ip address", "ip"),
        ("what version is this", "version"),
        ("check for updates", "update"),
        ("what can you do", "help"),
        ("what can i say", "phrases"),
        ("check everything", "doctor"),
        ("open notepad", "app notepad"),
        ("launch calculator", "app calculator"),
        ("open the downloads folder", "files Downloads"),
        ("search for train times", "search train times"),
        ("look up how to tie a tie", "search how to tie a tie"),
        ("set a timer for ten minutes", "timer 10"),
        ("remind me in half an hour", "timer 30"),
        ("what timers are running", "timers"),
        ("cancel the timer", "canceltimer"),
        ("make a note that the exam is on Monday", "note add ..."),
        ("list my notes", "note list"),
        ("turn the volume up", "volume up"),
        ("louder", "volume up"),
        ("stop talking", "speak off"),
        ("say that again", "repeat"),
        ("open settings", "menu"),
    ]
