"""The words Windows' own Voice Access understands, understood here as well.

This is the phrase layer. It turns what he says into a command the rest of the
assistant already has, so nothing is duplicated: "switch to notepad" becomes
the window switch, "volume up" becomes the volume command, "click save"
becomes a click on the control called save.

Three rules:

* Voice Access's own phrasing comes first, because those are the words he
  already knows from Windows;
* his own phrases are added as aliases beside them, never in place of them;
* anything that changes something - a click, a key that edits, closing a
  window - goes through the confirmation its command already has, so a
  misheard word cannot delete a file.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple


@dataclass(frozen=True)
class Plan:
    """One spoken phrase, understood as one command."""

    command: str
    args: Tuple[str, ...] = ()
    heard_as: str = ""

    def line(self) -> str:
        """The command line this plan is the same as."""
        return " ".join((self.command,) + tuple(self.args)).strip()


def _number(word: str, default: int = 3) -> int:
    """A small count said as a word or a number."""
    words = {
        "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
        "seven": 7, "eight": 8, "nine": 9, "ten": 10, "a": 1, "an": 1,
        "once": 1, "twice": 2, "thrice": 3,
    }
    text = (word or "").strip().lower()
    if not text:
        return default
    if text.isdigit():
        return max(1, min(30, int(text)))
    return words.get(text, default)


def small_count(word: str, default: int = 1) -> int:
    """A small count said as a word or a number, for callers outside this module."""
    return _number(word, default)


def _clean(text: str) -> str:
    return " ".join((text or "").lower().replace(",", " ").split())


#: Keys that edit, and the keys they are made of. Voice Access's own names.
EDIT_PHRASES = {
    "select all": "control a", "select everything": "control a",
    "select all text": "control a",
    "copy": "control c", "copy that": "control c", "copy this": "control c",
    "paste": "control v", "paste that": "control v", "paste it": "control v",
    "cut": "control x", "cut that": "control x",
    "undo": "control z", "undo that": "control z",
    "redo": "control y", "redo that": "control y",
    "save": "control s", "save that": "control s", "save this": "control s",
    "delete that": "delete", "delete this": "delete", "delete it": "delete",
    # Selecting and deleting by word and by line: Voice Access's own ranges.
    "select previous word": "control shift left", "select last word": "control shift left",
    "select next word": "control shift right",
    "select previous line": "control shift up", "select last line": "control shift up",
    "select next line": "control shift down",
    "delete previous word": "control backspace", "delete last word": "control backspace",
    "delete next word": "control delete",
    # Getting to the ends of things.
    "go to the beginning of the line": "home", "go to the start of the line": "home",
    "go to the end of the line": "end",
    "go to the beginning of the document": "control home", "go to the top": "control home",
    "go to the end of the document": "control end", "go to the bottom": "control end",
    "press enter": "enter", "press space": "space", "press tab": "tab",
    "press escape": "escape", "press backspace": "backspace",
    "press delete": "delete", "new line": "enter",
    "show desktop": "win d", "task view": "win tab",
    "start menu": "win", "open start": "win", "open the start menu": "win",
    "minimise": "alt space n", "minimize": "alt space n",
    "minimise the window": "alt space n", "minimize the window": "alt space n",
    "maximise": "alt space x", "maximize": "alt space x",
    "maximise the window": "alt space x", "maximize the window": "alt space x",
    "restore": "alt space r", "restore the window": "alt space r",
    # Closing a window is not a bare key press: it goes to closewindow, which
    # asks first and names the window. See the "close the window" entry below.
    "switch window": "alt tab", "next window": "alt tab",
    "previous window": "alt shift tab",
    "refresh": "f5", "reload": "f5", "find on this page": "control f",
    "print": "control p", "open a new tab": "control t", "close this tab": "control w",
}

#: His own words, kept beside Voice Access's rather than replacing them.
ALIASES = {
    "kholo": "open", "khol do": "open", "chalu karo": "open",
    "band karo": "close", "band": "close", "bajao": "volume up",
    "awaaz badhao": "volume up", "awaaz kam karo": "volume down",
    "awaaz band karo": "volume mute", "numbers dikhao": "show numbers",
    "screen ke numbers": "show numbers", "upar karo": "scroll up",
    "neeche karo": "scroll down", "agla window": "next window",
    "dhundho": "search the web for", "khojo": "search the web for",
}

#: What a sentence may say to make the numbers appear, and to take them away.
NUMBER_WORDS = ("show numbers", "show me the numbers", "show numbers here",
                "what numbers are here", "numbers on screen", "show the numbers")
HIDE_NUMBERS = ("hide numbers", "close numbers", "hide the numbers", "numbers off")

#: The instant commands Freefall has and Windows Voice Access has no words for:
#: the browser's own keys. A match runs with no model call, no network and no
#: key, through the same safety gate as everything else.
#: The window itself, in the words people use for it. Written down rather than
#: read from a pattern, because these are the phrases that must win over a
#: command word that happens to look the same: "task view" is the Windows key,
#: not the to-do list.
WINDOW_PHRASES = {
    "minimise": "minimise", "minimize": "minimise",
    "minimise the window": "minimise", "minimize the window": "minimise",
    "maximise": "maximise", "maximize": "maximise",
    "maximise the window": "maximise", "maximize the window": "maximise",
    "restore": "restore", "restore window": "restore",
    "restore the window": "restore", "put the window back": "restore",
    "unmaximise": "restore", "unmaximize": "restore",
    "show desktop": "show desktop", "show the desktop": "show desktop",
    "go to desktop": "show desktop", "go home": "show desktop",
    "minimise all windows": "show desktop", "minimize all windows": "show desktop",
    "task view": "task view", "show task view": "task view",
    "task switcher": "task view", "show task switcher": "task view",
    "list all windows": "task view", "show all windows": "task view",
    "switch window": "switch", "switch windows": "switch", "next app": "switch",
    "snap window left": "snap left", "snap window right": "snap right",
    "snap window up": "snap up", "snap window down": "snap down",
}

#: What each media word does. Written down for the same reason.
MEDIA_PHRASES = {
    "play": "play", "play music": "play", "resume": "play",
    "pause": "pause", "pause music": "pause",
    "media play": "play", "media pause": "pause", "media play pause": "play pause",
    "next track": "next track", "next song": "next track", "skip": "next track",
    "media next": "next track", "media next track": "next track",
    "previous track": "previous track", "last track": "previous track",
    "previous song": "previous track", "media previous": "previous track",
    "stop the music": "stop", "media stop": "stop",
}

INSTANT_KEYS = {
    "next tab": "control tab",
    "go to the next tab": "control tab",
    "previous tab": "control shift tab",
    "last tab": "control shift tab",
    "zoom in": "control =",
    "zoom out": "control -",
    "reset zoom": "control 0",
    "go back": "alt left",
    "go forward": "alt right",
    "reload the page": "f5",
    "refresh the page": "f5",
    "new tab": "control t",
    # His own words, beside the English ones rather than instead of them.
    "agla tab": "control tab",
    "pichla tab": "control shift tab",
    "bada karo": "control =",
    "chhota karo": "control -",
    "aage jao": "alt right",
    "peeche jao": "alt left",
}

#: A page is this many notches of the wheel, and half a page is half of that.
PAGE_NOTCHES = 10

#: The last scroll, so "a little more" and "another page" mean the same scroll
#: again rather than a new question. Freefall keeps the same 15-second window.
REPEAT_WINDOW_S = 15.0
_LAST_SCROLL = {"direction": "", "count": 0, "at": 0.0}


def _scroll_plan(direction: str, count: int) -> Plan:
    """A scroll, remembered, so the next "more" can repeat it."""
    steps = max(1, min(30, int(count)))
    _LAST_SCROLL.update(direction=direction, count=steps, at=time.monotonic())
    return _as_plan("scroll", direction, str(steps))


def _last_scroll() -> Optional[Tuple[str, int]]:
    """The scroll to repeat, or None when there was none lately."""
    if not _LAST_SCROLL["direction"]:
        return None
    if time.monotonic() - float(_LAST_SCROLL["at"]) > REPEAT_WINDOW_S:
        return None
    return str(_LAST_SCROLL["direction"]), int(_LAST_SCROLL["count"])


def forget() -> None:
    """Forget the last scroll, so a test starts from nothing."""
    _LAST_SCROLL.update(direction="", count=0, at=0.0)


def _as_plan(command: str, *args: str) -> Plan:
    return Plan(command=command, args=tuple(args))


def resolve(text: str, written_only: bool = False) -> Optional[Plan]:
    """The command a spoken phrase means, or None when nothing here matches it.

    `written_only` asks for the phrases that are written down, and nothing read
    out of a pattern. That is what the command line asks first: a phrase in a
    table is exact and cannot be a wrong guess, while a path typed after "open"
    is a sentence that another layer reads better.
    """
    said = _clean(text)
    if not said:
        return None
    for phrase in ALIASES:
        if said == phrase or said.startswith(phrase + " "):
            rest = said[len(phrase):].strip()
            replacement = ALIASES[phrase]
            said = (replacement + (" " + rest if rest else "")).strip()
            break

    # "close" on its own closes the assistant, the same way the Close button does.
    if said in ("close", "close the assistant", "close assistant", "quit", "exit",
                "goodbye", "bye", "close everything", "band karo", "band ho jao"):
        return _as_plan("exit")

    # OpenClaw, by voice, on both of its routes.
    if said in ("openclaw", "check openclaw", "openclaw status"):
        return _as_plan("openclo")
    for module in ("connect", "channels", "install", "gateway", "models", "doctor"):
        if said in ("openclaw " + module, "check openclaw " + module):
            return _as_plan("openclo", module)
    if said in ("openclaw gateway start", "start the openclaw gateway"):
        return _as_plan("openclo", "gateway", "start")
    if said in ("openclaw gateway status", "is the openclaw gateway running"):
        return _as_plan("openclo", "gateway", "status")
    match = re.match(r"^openclaw send (\w+) to (\S+) (.+)$", said)
    if match:
        return _as_plan("openclo", "send", match.group(1), match.group(2), match.group(3))
    match = re.match(r"^(?:ask )?openclaw(?: to)? (.+)$", said)
    if match:
        return _as_plan("openclo", "ask", match.group(1).strip())

    if said in NUMBER_WORDS or said.startswith("show numbers"):
        return _as_plan("numbers")
    if said in HIDE_NUMBERS:
        return _as_plan("numbers", "hide")

    if said in WINDOW_PHRASES:
        return _as_plan("window", WINDOW_PHRASES[said])
    if said in MEDIA_PHRASES:
        return _as_plan("media", MEDIA_PHRASES[said])

    # The window itself: snapped, put back, the desktop, the task view.
    match = re.match(r"^(?:snap|move) (?:the )?(?:window )?(?:to the |to )?(left|right|up|down)$",
                     said)
    if match:
        return _as_plan("window", "snap " + match.group(1))
    if said in ("snap window", "snap the window"):
        return _as_plan("window", "snap left")
    if said in ("restore window", "restore the window", "put the window back",
                "unmaximise", "unmaximize"):
        return _as_plan("window", "restore")
    if said in ("minimise the window", "minimize the window", "minimise", "minimize"):
        return _as_plan("window", "minimise")
    if said in ("maximise the window", "maximize the window", "maximise", "maximize"):
        return _as_plan("window", "maximise")
    if said in ("show desktop", "go to desktop", "go home", "minimise all windows",
                "minimize all windows", "show the desktop"):
        return _as_plan("window", "show desktop")
    if said in ("task view", "show task view", "task switcher", "show task switcher",
                "list all windows", "show all windows"):
        return _as_plan("window", "task view")
    if said in ("switch window", "switch windows", "next app"):
        return _as_plan("window", "switch")

    # The media keys, which a keyboard may not have.
    match = re.match(r"^(?:media )?(play|pause|play pause|resume|next|next track|skip|"
                     r"previous|previous track|last track|stop)(?: music| track| song)?$", said)
    if match and said.split()[0] in ("media", "play", "pause", "resume", "next", "skip",
                                     "previous", "stop"):
        action = match.group(1)
        if action == "next":
            action = "next track"
        if action == "previous":
            action = "previous track"
        return _as_plan("media", action)

    if said in EDIT_PHRASES:
        return _as_plan("press", EDIT_PHRASES[said])
    if said in INSTANT_KEYS:
        return _as_plan("press", *INSTANT_KEYS[said].split())
    if written_only:
        # Everything below here is read out of a pattern, which is a guess about
        # a sentence rather than a phrase that is written down.
        return None

    # click a number, then click a name
    match = re.match(r"^(?:click|tap|press|choose|select) (?:number |on number )(\d{1,3})$", said)
    if match:
        return _as_plan("click", match.group(1))
    match = re.match(r"^(?:click|tap|press|choose|select) (\d{1,3})$", said)
    if match:
        return _as_plan("click", match.group(1))

    # The same two acts again: opening an item is a double click, and the menu
    # is a right click. Voice Access's own words, with and without the hyphen.
    match = re.match(r"^(?:double[ -]?click|double[ -]?tap) (?:number |on number )?(\d{1,3})$", said)
    if match:
        return _as_plan("doubleclick", match.group(1))
    match = re.match(r"^(?:double[ -]?click|double[ -]?tap) (?:on )?(?:the )?(.+)$", said)
    if match:
        return _as_plan("doubleclick", match.group(1).strip())
    match = re.match(r"^(?:triple[ -]?click|triple[ -]?tap) (?:number |on number )?(\d{1,3})$", said)
    if match:
        return _as_plan("tripleclick", match.group(1))
    match = re.match(r"^(?:triple[ -]?click|triple[ -]?tap) (?:on )?(?:the )?(.+)$", said)
    if match:
        return _as_plan("tripleclick", match.group(1).strip())
    match = re.match(r"^(?:right[ -]?click|right[ -]?tap) (?:number |on number )?(\d{1,3})$", said)
    if match:
        return _as_plan("rightclick", match.group(1))
    match = re.match(r"^(?:right[ -]?click|right[ -]?tap) (?:on )?(?:the )?(.+)$", said)
    if match:
        return _as_plan("rightclick", match.group(1).strip())

    match = re.match(r"^(?:click|tap|choose|select) (?:on )?(?:the )?(.+)$", said)
    if match:
        return _as_plan("click", match.group(1).strip())

    # A page at a time, in the words people use for it. These come before the
    # plain scroll below, which would read "three pages" as three notches.
    match = re.match(r"^page (up|down)$", said)
    if match:
        return _scroll_plan(match.group(1), PAGE_NOTCHES)
    match = re.match(r"^scroll (up|down) (?:a|one|1) page$", said)
    if match:
        return _scroll_plan(match.group(1), PAGE_NOTCHES)
    match = re.match(r"^scroll (up|down) (?:half|half a) (?:a )?page$", said)
    if match:
        return _scroll_plan(match.group(1), max(1, PAGE_NOTCHES // 2))
    match = re.match(r"^scroll (up|down) (\w+) pages$", said)
    if match:
        return _scroll_plan(match.group(1), PAGE_NOTCHES * _number(match.group(2), 1))

    match = re.match(r"^scroll (up|down|left|right)(?: (?:by )?(\w+)(?: times| lines| pages)?)?$", said)
    if match:
        return _scroll_plan(match.group(1), _number(match.group(2) or "", 3))
    match = re.match(r"^scroll (up|down) (\d{1,3})$", said)
    if match:
        return _scroll_plan(match.group(1), int(match.group(2)))

    match = re.match(r"^(?:press|hit|send) (.+?) (\w+) times$", said)
    if match:
        keys = match.group(1).strip()
        count = _number(match.group(2), 0)
        if count:
            return _as_plan("press", keys, str(count), "times")

    match = re.match(r"^(?:press|hit|send) (.+)$", said)
    if match:
        keys = match.group(1).strip()
        if keys in EDIT_PHRASES:
            return _as_plan("press", EDIT_PHRASES[keys])
        return _as_plan("press", keys)

    match = re.match(r"^(?:switchto|switch to|switch|go to|activate|focus) "
                     r"(?:the )?(?:window )?(.+)$", said)
    if match:
        return _as_plan("switchto", match.group(1).strip())
    match = re.match(r"^(?:closewindow|closeapp|close) (?:the )?(?:window )?(.+)$", said)
    if match:
        return _as_plan("closewindow", match.group(1).strip())

    match = re.match(r"^(?:open|start|launch|run) (?:the )?(.+)$", said)
    if match:
        target = match.group(1).strip()
        if target in ("settings", "windows settings"):
            return _as_plan("open", "ms-settings:")
        return _as_plan("app", target)

    match = re.match(r"^volume (up|down|mute)(?: (\d{1,2}))?$", said)
    if match:
        args = [match.group(1)]
        if match.group(2):
            args.append(match.group(2))
        return _as_plan("volume", *args)
    if said in ("mute", "mute the sound", "sound off"):
        return _as_plan("volume", "mute")
    if said in ("unmute", "sound on"):
        return _as_plan("volume", "mute")

    match = re.match(r"^brightness (up|down)(?: (\w+))?$", said)
    if match:
        return _as_plan("brightness", match.group(1),
                        str(_number(match.group(2) or "", 10)))
    match = re.match(r"^wi-?fi (on|off)$", said)
    if match:
        return _as_plan("wifi", match.group(1))
    if said in ("turn on wi-fi", "turn on wifi"):
        return _as_plan("wifi", "on")
    if said in ("turn off wi-fi", "turn off wifi"):
        return _as_plan("wifi", "off")

    if said in ("lock", "lock the computer", "lock the screen", "lock computer"):
        return _as_plan("lock")
    if said in ("sleep", "sleep the computer", "go to sleep"):
        return _as_plan("sleep")
    if said in ("restart", "restart the computer", "reboot"):
        return _as_plan("restart")
    if said in ("shut down", "shutdown", "shut down the computer", "power off"):
        return _as_plan("shutdown")
    if said in ("settings", "open settings", "windows settings"):
        return _as_plan("open", "ms-settings:")

    match = re.match(r"^(?:search (?:the web |the internet |online )?for|search|google|look up) (.+)$",
                     said)
    if match:
        return _as_plan("search", match.group(1).strip())

    match = re.match(r"^(?:type|write|dictate|insert) (.+)$", said)
    if match:
        return _as_plan("type", match.group(1).strip())

    # The same scroll again, while it is still the thing he means. "again" on its
    # own is the repeat command, which says the last answer again, so it is not
    # taken here.
    if said in ("do it again", "once more", "same again", "repeat that scroll"):
        remembered = _last_scroll()
        if remembered is not None:
            return _scroll_plan(remembered[0], remembered[1])
    if said in ("a little more", "a bit more", "a little further", "thoda aur"):
        remembered = _last_scroll()
        if remembered is not None:
            return _scroll_plan(remembered[0], max(1, remembered[1] // 2))
    if said in ("another page", "one more page", "next page"):
        remembered = _last_scroll()
        return _scroll_plan(remembered[0] if remembered else "down", PAGE_NOTCHES)

    return None


def describe() -> str:
    """What can be said, grouped the way Voice Access groups it."""
    groups: List[Tuple[str, Sequence[str]]] = (
        ("Opening and closing", ("open notepad", "switch to chrome", "close notepad",
                                 "start menu")),
        ("The window", ("minimise the window", "maximise", "restore the window",
                        "snap window left", "snap window right", "switch window",
                        "task view", "show desktop")),
        ("Clicking", ("show numbers", "click 4", "click save", "double click 4",
                      "triple click 4", "right click 4", "select 3", "hide numbers")),
        ("Keys and editing", ("press control s", "press tab three times", "press alt tab",
                              "select all", "select previous word", "select next line",
                              "copy", "paste", "undo", "delete that", "delete previous word",
                              "press enter", "insert hello", "go to the end of the line",
                              "next tab", "previous tab", "zoom in", "zoom out",
                              "go back", "go forward", "new tab")),
        ("Music and sound", ("next track", "previous track", "pause music", "volume up",
                             "volume mute")),
        ("Scrolling", ("scroll up", "scroll down three times", "scroll left", "scroll right",
                       "page down", "scroll down a page", "a little more", "another page")),
        ("The machine", ("brightness up", "wifi off", "keyboard show",
                         "settings", "lock", "sleep", "restart", "shut down")),
        ("Searching, typing and OpenClaw", ("search the web for train times",
                                           "type hello there",
                                           "ask openclaw to summarise my notes")),
    )
    lines = ["The words Windows Voice Access understands, and the same here:"]
    for title, examples in groups:
        lines.append("")
        lines.append(title + ":")
        lines.append("  " + ", ".join(examples))
    lines.append("")
    lines.append("His own phrases work beside these: kholo, band karo, awaaz badhao, "
                 "awaaz kam karo, numbers dikhao, upar karo, neeche karo.")
    lines.append("Saying close, quit or goodbye closes the assistant completely.")
    return "\n".join(lines)
