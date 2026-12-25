"""Live listening: the parts that need no microphone, so they can be proven now.

The microphone itself cannot be tested here, and it must not be built before he
has said yes to an open microphone. Everything else can be: whether a level is
speech at all, when a phrase has finished, what the mode does in each state, and
the rule that decides whether a phrase is for the app.

THE SILENCE RULE, which is the part that matters most to him
-----------------------------------------------------------
When the mode is on, the room talks all day. Anything the app hears that is not
for it must be invisible: no beep, no spoken line, no text in the answers pane,
no "I did not catch that". Not a refusal, not a quiet acknowledgement, nothing
at all. He must not be able to tell from the app whether a television was on.

Two things make that a guarantee rather than a hope.

First, the mode acts only on a sentence that begins with its name, "assistant",
or the name he has given it, or "computer". Without that, reading the room as
commands is not safe: "the door is open" reads as the command open door, and
"shut the window" reads as close the window. A room sentence would act. With the
name in front, a phrase that is not addressed to the app never reaches anything.

Second, the decision is in one place, `classify`, with one caller,
`LiveListener.handle_text`. Only a phrase that is addressed to the app and reads
as a command reaches anything that speaks, writes or beeps. A test feeds a
corpus of room sentences, including ones that would otherwise parse, through the
listener and asserts that the sink received nothing at all. There is no second
path: the listener does not say what it heard, does not say when it heard
nothing, and does not chime. The only sounds the mode makes are the ones he
causes by turning it on and off.

When speaker recognition arrives, the name in front is what it can relax, and
not before.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable, Optional

from . import dictation

#: How the level stream is read. A level is the loudness of one short sample,
#: nought to a hundred. The two thresholds are apart on purpose: a phrase that
#: starts has to be clearly loud, and it only ends when it is clearly quiet, so
#: a word that trails off is not cut in half.
@dataclass(frozen=True)
class Gate:
    floor: int = 6
    start: int = 18
    stop: int = 10
    #: How long the room has to be quiet before the phrase is over.
    silence_seconds: float = 1.2
    #: A phrase can never run longer than this, however loud the room is.
    longest_seconds: float = 15.0


DEFAULT_GATE = Gate()


class LevelGate:
    """Whether a level counts as speech, with a floor and two thresholds."""

    def __init__(self, gate: Gate = DEFAULT_GATE) -> None:
        self.gate = gate
        self.speaking = False

    def feed(self, level: int) -> bool:
        """Take one level, and answer whether it is speech."""
        loudness = max(0, int(level or 0))
        if self.speaking:
            if loudness < self.gate.stop:
                self.speaking = False
        elif loudness >= self.gate.start and loudness >= self.gate.floor:
            self.speaking = True
        return self.speaking


class EndOfPhrase:
    """When the phrase being heard is over.

    Speech, then quiet for long enough, ends it. A short gap between words does
    not, which is the whole point: he pauses in the middle of a sentence and the
    sentence must survive the pause.
    """

    def __init__(self, gate: Gate = DEFAULT_GATE) -> None:
        self.gate = gate
        self.started_at = 0.0
        self.last_voice = 0.0
        self.heard_anything = False

    def reset(self) -> None:
        self.started_at = 0.0
        self.last_voice = 0.0
        self.heard_anything = False

    def feed(self, speaking: bool, now: float) -> str:
        """"quiet" while nothing is happening, "speech" inside a phrase, "ended" once."""
        if speaking:
            if not self.heard_anything:
                self.heard_anything = True
                self.started_at = now
            self.last_voice = now
            if now - self.started_at >= self.gate.longest_seconds:
                # A room that never goes quiet would otherwise hold the mode in
                # one endless phrase. The limit is on the phrase, not on the quiet.
                self.reset()
                return "ended"
            return "speech"
        if not self.heard_anything:
            return "quiet"
        if now - self.last_voice >= self.gate.silence_seconds:
            self.reset()
            return "ended"
        return "speech"


#: The words a sentence can start with to be for the app. The name he gave the
#: assistant is added to these, so "hey <name>" works as well as "assistant".
WAKE_WORDS = ("assistant", "computer", "hey assistant", "ok assistant", "hey computer")


def wake_words(name: str = "") -> tuple:
    """Every opening a sentence may start with to be addressed to the app."""
    found = list(WAKE_WORDS)
    chosen = " ".join((name or "").split()).strip().lower()
    if chosen:
        found.extend([chosen, "hey " + chosen, "ok " + chosen])
    return tuple(dict.fromkeys(found))


def strip_wake(text: str, name: str = "") -> str:
    """The sentence without the name in front, or "" when it was not addressed to the app."""
    said = " ".join((text or "").split())
    lowered = said.lower()
    for opening in sorted(wake_words(name), key=len, reverse=True):
        if lowered == opening:
            return ""
        if lowered.startswith(opening + " ") or lowered.startswith(opening + ","):
            rest = said[len(opening):].lstrip(" ,")
            return " ".join(rest.split())
    return ""


def classify(text: str, name: str = "",
             reads: Optional[Callable[[str], bool]] = None) -> str:
    """Whether a phrase is for the app: "act" or "ignore".

    Addressed to the app first, then read as a command. "ignore" means nothing
    at all happens, which is what keeps the room invisible: a sentence that is
    not addressed to the app is dropped before it is read as anything.
    """
    rest = strip_wake(text, name)
    if not rest:
        return "ignore"
    check = reads or dictation.reads_as_a_command
    try:
        return "act" if check(rest) else "ignore"
    except Exception:
        return "ignore"


class LiveListener:
    """The mode itself: on, listening, a whole sentence heard, acting, back to listening.

    It owns no microphone and no speaker. `tick` is fed a level and answers
    whether a phrase has just finished, so the caller can go and recognise it;
    `handle_text` is fed what was recognised and answers what to do. Both are
    plain functions, so the whole thing runs in a test with nothing plugged in.
    """

    def __init__(self, gate: Gate = DEFAULT_GATE, name: str = "",
                 reads: Optional[Callable[[str], bool]] = None,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.gate = gate
        self.name = name
        self.clock = clock
        self.levels = LevelGate(gate)
        self.phrase = EndOfPhrase(gate)
        self.reads = reads
        self.last_words = ""
        self._state = "off"
        self._acting = False

    @property
    def state(self) -> str:
        """off, listening, or acting."""
        return self._state

    def start(self) -> str:
        self._state = "listening"
        self._acting = False
        self.levels = LevelGate(self.gate)
        self.phrase.reset()
        return self._state

    def stop(self) -> str:
        self._state = "off"
        self._acting = False
        self.phrase.reset()
        return self._state

    def tick(self, level: int, now: Optional[float] = None) -> str:
        """One level sample: "listen" when a whole phrase has just finished, else ""."""
        if self._state != "listening":
            return ""
        moment = self.clock() if now is None else now
        speaking = self.levels.feed(level)
        verdict = self.phrase.feed(speaking, moment)
        if verdict == "ended":
            self._state = "acting"
            return "listen"
        return ""

    def finished_acting(self) -> None:
        """The phrase was dealt with: go back to listening for the next one."""
        if self._state == "acting":
            self._state = "listening"
            self.levels = LevelGate(self.gate)
            self.phrase.reset()

    def handle_text(self, text: str) -> str:
        """What to do with a phrase: "act" or "ignore", and ignore means silence.

        The phrase handed to the command is the sentence with the name taken off,
        so "assistant open notepad" runs open notepad and not a sentence starting
        with the name.
        """
        self.last_words = strip_wake(text, self.name)
        verdict = classify(text, name=self.name, reads=self.reads)
        if verdict == "ignore":
            self.last_words = ""
            # Nothing is said, written or beeped about a phrase that is not for
            # the app. This line is the guarantee, and a test holds it.
            self.finished_acting()
            return "ignore"
        return "act"
