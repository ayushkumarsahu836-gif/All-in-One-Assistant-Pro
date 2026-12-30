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

First, the reading is the door, not the name. A sentence that reads as a
command is acted on, whether or not it starts with the assistant's name: he
asked for "explorer kholo" to work exactly as "Jarvis, explorer kholo" does,
and a name in front of every command is the thing he said not to do. What keeps
the room invisible is that the app only does what it can actually do: "the door
is open", a television, two people talking - none of that reads as a command,
so none of it leaves a trace.

Questions are the one exception, because a question in the room would be
answered out loud. A question needs the name first, or a door the name has
already opened; a command does not. The name still does what it always did: it
opens the door for a conversation, so a question after it is his, and the door
stays open for a while after an answer.

Second, the decision is in one place, `classify`, with one caller,
`LiveListener.handle_text`. Only a phrase that reads as a command, or that
comes through a door the name opened, reaches anything that speaks, writes or
beeps. A test feeds a corpus of room sentences through the listener and asserts
that the sink received nothing at all. There is no second path: the listener
does not say what it heard, does not say when it heard nothing, and does not
chime. The only sounds the mode makes are the ones he causes by turning it on
and off.

When speaker recognition arrives, the reading it adds is what can make the
command check stricter, and not before.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable, Optional

from . import dictation, listening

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

#: How long a reading of the sentence has to stay the same before it is acted on.
#: Short enough to feel like an answer and long enough that the middle of a
#: sentence is never mistaken for its end.
STABLE_SECONDS = 0.55

#: A reading that plainly reads as a command is acted on sooner than that. The
#: only thing this can cut short is a command that carries on after a word which
#: could equally end it, so a reading ending on one of these words waits for the
#: full time instead: "search for" is a command shape, but it is not what he said.
PLAIN_SECONDS = 0.35
TRAILING_WORDS = frozenset({
    "a", "about", "an", "and", "at", "by", "for", "from", "in", "into", "is",
    "my", "of", "on", "or", "the", "to", "with", "your",
})


class EarlyPhrase:
    """Acting on a reading that has stopped changing, instead of on silence.

    The recogniser hands back a reading of the sentence as it grows. While that
    reading keeps changing he is still talking; when it has not changed for
    `seconds`, he has stopped, and the reading is the sentence. Waiting for a
    fixed gap of quiet after that is the pause he hears as slowness, so the
    phrase ends here instead.

    It only fires on words the app can act on: a stable reading of something it
    cannot do is not a reason to stop listening, it is a reason to keep going.
    """

    def __init__(self, seconds: float = STABLE_SECONDS, minimum: int = 3,
                 reads: Optional[Callable[[str], bool]] = None,
                 clock: Callable[[], float] = time.monotonic,
                 plain_seconds: float = PLAIN_SECONDS) -> None:
        self.seconds = seconds
        self.plain_seconds = plain_seconds
        self.minimum = minimum
        self.reads = reads
        self.clock = clock
        self.text = ""
        self.fired = False
        self._last = ""
        self._since = 0.0

    def reset(self) -> None:
        self.text = ""
        self.fired = False
        self._last = ""
        self._since = 0.0

    def _acts(self, said: str) -> bool:
        if listening.is_sleep(said):
            # Going to sleep is a fixed, short phrase, and the reel he sent shows
            # it recognised the moment it is said. It needs no waiting.
            return True
        if not names_enough(said):
            # "open N": a word lost, not a command. Acting on it opens the wrong
            # program, so this reading is not allowed to end the phrase.
            return False
        if not self._named(said):
            # An opening command whose target is not a name the app knows waits
            # for the phrase engine. The reading being acted on here comes from
            # the Hindi ear, which writes the sound of an English name it has
            # never heard in Hindi letters: "open unigram" is not a name in that
            # reading, and acting on it opens nothing or the wrong thing. The
            # words are not lost - the phrase still ends on the quiet, and the
            # phrase engine's reading of the same sound is used instead.
            return False
        check = self.reads or dictation.reads_as_a_command
        try:
            return bool(check(said))
        except Exception:
            return False

    def feed(self, partial: str) -> bool:
        """One reading of the sentence so far: whether the phrase should end now."""
        said = " ".join((partial or "").split())
        moment = self.clock()
        if said != self._last:
            self._last = said
            self._since = moment
            # A sleep word is acted on as soon as it is heard, not after it has
            # been quiet for a moment: it is the one phrase that ends itself.
            if said and listening.is_sleep(said):
                self.text = said
                self.fired = True
            return self.fired
        if len(said) < self.minimum:
            return self.fired
        waited = moment - self._since
        if waited < self.seconds:
            # Not long enough yet, unless this plainly reads as a command and
            # does not trail off on a word that could still be growing.
            if waited < self.plain_seconds or not self._plain(said):
                return self.fired
        if not self._acts(said):
            return self.fired
        self.text = said
        self.fired = True
        return True

    def _named(self, said: str) -> bool:
        """Whether an opening command names something the app can act on."""
        words = said.split()
        if not words or words[0].strip(",.!?").lower() not in OPENING_WORDS:
            return True
        try:
            from . import vocabulary

            target = " ".join(word.strip(",.!?") for word in words[1:]).strip()
            return vocabulary.knows(target)
        except Exception:
            return True

    def _plain(self, said: str) -> bool:
        """Whether this reading is a whole command, and not one still growing."""
        words = said.split()
        if not words or words[-1].strip(",.!?").lower() in TRAILING_WORDS:
            return False
        return self._acts(said)

    def ready(self) -> bool:
        """Whether a stable reading worth acting on has been heard."""
        return self.fired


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


#: What brings it back from standby. The name does, and so do the plain words a
#: person says to a thing that has gone quiet.
WAKE_UP = ("wake up", "wake", "are you there", "hello", "utho", "jaago")


def is_wake_up(text: str) -> bool:
    """Whether a sentence in standby is the one that brings it back."""
    said = " ".join((text or "").split()).strip(" .,!?").lower()
    if said in WAKE_UP:
        return True
    from . import hinglish

    if hinglish.has_devanagari(said):
        latin = " ".join(hinglish.to_latin(said).lower().split()).strip(" .,!?")
        return latin in WAKE_UP
    return False


#: The words a sentence can start with to mean "open this for me". A phrase
#: whose target is one letter long is not a command yet, whatever shape it has.
OPENING_WORDS = ("open", "app", "openapp", "start", "kholo", "khol", "launch", "run")


def names_enough(text: str) -> bool:
    """Whether an opening command has a name long enough to be a name at all.

    A recogniser that loses the first half of a word leaves one letter behind:
    "open N" for "open Unigram". That reads as a command - open, then something
    - so the old rule acted on it and opened whatever the letter happened to
    find. One letter is never a program, so the phrase keeps going and waits for
    the word to arrive, or for him to say it again.
    """
    said = " ".join((text or "").split())
    if not said:
        return False
    words = said.split()
    opening = words[0].strip(",.!?").lower()
    if opening not in OPENING_WORDS:
        return True
    rest = [word.strip(",.!?") for word in words[1:]]
    target = "".join(rest)
    if not target:
        return False
    return len(target) >= 2


def reads_plainly(text: str) -> bool:
    """Whether the words name a command outright, with no guessing at all.

    This is the stricter reading, and it is the one a sentence has to pass when
    it has no name in front of it. A typed line may be guessed at - that is what
    the guess is for, and he can see the words he typed - but a sentence heard
    in a room must be plainly a command before anything happens: "open file
    explorer" is, and "the door is open" is not.
    """
    from . import hinglish, nlu
    from .registry import parse_line, registry

    line = " ".join((text or "").split())
    if not line:
        return False
    if hinglish.has_devanagari(line):
        line = hinglish.to_command_text(line, registry.names())
    try:
        name, _args, _raw = parse_line(line)
    except Exception:
        name = ""
    if name and registry.get(name) is not None:
        return True
    try:
        return nlu.interpret(line, registry) is not None
    except Exception:
        return False


def without_name(text: str, name: str = "") -> str:
    """The sentence with a name in front of it taken off.

    "Jarvis, open explorer" and "open explorer" are the same command, and the
    command table knows nothing about the name: it would read the first as a
    sentence about a program called Jarvis. So the name is taken off the front,
    and what is left is read exactly as if it had been typed.
    """
    said = " ".join((text or "").split())
    if not said:
        return ""
    words = said.split()
    for opening in sorted(wake_words(name), key=lambda w: len(w.split()), reverse=True):
        parts = opening.split()
        if [word.strip(",.!?").lower() for word in words[:len(parts)]] != parts:
            continue
        rest = " ".join(words[len(parts):])
        return rest.lstrip(" ,.!?-")
    return said


def classify(text: str, name: str = "",
             reads: Optional[Callable[[str], bool]] = None) -> str:
    """What one sentence is: "act" for a command, "ask" for anything else, "ignore" for the room.

    A sentence is read exactly as a typed line would be: a command is run, and
    anything else is answered by the model, which is what he said he wants ("the
    rest the assistant can just do"). What keeps the room invisible is that the
    room rarely reads as a command: chatter, a television and two people talking
    are not commands. A question still needs the door, because a question
    answered aloud is the one thing the room must not cause.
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
                 after_say: Optional[Callable[[], object]] = None,
                 cue: str = "",
                 is_stop: Optional[Callable[[str], bool]] = None,
                 answer: Optional[Callable[[str], object]] = None,
                 sleep: Optional[Callable[[], object]] = None,
                 woke: Optional[Callable[[], object]] = None) -> None:
        self.listener = listener
        self.hear = hear
        self.act = act
        #: What to do with the sleep phrase: put the window away first, and say
        #: it afterwards. The order is the point of the fast path.
        self.sleep = sleep
        #: What to do when the door opens again, which is how a collapsed window
        #: comes back. Nothing happens when the window was never collapsed.
        self.woke = woke
        #: What to do with a phrase that is not a command. Without it a question
        #: goes to `act` like everything else, which is what gave it silence.
        self.answer = answer
        self.stop = stop or (lambda: False)
        self.say = say
        #: The one word said as the microphone opens again, and nothing at all
        #: when there is nothing to say.
        self.cue = cue
        #: What ends the turn when he says it.
        self.is_stop = is_stop or (lambda text: " ".join(text.lower().split()) == "stop")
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
        if verdict == "sleep":
            # Away first, then the words: he hears the confirmation after it has
            # happened, which is what the reel he sent does.
            if self.sleep is not None:
                try:
                    self.sleep()
                except Exception:
                    pass
                if self.after_say:
                    # The line that says it has gone to standby is spoken before
                    # the microphone opens again, so it is never heard back.
                    self.after_say()
            self.listener.sleeping()
            return "slept"
        words = self.listener.last_words
        if self.is_stop(words):
            # "stop" ends the turn, not the mode: the door shuts and the mode
            # goes back to waiting for the name.
            self.listener.stop_turn()
            return "stopped_turn"
        if verdict == "wake":
            if self.woke is not None:
                try:
                    self.woke()
                except Exception:
                    pass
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
            if self.is_stop(words):
                self.listener.stop_turn()
                return "stopped_turn"
        try:
            if verdict == "ask" and self.answer is not None:
                # A question, not a command: it is answered, aloud, instead of
                # being handed to the command table, which has nothing to say
                # about it. That silence is what he heard as not working.
                self.answer(words)
            else:
                self.act(words)
        finally:
            # Whatever happened, the door shuts: the next thing he says has to
            # start with the name again.
            self.listener.finished_acting()
        return "acted"

    def reopen(self) -> None:
        """The answer has been given: say the word and open the microphone again.

        Only when the door stayed open. If it shut, the next thing he says has to
        start with the name, and there is nothing to announce.
        """
        if self.listener.state != "awake" or self.stop():
            return
        if self.cue and self.say is not None:
            self.say(self.cue)
            if self.after_say:
                self.after_say()

    def run(self) -> None:
        """Keep taking turns until the mode is stopped."""
        while not self.stop() and self.listener.state != "off":
            result = self.step()
            if result == "stopped":
                return
            if result == "acted":
                self.reopen()


#: The one word said when the microphone opens again after an answer. It is not
#: commentary between commands: it is the only way a person who cannot see the
#: window can tell that it is still there and still listening.
LISTENING_CUE = "Listening."


def listening_cue(config) -> str:
    """The word said as the microphone opens again, or nothing when it is off."""
    return LISTENING_CUE if bool(config.get("live_listening", True)) else ""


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
                 awake_seconds: float = 25.0,
                 keep_listening: bool = True,
                 commands_need_no_name: bool = True,
                 plain_reads: Optional[Callable[[str], bool]] = None) -> None:
        #: Whether a sentence that reads as a command is acted on without the
        #: name in front of it. He asked for exactly that: "explorer kholo" and
        #: "Jarvis, explorer kholo" both have to open it.
        self.commands_need_no_name = commands_need_no_name
        #: How a sentence with no name in front of it is read: strictly, by the
        #: command it plainly names, and never by a guess.
        self.plain_reads = plain_reads or (reads if reads is not None else reads_plainly)
        #: Whether the door was opened by the name, and so stays open for a
        #: conversation. A command on its own acts and the door shuts again, so
        #: the room does not become a conversation.
        self.by_name = False
        self.gate = gate
        self.name = name
        self.clock = clock
        self.awake_seconds = awake_seconds
        #: After an answer the door stays open, so he can go on talking without
        #: saying the name again. It closes by itself after `awake_seconds` of
        #: quiet, so a room talking to itself does not become commands.
        self.keep_listening = keep_listening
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
        self.by_name = False
        self.awake_since = 0.0
        self.levels = LevelGate(self.gate)
        self.phrase.reset()
        return self._state

    def stop(self) -> str:
        self._state = "off"
        self._acting = False
        self.by_name = False
        self.phrase.reset()
        return self._state

    def sleeping(self) -> None:
        """He told it to go to sleep: nothing is acted on until the name again."""
        self._state = "standby"
        self._acting = False
        self.by_name = False
        self.awake_since = 0.0
        self.levels = LevelGate(self.gate)
        self.phrase.reset()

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
        """The work is done: stay listening, or close the door when it is one turn."""
        if self._state not in ("acting", "awake"):
            return
        if self.keep_listening and self.by_name:
            # The door stays open for the next thing he says, and the quiet
            # count starts again from now.
            self._state = "awake"
            self.awake_since = self.clock()
            self.levels = LevelGate(self.gate)
            self.phrase.reset()
        else:
            self._waiting()

    def stop_turn(self) -> None:
        """He said stop: the door shuts and the mode keeps waiting for the name."""
        self._waiting()

    def _open(self) -> None:
        """The door is open: the next sentence is his."""
        self._state = "awake"
        self.awake_since = self.clock()
        self.levels = LevelGate(self.gate)
        self.phrase.reset()

    def handle_text(self, text: str) -> str:
        """What one sentence is: "wake", "act", "ask", "sleep", or "ignore".

        "wake" means the name was said: it opens the next sentence and makes no
        sound of its own. "ignore" means the room, and it leaves no trace. "act"
        is a command, name or no name; "ask" is anything else he said after the
        name, which the caller answers the way it answers a typed line. "sleep"
        is the phrase that puts it away.
        """
        said = " ".join((text or "").split())
        if self._state == "standby":
            if is_wake(said, self.name) or is_wake_up(said):
                self.by_name = True
                self._open()
                return "wake"
            # Asleep: the room is the room, and only the name brings it back.
            self.last_words = ""
            return "ignore"
        if not said:
            # Nothing came through: not the room, not a command, not a name.
            self.last_words = ""
            return "ignore"
        # "Jarvis, explorer kholo" and "explorer kholo" are the same sentence to
        # the command table, so a name in front is taken off before anything is
        # read. The name still opens the door for whatever follows it.
        body = without_name(said, self.name)
        named = body != said
        if self._state == "waiting":
            if not body:
                # The name on its own: the door opens and nothing is said.
                self.by_name = True
                self._open()
                self.last_words = ""
                return "wake"
            if named:
                # The name, and then his sentence in the same breath.
                self.by_name = True
                self._open()
                if listening.is_sleep(body):
                    self.last_words = body
                    return "sleep"
                verdict = classify(body, name=self.name,
                                   reads=self.reads or dictation.reads_as_a_command)
                self.last_words = body
                return verdict
            if listening.is_sleep(body):
                self.last_words = body
                return "sleep"
            if self.commands_need_no_name and classify(
                    body, name=self.name, reads=self.plain_reads) == "act":
                # A command is its own door. The door does not stay open behind
                # it, so the room does not become a conversation.
                self.by_name = False
                self._state = "awake"
                self.awake_since = self.clock()
                self.levels = LevelGate(self.gate)
                self.phrase.reset()
                self.last_words = body
                return "act"
            # Nothing is said, written or beeped about the room. This line is the
            # guarantee, and a test holds it.
            self.last_words = ""
            return "ignore"
        if self._state in ("awake", "acting"):
            # "awake" is a sentence he has started, "acting" is the sentence that
            # just finished. Either way the words are his, so they are read.
            if not body:
                # The name again, heard while the window is open: it keeps it open.
                self.by_name = True
                self._open()
                self.last_words = ""
                return "wake"
            if listening.is_sleep(body):
                self.last_words = body
                return "sleep"
            verdict = classify(body, name=self.name,
                               reads=self.reads or dictation.reads_as_a_command)
            self.last_words = body
            return verdict
        # Off: nothing is taken from the room.
        self.last_words = ""
        return "ignore"
