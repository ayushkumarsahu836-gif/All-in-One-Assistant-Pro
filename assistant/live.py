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

First, the name is the door, and it is said on its own. The mode waits for its
name, "assistant", or the name he has given it, or "computer"; a sentence that
is not the name leaves no trace at all. Saying the name opens one window for
exactly the next sentence, and the mode closes again after it. Without that,
reading the room as commands is not safe: "the door is open" reads as the
command open door, and "shut the window" reads as close the window. He said not
to put the name in front of every command, and this is the way to keep the room
invisible without doing that: the name once, then the command.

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
WAKE_WORDS = ("assistant", "computer", "hey assistant", "ok assistant",
              "hey computer", "ok computer")


def wake_words(name: str = "") -> tuple:
    """Every opening a sentence may start with to be addressed to the app."""
    found = list(WAKE_WORDS)
    chosen = " ".join((name or "").split()).strip().lower()
    if chosen:
        found.extend([chosen, "hey " + chosen, "ok " + chosen])
    return tuple(dict.fromkeys(found))


def is_wake(text: str, name: str = "") -> bool:
    """Whether the whole phrase is the name and nothing else."""
    said = " ".join((text or "").split()).strip(" .,!?").lower()
    return bool(said) and said in wake_words(name)


def classify(text: str, name: str = "",
             reads: Optional[Callable[[str], bool]] = None) -> str:
    """What one sentence is: "act" for a command, "ask" for anything else, "ignore" for the room.

    After the name, a sentence is his, so it is treated exactly as a typed line
    would be: a command is run, and anything else is answered by the model,
    which is what he said he wants ("the rest the assistant can just do").
    Before the name, nothing is anything: that is what keeps the room invisible.
    """
    said = " ".join((text or "").split())
    if not said or is_wake(said, name):
        return "ignore"
    check = reads or dictation.reads_as_a_command
    try:
        return "act" if check(said) else "ask"
    except Exception:
        return "ask"


class LiveSession:
    """The mode with ears: the door, one sentence, the work, the door again.

    `hear` is handed to this, so the microphone is the only thing the tests do
    not provide. Each call records one phrase and closes the microphone again,
    which is the same call a dictation makes. Nothing is said between phrases:
    a phrase that is not the name and not after the name leaves no trace.
    """

    def __init__(self, listener: "LiveListener", hear: Callable[[], object],
                 act: Callable[[str], object], stop: Optional[Callable[[], bool]] = None,
                 say: Optional[Callable[[str], object]] = None,
                 wake_line: str = "",
                 after_say: Optional[Callable[[], object]] = None) -> None:
        self.listener = listener
        self.hear = hear
        self.act = act
        self.stop = stop or (lambda: False)
        self.say = say
        #: What it says when the door opens, and nothing at all when it is empty.
        self.wake_line = wake_line
        #: Waits for that line to finish being spoken before the microphone opens,
        #: so it never talks over the command it has just asked for.
        self.after_say = after_say

    @staticmethod
    def words_of(heard) -> str:
        """The text of one hearing, or "" when nothing came through."""
        if heard is None:
            return ""
        if not bool(getattr(heard, "ok", True)):
            return ""
        return " ".join(str(getattr(heard, "text", "") or "").split())

    def step(self) -> str:
        """One turn: "ignored", "acted", or "stopped". Silence is "ignored"."""
        if self.listener.state == "off":
            return "stopped"
        verdict = self.listener.handle_text(self.words_of(self.hear()))
        if verdict == "ignore":
            # Nothing is said, written or beeped: the room, and the door stays shut.
            return "ignored"
        words = self.listener.last_words
        if verdict == "wake":
            if self.wake_line and self.say:
                self.say(self.wake_line)
                if self.after_say:
                    self.after_say()
            if self.stop():
                return "stopped"
            verdict = self.listener.handle_text(self.words_of(self.hear()))
            if verdict == "ignore":
                self.listener.finished_acting()
                return "ignored"
            words = self.listener.last_words
        try:
            self.act(words)
        finally:
            # Whatever happened, the door shuts: the next thing he says has to
            # start with the name again.
            self.listener.finished_acting()
        return "acted"

    def run(self) -> None:
        """Keep taking turns until the mode is stopped."""
        while not self.stop() and self.listener.state != "off":
            if self.step() == "stopped":
                return


#: The one word said when a long turn starts. It is not commentary between
#: commands: it is the only way a person who cannot see the window can tell that
#: the microphone has opened, and it is said before the microphone opens.
LONG_CUE = "Listening."


def long_cue(config) -> str:
    """The word a long turn starts with, or nothing at all when the mode is off."""
    return LONG_CUE if bool(config.get("long_dictation")) else ""


class LongTurn:
    """One long dictation, the way the reel does it: talk, stop it, it answers.

    The microphone stays open and the voice stays off for the whole turn. It ends
    when he presses the stop control or says stop, and then the words are run at
    once, with no Send to press. A pause in the middle is not the end of the turn,
    which is the difference between this and the door.

    The turn opens with one word, `cue`, said through `say`, and `after_say` runs
    before the first hearing: that is where the caller switches the voice off, so
    the word is heard and nothing after it can talk over him. Both are optional
    and the turn works without them.

    Because the microphone is open for the whole turn, anything said in the room
    joins the command. That is why the word exists and why the turn is meant to
    be ended as soon as he has finished.
    """

    def __init__(self, hear: Callable[[], object], act: Callable[[str], object],
                 stop: Optional[Callable[[], bool]] = None,
                 is_stop: Optional[Callable[[str], bool]] = None,
                 clock: Callable[[], float] = time.monotonic,
                 longest_seconds: float = 120.0,
                 cue: str = "",
                 say: Optional[Callable[[str], object]] = None,
                 after_say: Optional[Callable[[], object]] = None) -> None:
        self.hear = hear
        self.act = act
        self.stop = stop or (lambda: False)
        self.is_stop = is_stop or (lambda text: " ".join(text.lower().split()) == "stop")
        self.clock = clock
        self.longest_seconds = longest_seconds
        #: The one word at the start, and nothing at all when it is empty.
        self.cue = cue
        self.say = say
        #: Runs after that word and before the first hearing, so the microphone
        #: never opens while it is still being spoken.
        self.after_say = after_say

    def say_the_word(self) -> str:
        """Say the word once, then do whatever has to happen before hearing."""
        said = ""
        if self.cue and self.say is not None:
            self.say(self.cue)
            said = self.cue
        if self.after_say is not None:
            self.after_say()
        return said

    def run(self) -> str:
        """"acted" when there were words, "empty" when there were none."""
        self.say_the_word()
        started = self.clock()
        words = []
        while not self.stop():
            if self.clock() - started >= self.longest_seconds:
                break
            heard = LiveSession.words_of(self.hear())
            if not heard:
                # Nothing came through: not an end of the turn, just a quiet moment.
                continue
            if self.is_stop(heard):
                break
            words.append(heard)
        sentence = " ".join(words).strip()
        if not sentence:
            return "empty"
        self.act(sentence)
        return "acted"


class LiveListener:
    """The mode itself: off, waiting for its name, awake for one sentence, acting.

    The microphone is never listening for a command until the name has been
    said. In "waiting" the only thing that matters is the name; everything else
    is dropped without a sound. Saying the name moves to "awake", which is one
    sentence wide and closes by itself after `awake_seconds` of nothing.

    It owns no microphone and no speaker. `tick` is fed a level and answers
    whether a phrase has just finished, so the caller can go and recognise it;
    `handle_text` is fed what was recognised and answers what to do. Both are
    plain functions, so the whole thing runs in a test with nothing plugged in.
    """

    def __init__(self, gate: Gate = DEFAULT_GATE, name: str = "",
                 reads: Optional[Callable[[str], bool]] = None,
                 clock: Callable[[], float] = time.monotonic,
                 awake_seconds: float = 10.0) -> None:
        self.gate = gate
        self.name = name
        self.clock = clock
        self.awake_seconds = awake_seconds
        self.awake_since = 0.0
        self.levels = LevelGate(gate)
        self.phrase = EndOfPhrase(gate)
        self.reads = reads
        self.last_words = ""
        self._state = "off"
        self._acting = False

    @property
    def state(self) -> str:
        """off, waiting for its name, awake for one sentence, or acting."""
        return self._state

    def start(self) -> str:
        self._state = "waiting"
        self._acting = False
        self.awake_since = 0.0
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
        if self._state not in ("waiting", "awake"):
            return ""
        moment = self.clock() if now is None else now
        if self._state == "awake" and moment - self.awake_since >= self.awake_seconds:
            # He said the name and then said nothing: back to waiting, in silence.
            self._waiting()
        speaking = self.levels.feed(level)
        verdict = self.phrase.feed(speaking, moment)
        if verdict == "ended":
            self._state = "acting"
            return "listen"
        return ""

    def _waiting(self) -> None:
        self._state = "waiting"
        self.awake_since = 0.0
        self.levels = LevelGate(self.gate)
        self.phrase.reset()

    def finished_acting(self) -> None:
        """The work is done: close the door and wait for the name again."""
        if self._state in ("acting", "awake"):
            self._waiting()

    def handle_text(self, text: str) -> str:
        """What one sentence is: "wake", "act", "ask", or "ignore" for the room.

        "wake" means the name was said: it opens the next sentence and makes no
        sound of its own. "ignore" means the room, and it leaves no trace. "act"
        is a command, "ask" is anything else he said after the name, which the
        caller answers the way it answers a typed line.
        """
        said = " ".join((text or "").split())
        if self._state == "waiting":
            if is_wake(said, self.name):
                self._state = "awake"
                self.awake_since = self.clock()
                self.levels = LevelGate(self.gate)
                self.phrase.reset()
                self.last_words = ""
                return "wake"
            # Nothing is said, written or beeped about the room. This line is the
            # guarantee, and a test holds it.
            self.last_words = ""
            return "ignore"
        if self._state in ("awake", "acting"):
            # "awake" is a sentence he has started, "acting" is the sentence that
            # just finished. Either way the words are his, so they are read.
            if is_wake(said, self.name):
                # The name, heard as the sentence that just ended or again while
                # the window is open: it opens the window and keeps it open.
                self._state = "awake"
                self.awake_since = self.clock()
                self.levels = LevelGate(self.gate)
                self.phrase.reset()
                return "wake"
            verdict = classify(said, name=self.name, reads=self.reads)
            self.last_words = said
            return verdict
        # Off: nothing is taken from the room.
        self.last_words = ""
        return "ignore"
