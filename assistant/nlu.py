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
    #: True when the sentence named the command itself ("shut down", "delete
    #: that file"). Those may be gated commands: the sentence asked for them by
    #: name, and the command still asks for its own confirmation.
    explicit: bool = False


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


#: Words people add after the thing they actually want. They are not part of an
#: app name, a search or a note, so they are trimmed off the end of what is taken.
TRAILING_POLITE = ("please", "pls", "plz", "thanks", "thank you", "for me",
                   "now", "asap", "sir", "madam", "yaar")


def trim_polite(text: str) -> str:
    """The request without the please, the thanks and the sir on the end."""
    trimmed = (text or "").strip().strip(" ?.!,;:\"'")
    changed = True
    while changed:
        changed = False
        lowered = trimmed.lower()
        for word in TRAILING_POLITE:
            if lowered == word:
                return ""
            if lowered.endswith(" " + word) or lowered.endswith("," + word):
                trimmed = trimmed[:len(trimmed) - len(word)].strip(" ,?.!;:\"'")
                changed = True
                break
    return trimmed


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
    query = trim_polite(_slice(match, original or line))
    if not query:
        return Mapping("search", (), line)
    return Mapping("search", tuple(query.split()), line)


def _note(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    text = trim_polite(_slice(match, original or line))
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


#: Which way a volume request goes. The words people use are many; the command
#: takes only up, down or mute, so every word is turned into one of those.
LOUDER = frozenset({"up", "louder", "increase", "raise", "boost", "higher", "badhao", "tez"})
QUIETER = frozenset({"down", "quieter", "softer", "lower", "reduce", "decrease", "kam", "ghatao"})


def _volume(match: re.Match, line: str, original: str = "") -> Mapping:
    said = " ".join(group.lower() for group in match.groups() if group)
    words = set(said.replace("-", " ").split())
    if "unmute" in words:
        # Turning the sound back on is the same request as turning it up.
        return Mapping("volume", ("up",), line)
    if words & LOUDER:
        return Mapping("volume", ("up",), line)
    if words & QUIETER:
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


def _weather_hi(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    place = trim_polite(match.group(1) or "")
    if place:
        return Mapping("weather", tuple(place.split()), line)
    return Mapping("weather", (), line)


def _weather(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    place = trim_polite(match.group(1) or "")
    if place:
        return Mapping("weather", tuple(place.split()), line)
    return Mapping("weather", (), line)


def _place(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    """The place he is in, said once, so the weather stops guessing it."""
    named = trim_polite(match.group(1) or "") if match.groups() else ""
    if named:
        return Mapping("place", tuple(named.split()), line)
    return Mapping("place", (), line)


def _names(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    """The names the microphone is told to expect, and adding one to that list."""
    action = (match.group(1) or "").strip().lower()
    rest = trim_polite(match.group(2) or "")
    if action == "forget":
        action = "remove"
    if action:
        return Mapping("names", tuple([action] + rest.split()), line, explicit=True)
    if not rest:
        return Mapping("names", (), line, explicit=True)
    return None


def _close_window(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    name = trim_polite(match.group(1) or "")
    name = re.sub(r"\s+(?:window|app|program)$", "", name).strip()
    if name.lower() in {"this", "that", "it", "the", "current", ""}:
        # "Close this window" names no window; the command will say which one it
        # closed, so it is still the right command to reach.
        return Mapping("closewindow", (), line, explicit=True)
    if not name:
        return None
    return Mapping("closewindow", tuple(name.split()), line, explicit=True)


def _open(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    target = trim_polite(_slice(match, original or line))
    if not target:
        return None
    lowered = target.lower()
    if lowered in {"settings", "settings menu", "settings screen", "the settings"}:
        return Mapping("menu", (), line)
    from .commands.apps import KNOWN_APPS

    if lowered in KNOWN_APPS:
        return Mapping("app", (lowered,), line)
    if lowered in {"documents", "downloads", "desktop", "pictures", "music", "videos",
                   "my documents", "my downloads", "my pictures", "my music",
                   "my videos", "home", "my files"}:
        return Mapping("open", (lowered,), line)
    if re.search(r"\s+(folder|directory)$", lowered):
        name = re.sub(r"\s+(folder|directory)$", "", target).strip()
        return Mapping("files", (name,), line) if name else Mapping("files", (), line)
    if any(char in target for char in ("\\", "/")) or lowered.startswith(("http", "www.")):
        return Mapping("open", (target,), line)
    if re.search(r"\.[a-z0-9]{2,4}$", lowered):
        return Mapping("open", (target,), line)
    return Mapping("app", (target,), line)


def _explicit(command: str) -> Callable[..., Mapping]:
    """A pattern that named the command itself, so a gated one may be returned."""

    def handler(match: re.Match, line: str, original: str = "") -> Mapping:
        args: Tuple[str, ...] = ()
        if command == "delete":
            target = trim_polite(match.group(1) or "")
            if not target:
                return Mapping(command, (), line, explicit=True)
            args = tuple(target.split())
        return Mapping(command, args, line, explicit=True)

    return handler


def _ask(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    question = (match.group(1) or "").strip()
    return Mapping("ask", tuple(question.split()), line) if question else None


def _bolo(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    words = (match.group(1) or "").strip()
    return Mapping("bolo", tuple(words.split()), line) if words else None


def _switchto(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    name = trim_polite(match.group(1) or "")
    return Mapping("switchto", tuple(name.split()), line) if name else None


def _type_out(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    words = ""
    for group in match.groups():
        if group:
            words = group.strip()
            break
    return Mapping("type", tuple(words.split()), line, explicit=True)


def _screenshot(match: re.Match, line: str, original: str = "") -> Mapping:
    """A picture of the screen, or of the window in front."""
    asked = (match.group(1) or "").strip().lower() if match.groups() else ""
    if "window" in asked:
        return Mapping("screenshot", ("window",), line)
    return Mapping("screenshot", (), line)


def _type_enter(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    """Type the words and press Enter, in one step."""
    text = (match.group(1) or "").strip()
    if not text:
        return None
    return Mapping("typein", tuple(text.split()), line)


def _window(match: re.Match, line: str, original: str = "") -> Mapping:
    """The window itself: snapped, put back, the desktop, the task view."""
    action = (match.group(1) or "").strip().lower()
    return Mapping("window", tuple(action.split()), line, explicit=True)


def _media(match: re.Match, line: str, original: str = "") -> Mapping:
    """Play, pause or skip what is playing."""
    action = (match.group(1) or "").strip().lower()
    return Mapping("media", tuple(action.split()), line, explicit=True)


def _key_times(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    """A key pressed a number of times, in the words people use for it."""
    keys = (match.group(1) or "").strip()
    count = (match.group(2) or "").strip().lower()
    words = {"once": 1, "twice": 2, "thrice": 3, "one": 1, "two": 2, "three": 3,
             "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
    times = int(count) if count.isdigit() else words.get(count, 0)
    if not keys or not times:
        return None
    return Mapping("press", tuple(keys.split()) + (str(times), "times"), line, explicit=True)


def _pointer(command: str) -> Callable[..., Mapping]:
    """A sentence that names what to click, for the click verbs beyond a plain click."""

    def handler(match: re.Match, line: str, original: str = "") -> Mapping:
        target = ""
        for group in match.groups():
            if group:
                target = group.strip()
                break
        return Mapping(command, tuple(target.split()), line, explicit=True)

    return handler


def _todo(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    words = ""
    for group in match.groups():
        if group:
            words = group.strip()
            break
    if not words:
        return Mapping("todo", ("list",), line)
    return Mapping("todo", tuple(["add"] + words.split()), line)


def _brightness(match: re.Match, line: str, original: str) -> Optional[Mapping]:
    said = line
    if any(word in said for word in ("down", "dimmer", "decrease", "lower")):
        return Mapping("brightness", ("down",), original)
    return Mapping("brightness", ("up",), original)


def _pull(match: re.Match, line: str, original: str) -> Optional[Mapping]:
    name = (match.group(1) or "").strip()
    return Mapping("pull", (name,) if name else (), original)


def _plan(match: re.Match, line: str, original: str) -> Optional[Mapping]:
    wanted = (match.group(1) or "").strip()
    return Mapping("plan", tuple(wanted.split()), original) if wanted else None


def _files(match: re.Match, line: str, original: str) -> Optional[Mapping]:
    folder = ""
    for group in match.groups():
        if group:
            folder = group.strip()
            break
    return Mapping("files", (folder,) if folder else (), original)


def _propose(match: re.Match, line: str, original: str) -> Optional[Mapping]:
    wanted = (match.group(1) or "").strip()
    return Mapping("propose", tuple(wanted.split()), original)


#: The words people say for the four operations.
_OPERATIONS = (
    ("multiplied by", "*"), ("times", "*"), ("multiply by", "*"), ("into", "*"),
    ("divided by", "/"), ("divide by", "/"), ("over", "/"),
    ("plus", "+"), ("added to", "+"), ("and", "+"),
    ("minus", "-"), ("take away", "-"), ("less", "-"),
)


def _numbers_as_digits(text: str) -> str:
    """"twelve times eight" becomes "12 * 8", so a spoken sum can be worked out."""
    said = " " + text.lower().strip() + " "
    for word, sign in _OPERATIONS:
        said = said.replace(" " + word + " ", " " + sign + " ")
    for word, value in sorted(NUMBER_WORDS.items(), key=lambda pair: -len(pair[0])):
        said = re.sub(r"\b" + re.escape(word) + r"\b", str(value), said)
    return " ".join(said.split())


def _calc(match: re.Match, line: str, original: str) -> Optional[Mapping]:
    wanted = ""
    for group in match.groups():
        if group:
            wanted = group.strip()
            break
    if not wanted:
        return None
    spoken = _numbers_as_digits(wanted)
    # Only a real sum is taken here: "what is the weather" must not become a sum.
    if not re.search(r"[0-9]", spoken) or not re.search(r"[+\-*/]", spoken):
        return None
    return Mapping("calc", tuple(spoken.split()), original)


#: The everyday commands, in the words people actually say them. Each one names
#: its command plainly, so it runs without a guess and without the model.
def _spell(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    word = (match.group(1) or "").strip()
    if not word:
        return None
    return Mapping("spell", (word,), line)


def _convert(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    amount = (match.group(1) or "").strip()
    source = (match.group(2) or "").strip()
    target = (match.group(3) or "").strip()
    if not (amount and source and target):
        return None
    return Mapping("convert", (amount, source, target), line)


def _until(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    when = (match.group(1) or "").strip()
    if not when:
        return None
    return Mapping("until", tuple(when.split()), line)


def _worldtime(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    where = (match.group(1) or "").strip()
    if not where:
        return None
    return Mapping("worldtime", tuple(where.split()), line)


def _percent(match: re.Match, line: str, original: str = "") -> Optional[Mapping]:
    part = (match.group(1) or "").strip()
    whole = (match.group(2) or "").strip()
    if not (part and whole):
        return None
    return Mapping("percent", (part, "of", whole), line)


EVERYDAY_PATTERNS: Tuple[Tuple[re.Pattern, Callable[[re.Match, str], Optional[Mapping]]], ...] = (
    (re.compile(r"^(?:how do you spell|how to spell|spell|spelling of|spell it)(?: the word)?[ :]+([a-zA-Z0-9@._ -]+)$"), _spell),
    (re.compile(r"^(?:convert|how many [a-z]+ (?:are|is) in)[ ]*([\d.,]+)\s*([a-zA-Z]+)\s*(?:to|in|into)\s*([a-zA-Z]+)$"), _convert),
    (re.compile(r"^([\d.,]+)\s*([a-zA-Z]+)\s+(?:to|in|into)\s+([a-zA-Z]+)$"), _convert),
    (re.compile(r"^(?:how many days (?:until|till|to)|days until|until|how long until|how long to)[ ]+(.+)$"), _until),
    (re.compile(r"^(?:what time is it in|what is the time in|time in|time at|worldtime|clock in)[ ]+(.+)$"), _worldtime),
    (re.compile(r"^(?:what is |whats |what's |calculate )?([\d.,]+)\s*(?:percent|per cent)\s*of\s*([\d.,]+)$"), _percent),
    (re.compile(r"^what is ([\d.,]+) percent of ([\d.,]+)$"), _percent),
    (re.compile(r"^(?:flip a coin|toss a coin|heads or tails)$"), _plain("random", ("coin",))),
    (re.compile(r"^(?:roll a (?:dice|die)|throw a (?:dice|die))$"), _plain("random", ("dice",))),
    (re.compile(r"^(?:speak|talk|read) (?:more )?slow(?:ly|er)$"), _plain("slower")),
    (re.compile(r"^(?:speak|talk|read) (?:more )?(?:fast|faster|quickly|quicker)$"), _plain("faster")),
)

PATTERNS: Tuple[Tuple[re.Pattern, Callable[[re.Match, str], Optional[Mapping]]], ...] = (
    # The list the microphone is given, asked for by its own name, so a
    # sentence about counting words still reaches count.
    (re.compile(r"^(?:names|vocabulary)(?: (add|remove|forget|reset|list|show))?(?:[ :]+(.+))?$"),
     _names),
    # Commands that name themselves, first: "shut down" is not "close", and a
    # sentence that says the word must reach the command it names.
    (re.compile(r"^(?:shut ?down|shutdown|power off)(?: (?:the )?(?:computer|pc|machine|system))?(?: karo)?$"), _explicit("shutdown")),
    (re.compile(r"^(?:restart|reboot)(?: (?:the )?(?:computer|pc|machine|system))?(?: karo)?$"), _explicit("restart")),
    (re.compile(r"^(?:lock(?: the)?(?: screen| computer)?|screen lock|lock karo)$"), _explicit("lock")),
    (re.compile(r"^(?:sleep|go to sleep|put the computer to sleep|computer ko sleep karo)$"), _explicit("sleep")),
    (re.compile(r"^(?:delete|remove|hatao)\s+(?:the\s+|this\s+|that\s+)?(.+)$"), _explicit("delete")),
    (re.compile(r"^(?:exit|quit|close the assistant|assistant band karo)$"), _explicit("exit")),
    (re.compile(r"^(?:triple[ -]?click|triple[ -]?tap) (?:number |on number )?(\d{1,3})$"), _pointer("tripleclick")),
    (re.compile(r"^(?:triple[ -]?click|triple[ -]?tap) (?:on )?(?:the )?(.+)$"), _pointer("tripleclick")),
    (re.compile(r"^(?:double[ -]?click|double[ -]?tap) (?:number |on number )?(\d{1,3})$"), _pointer("doubleclick")),
    (re.compile(r"^(?:double[ -]?click|double[ -]?tap) (?:on )?(?:the )?(.+)$"), _pointer("doubleclick")),
    (re.compile(r"^(?:right[ -]?click|right[ -]?tap) (?:number |on number )?(\d{1,3})$"), _pointer("rightclick")),
    (re.compile(r"^(?:right[ -]?click|right[ -]?tap) (?:on )?(?:the )?(.+)$"), _pointer("rightclick")),
    (re.compile(r"^(?:snap|move) (?:the )?(?:window )?(?:to the |to )?(left|right|up|down)$"), _window),
    (re.compile(r"^(minimise|minimize|maximise|maximize|restore)(?: the)?(?: window)?$"), _window),
    (re.compile(r"^(show desktop|show the desktop|go to desktop|go home|task view|show task view|task switcher|list all windows|show all windows|switch window|switch windows)$"), _window),
    (re.compile(r"^(?:media )?(play|pause|play pause|resume|next|next track|skip|previous|previous track|last track)(?: music| track| song)?$"), _media),
    (re.compile(r"^(?:media stop|stop the music)$"), _media),
    (re.compile(r"^(?:press|hit|send) (.+?) (\w+) times$"), _key_times),
    (re.compile(r"^(?:type|write)(?: this| that)? (.+?) and (?:press |hit )?enter$"), _type_enter),
    (re.compile(r"^(?:type|type this|type that)(?:\s+(.+))?$"), _type_out),
    (re.compile(r"^(?:add|put)\s+(?:it\s+)?(?:to\s+)?(?:my\s+)?(?:to-?do|todo|task)\s+list(?:\s+(.+))?$|^(?:to-?do|todo)\s+(?:add\s+)?(.+)$"), _todo),
    (re.compile(r"^(?:what(?:'s| is)? the (?:time|date)(?: now)?|what time is it|what(?:'s| is)? today(?:\'s date)?|(?:the )?(?:time|date)(?: now| please)?|current (?:time|date)|tell the time|kitne baje(?: hain?)?|samay kya hai)$"), _plain("time")),
    (re.compile(r"^(?:what(?:'s| is)? (?:the |my )?battery(?: level| percentage| status| charge)?(?: at| now)?|how much battery(?: is (?:left|remaining)| do i have(?: left)?| have i got(?: left)?| percentage| power)?(?: left| remaining)?|how(?:'s| is) (?:the |my )?battery(?: doing| level)?|battery(?: level| status| percentage| charge)?|battery kitni(?: hai| bachi)?)$"), _plain("battery")),
    (re.compile(r"^(?:how much (?:disk )?space(?: is (?:there )?(?:free|left))?|how much (?:free )?space(?: is (?:free|left))?|(?:free )?disk space|free space|storage(?: space)?)$"), _plain("disk")),
    (re.compile(r"^(?:what(?:'s| is)? my (?:ip|ip address|network address)|my ip(?: address)?|network address)$"), _plain("ip")),
    (re.compile(r"^(?:what(?:'s| is)? (?:the |my )?version|which version(?: is this)?|what version is this|version number)$"), _plain("version")),
    (re.compile(r"^(?:check (?:for )?(?:an? )?(?:update|updates|new version)|is there (?:a )?new(?:er)? version|any (?:new )?updates?|update check)$"), _plain("update")),
    (re.compile(r"^(?:what can you do|what do you do|show (?:the )?(?:commands|command list)|list (?:the )?commands|what are (?:your|the) commands|help(?: me)?|i need help|how do i use (?:this|you))$"), _plain("help")),
    (re.compile(r"^(?:what(?:'s| is)? the weather(?: like)?(?: today| outside| now)?|how(?:'s| is) the weather(?: like)?(?: today| outside)?|weather(?: today| report| forecast)?)(?: (?:in|at|for) (.+))?$"), _weather),
    (re.compile(r"^(?:my place is|i live in|set (?:my )?place(?: to)?|place)\s+(.+)$"), _place),
    (re.compile(r"^(?:where am i|what(?:'s| is)? my place|which place(?: is mine)?|my place|place|what place(?: is this)?)$"), _plain("place")),
    (re.compile(r"^(?:what(?:'s| is)? in front|which window(?: is this| has focus)?|what window(?: is this)?|front)$"), _plain("front")),
    (re.compile(r"^(?:read (?:out )?(?:the )?window(?: in front)?|read (?:what is )?on (?:the )?(?:screen|window)|read the screen)$"), _plain("readwindow")),
    (re.compile(r"^(?:screenshot|screen ?shot|take a screenshot|take a picture)(?: of)?(?: (?:the )?(?:screen|whole screen|window|window in front))?$"), _screenshot),
    (re.compile(r"^(?:read (?:the )?clipboard|what(?:'s| is)? (?:on )?the clipboard|what did i copy|what is copied)$"), _plain("clipboard")),
    (re.compile(r"^(?:everything(?: it can do)?|list everything|inventory|all commands|what have you got)$"), _plain("everything")),
    (re.compile(r"^(?:what can i say|what (?:sentences|phrases)(?: can i say| work)?|which sentences(?: work)?|list (?:the )?(?:sentences|phrases))$"), _plain("phrases")),
    (re.compile(r"^(?:check everything|run (?:a )?(?:checkup|self ?test)|what works(?: here| on this machine)?|self ?test|checkup)$"), _plain("doctor")),
    (re.compile(r"^(?:repeat(?: that)?|say that again|say it again|again|what did you say|kya kaha)$"), _plain("repeat")),
    (re.compile(r"^(?:list (?:my )?timers|show (?:my )?timers|what timers(?: are running)?|timers? running|how (?:much|long) (?:time )?(?:is )?left(?: on (?:my|the) timers?)?|time left on (?:my|the) timers?|what(?:\'s| is)? left(?: on (?:my|the) timers?)?)$"), _plain("timers")),
    (re.compile(r"^(?:cancel|stop|delete) (?:the|my) timers?$"), _plain("canceltimer")),
    (re.compile(r"^(?:list (?:my )?notes|show (?:my )?notes|read (?:my )?notes|what are my notes|any notes)$"), _plain("note", ("list",))),
    (re.compile(r"^(?:notes|app ?notes) for (?:the )?(.+?)(?: app)?$"), _plain("appnote", ("list",))),
    (re.compile(r"^(?:what are|show|list) (?:my |the )?app ?notes(?: for (?:the )?(.+?))?$"), _plain("appnote", ("list",))),
    (re.compile(r"^(?:open (?:the )?settings(?: menu| screen)?|settings (?:menu|screen)|change (?:the )?settings|configure(?: the assistant)?|menu)$"), _plain("menu")),
    # Hinglish puts the verb at the end: "chrome kholo", not "open chrome".
    (re.compile(r"^(?:please )?(.+?)\s+(?:kholo|khol do|kholiye|open karo|chalu karo)$"), _open),
    (re.compile(r"^(?:mausam|weather)(?: (?:batao|bata do|kaisa hai|kaisa h|kaise hai))?(?: (.+?) (?:mein|me))?$"), _weather_hi),
    (re.compile(r"^(?:timer|alarm) (?:lagao|laga do|set karo|shuru karo)\s*(.+)$"), _timer),
    (re.compile(r"^(?:ek )?(?:note|yaad) (?:likho|likh do|karo)\s+(.+)$"), _note),
    (re.compile(r"^(?:volume|awaaz|sound) (up|down|tez|kam|badhao|ghatao)(?: karo| kar do| kar)?$"), _volume),
    (re.compile(r"^(?:search(?: the web)? for|search|google for|google|look up|dhundo)\s+(.+)$"), _search),
    (re.compile(r"^(?:make a note(?: that| saying)?|add a note(?: that| saying)?|take a note(?: that| saying)?|write (?:this|that) down(?: that| saying)?[: ]?|jot down|note that|note down|likho)\s*(.+)$"), _note),
    (re.compile(r"^(?:set (?:a |the )?timer(?: for)?|start (?:a |the )?timer(?: for)?|timer for|remind me (?:in|after))\s*(.*)$"), _timer),
    (re.compile(r"^(?:(?:turn|put|make) (?:the )?(?:volume|sound) (up|down)|(increase|raise|boost|lower|reduce|decrease) (?:the )?(?:volume|sound)|(?:turn it|make it|make this|it|a bit|a little) (up|down|louder|quieter|softer)|(?:volume|sound) (up|down)|(louder|quieter|softer)|(mute|unmute)(?: the (?:volume|sound))?|awaaz (badhao|kam karo))$"), _volume),
    (re.compile(r"^(?:turn (?:the )?voice (on|off)|voice (on|off)|speak (on|off)|stop talking|be quiet)$"), _speak),
    # The gaps a plain-English sweep of the whole command list found: each of
    # these was a command a person could not reach by saying what they wanted.
    (re.compile(r"^(?:make (?:the )?screen |screen |display |turn (?:the )?screen )?(?:brighter|dimmer|brightness (?:up|down)|up|down)$|^(?:increase|decrease|raise|lower) (?:the )?(?:screen )?brightness$"), _brightness),
    (re.compile(r"^(?:check everything|check (?:the )?(?:machine|computer)|run (?:a )?checkup|self ?test|what works(?: here| on this machine)?|is everything working|checkup|doctor)$"), _plain("doctor")),
    (re.compile(r"^(?:can you hear me|is the microphone (?:working|on)|microphone (?:check|status)|is my mic working|mic check|can this machine hear me)$"), _plain("mic")),
    (re.compile(r"^(?:start listening|listen(?: to me)?|start the microphone|turn the microphone on|sunna shuru karo)$"), _plain("listen")),
    (re.compile(r"^(?:what|which) (?:models?|ai models?)(?: are (?:there|available))?(?: can i use)?$|^(?:list|show) (?:the )?(?:models?|ai models?)$"), _plain("models")),
    (re.compile(r"^(?:which|what) (?:ai )?model (?:am i|is) (?:using|set|chosen|active)|^(?:current|active) (?:ai )?model$"), _plain("aimodel")),
    (re.compile(r"^(?:set ?up|set ?up the (?:model|assistant)|choose (?:a|the) model(?: set ?up)?|first ?time set ?up)$"), _plain("setup")),
    (re.compile(r"^pull (?:a |the )?model(?: (.+))?$"), _pull),
    (re.compile(r"^(?:plan|make a plan for|work out how to)\s+(.+)$"), _plan),
    (re.compile(r"^(?:what is (?:in|inside) (?:this|my|the) folder(?: (.+))?|list (?:this|my|the) folder(?: (.+))?|what files are (?:here|there))$"), _files),
    (re.compile(r"^(?:close|shut|band karo)\s+(?:the\s+|my\s+)?(.+?)(?: window)?$"), _close_window),
    (re.compile(r"^(?:propose|write|suggest) (?:a |an )?(?:new )?skill(?: that)?(?: (.+))?$"), _propose),
    (re.compile(r"^(?:calc(?:ulate)?|work out|how much is|what is)\s+(.+)$"), _calc),
    (re.compile(r"^(?:what voice ?access (?:words|commands)(?: are there)?|which voice ?access words|voice ?access words|voice access)$"), _plain("voiceaccess")),
    # The gaps a plain-English sweep of the whole command list found.
    (re.compile(r"^(?:where (?:do|can) i get (?:an? )?(?:api )?key|api key(?: page)?|key page|how do i get (?:an? )?(?:api )?key|which key do i need)$"), _plain("apikey")),
    (re.compile(r"^(?:ask (?:the )?(?:model|ai|assistant)|ask)\s+(.+)$"), _ask),
    (re.compile(r"^(?:say|bolo|speak)\s+(?:this|ye|yeh)?\s*(.+)$"), _bolo),
    (re.compile(r"^(?:who are you|what are you|what is this|introduce yourself|apna intro do|tum kaun ho)$"), _plain("intro")),
    (re.compile(r"^(?:how do i (?:report|send) (?:a )?(?:problem|bug|feedback)|send feedback|give feedback|feedback)$"), _plain("feedback")),
    (re.compile(r"^(?:run (?:a )?checkup|check what works(?: here)?|is everything working|self ?test|checkup|doctor)$"), _plain("doctor")),
    (re.compile(r"^(?:stop|stop it|stop now|ruko|bas)$"), _plain("stop")),
    (re.compile(r"^(?:switch to|focus|bring up)\s+(?:the\s+|my\s+)?(.+)$"), _switchto),
    (re.compile(r"^(?:what|which) (?:is|are) my (?:api )?keys?$|^(?:list|show) (?:my )?(?:api )?keys$"), _plain("keys")),
    (re.compile(r"^(?:open|start|launch|run|kholo)\s+(?:the\s+|my\s+)?(.+?)$"), _open),
    (re.compile(r"^(?:close|shut|band karo)\s+(?:the\s+|my\s+)?(.+?)$"), _close_window),
)


def interpret(line: str, registry=None) -> Optional[Mapping]:
    """Understand one typed line as a command, or return None."""
    original, lowered = prepare(line)
    if not lowered:
        return None
    for pattern, handler in EVERYDAY_PATTERNS + PATTERNS:
        match = pattern.match(lowered)
        if match is None:
            continue
        mapping = handler(match, lowered, original)
        if mapping is None:
            continue
        if mapping.command in NEVER and not mapping.explicit:
            continue
        if registry is not None:
            command = registry.get(mapping.command)
            if command is None:
                continue
            if command.danger and not mapping.explicit:
                # A gated command reached by a pattern that did not name it is
                # dropped: deleting, shutting down and locking still need their
                # own words, and then their own confirmation.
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


#: Words too common to point at any one command. They are dropped before a
#: phrase is scored, so "how much battery is there" and "battery" weigh the same.
_COMMON = frozenset("""
a an the is are was were be been being am do does did can could will would should
i me my mine we us you your it its this that these those of to for in on at with
about please what which who how much many now there here tell show give check get
and or but so if then than as by from up down out off over just only also very
hai hain kya mera meri mujhe kitna kitni batao bata kar karo kar do de dena chahiye
""".split())


def _keywords(text: str) -> set:
    """The words of a phrase that could point at a command."""
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    kept = set()
    for word in words:
        if word in _COMMON or len(word) < 3:
            continue
        # A plural and its singular are the same word for this purpose.
        if len(word) > 4 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        kept.add(word)
    return kept


@dataclass(frozen=True)
class Guess:
    """One command a phrase might mean, and how strongly it points at it."""

    command: str
    score: int
    because: str = ""


def guess(phrase: str, registry, limit: int = 3) -> List["Guess"]:
    """The commands a phrase could mean, best first.

    The command list is the vocabulary: every name, every alias and every
    summary is a way of saying what the command does. A phrase lands on the
    command whose words it shares, which is what makes "how much battery" and
    "check my battery" reach the battery command without a pattern for each
    phrasing. Dangerous commands are never guessed: they still need their own
    words, typed on purpose.
    """
    if registry is None:
        return []
    words = _keywords(phrase)
    if not words:
        return []
    scored: List[Guess] = []
    try:
        commands = list(registry.all())
    except Exception:
        return []
    for command in commands:
        if getattr(command, "danger", False):
            continue
        name = str(getattr(command, "name", "") or "")
        if not name or name in NEVER:
            continue
        name_words = _keywords(name.replace("_", " "))
        alias_words = set()
        for alias in getattr(command, "aliases", ()) or ():
            alias_words |= _keywords(alias.replace("_", " "))
        summary_words = _keywords(str(getattr(command, "summary", "") or ""))
        score = 0
        because = ""
        if words & name_words:
            score += 6 * len(words & name_words)
            because = "its name"
        if words & alias_words:
            score += 5 * len(words & alias_words)
            because = because or "another name for it"
        if words & summary_words:
            score += 2 * len(words & summary_words)
            because = because or "what it does"
        if score:
            scored.append(Guess(name, score, because))
    scored.sort(key=lambda guess_item: (-guess_item.score, guess_item.command))
    return scored[:limit]


def resolve(phrase: str, registry, ask: Optional[Callable[[str], str]] = None) -> Optional[Mapping]:
    """Understand a phrase by its words when no pattern matched it.

    One clear winner is taken. Two commands the phrase fits equally well are put
    to him as a question - "Did you mean the battery, or the disk space?" - which
    is better than either guessing or claiming the command does not exist. With
    no way to ask, an equal match is left alone, so the caller's own message
    still names both.
    """
    ranked = guess(phrase, registry)
    if not ranked:
        return None
    best = ranked[0]
    # A command's own name or another name for it is a strong sign; what it
    # does, in its own words, is a weaker one. Either is enough when nothing
    # else comes close, which is what makes "what is using my memory" reach
    # processes without a pattern written for that sentence.
    if best.score < 4:
        return None
    rivals = [item for item in ranked[1:] if item.score >= best.score - 1]
    if best.because == "its name":
        # The command's own name is the strongest sign there is: a rival that
        # only shares another name for it, or what it does, is not a tie.
        rivals = [item for item in rivals if item.because == "its name"]
    elif best.because == "another name for it":
        rivals = [item for item in rivals if item.because in ("its name", "another name for it")]
    if not rivals:
        return Mapping(best.command, (), phrase)
    if ask is None:
        return None
    names = [best.command] + [item.command for item in rivals[:2]]
    question = ("Did you mean " + ", ".join(names[:-1]) + " or " + names[-1] + "? "
                "Say the name of the one you want: ")
    try:
        answer = str(ask(question) or "").strip().lower()
    except Exception:
        return None
    for name in names:
        if answer == name or answer == name.replace(" ", ""):
            return Mapping(name, (), phrase)
    return None
