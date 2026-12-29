"""Telling the machine's voice apart from his.

He works by ear: NVDA reads the screen out loud, and the microphone is open at
the same time. Anything the speakers play lands in the microphone and, until
now, was transcribed together with his own words: "open word" said while NVDA
was reading a control came back as a mixture, and the app answered that it was
not sure about it.

Two facts separate the two voices, and neither of them looks at the words.

1. **The output is measurable.** Windows lets a program read what the default
   output device is playing (a loopback capture of the speakers). NVDA speaks
   through that device, and so does everything else, so "is the machine talking
   right now" has a direct answer that does not involve the microphone at all.
   While the machine is talking the microphone is not opened; it opens once the
   output has been quiet for a moment.

2. **Echo is a copy.** What the microphone hears of the speakers is the output
   signal, delayed and quieter. So a block of microphone sound that matches the
   output block at some small delay is the machine, and a block that does not
   match it is him - including when he talks over an announcement, which is why
   the app does not simply go deaf whenever anything plays.

   And because it is a copy, it can be taken out rather than only recognised:
   the aligned copy is subtracted from the block, and what is left is him. That
   is what keeps the screen reader's words out of his command when the two talk
   at once. It is done only when the fit is strong enough to be sure of what is
   being removed - a poor fit subtracts nothing and leaves the older rule to
   decide - so the worst case is the behaviour from before it existed.

Nothing here reads or filters recognised text: the words are never second
guessed. This module only decides which sound is worth transcribing.

Everything fails open. If the output cannot be measured on this machine (no
soundcard package, no output device, a headless build), the gate says "quiet"
and the microphone behaves exactly as it did before, because going deaf is a
worse fault than hearing the machine.
"""
from __future__ import annotations

import math
import threading
import time
from typing import Callable, Optional

#: A peak level, nought to a hundred, above which the output counts as talking.
#: Low on purpose: NVDA at a comfortable volume is nowhere near full scale, and
#: a quiet announcement still has to hold the microphone shut.
TALKING_LEVEL = 2

#: How long the output has to be quiet before the microphone opens. Long enough
#: to cover the tail of a word, short enough that he does not notice a wait.
QUIET_SECONDS = 0.2

#: How far back the reference is kept, in seconds. A block of microphone sound
#: is compared with the output around the same moment, plus the room's delay.
HISTORY_SECONDS = 3.0

#: The delays searched between the speakers and the microphone, in seconds. The
#: sound leaves the speakers, crosses the room, and arrives late by anything
#: from nothing to a fifth of a second on a desk.
LAG_SECONDS = 0.25

#: How alike a microphone block and an output block have to be, from -1 to 1,
#: before the microphone block is called a copy of the output.
ECHO_CORRELATION = 0.55

#: The microphone block has to be at least this loud (peak, nought to a hundred)
#: before it is worth comparing with anything.
AUDIBLE_LEVEL = 3


def _peak(samples) -> int:
    """The loudest sample of a block, as a level from nought to a hundred."""
    try:
        loudest = float(abs(samples).max())
    except Exception:
        return 0
    if not math.isfinite(loudest):
        return 0
    return int(round(min(100.0, loudest * 100.0)))


def _as_float(samples):
    """One block as float samples between -1 and 1, whatever it arrived as."""
    try:
        import numpy
    except Exception:
        return None
    array = numpy.asarray(samples, dtype="float32").reshape(-1)
    if array.size and float(numpy.abs(array).max()) > 1.5:
        array = array / 32768.0
    return array


def correlation(first, second) -> float:
    """How alike two blocks are, from -1 to 1, ignoring their loudness.

    This is the whole of the echo test: a microphone block that is the output
    block, only quieter, correlates at about 1, and his voice over the top of an
    announcement drags it down towards nought.
    """
    try:
        import numpy
    except Exception:
        return 0.0
    one = _as_float(first)
    two = _as_float(second)
    if one is None or two is None:
        return 0.0
    length = min(one.size, two.size)
    if length < 32:
        return 0.0
    one = one[:length]
    two = two[:length]
    one = one - float(one.mean())
    two = two - float(two.mean())
    bottom = float(numpy.sqrt((one * one).sum() * (two * two).sum()))
    if bottom <= 0.0:
        return 0.0
    return float((one * two).sum() / bottom)


#: How alike the aligned output and the microphone block have to be before the
#: output is subtracted at all. Higher than the correlation that decides a block
#: is the machine, because subtracting on a poor fit leaves a smear of both
#: voices instead of one clean one.
STRONG_FIT = 0.75

#: How much of the block may still be there after the subtraction, as a share of
#: what was there before. A fit that removes less than half of the sound has not
#: removed the machine, and then the old rule is used instead of the residual.
RESIDUAL_SHARE = 0.5

#: A gain outside this range is not a room's echo of the output: it is something
#: else that happens to line up, and nothing is subtracted.
GAIN_RANGE = (0.02, 2.0)

#: How far apart the output and the microphone are searched for a match, in
#: steps of the block. The room's delay is somewhere inside the reference window.
LAG_STEPS = 16


def level_of(samples) -> int:
    """The loudness of a block, nought to a hundred, as the gate measures it."""
    array = _as_float(samples)
    if array is None:
        return 0
    return _peak(array)


def subtract_the_machine(heard, reference):
    """The microphone block with the output's copy taken out of it, or None.

    This is echo cancellation, kept deliberately small and deliberately timid.
    The output is a copy of what the speakers played; what the microphone hears
    of it is that copy, quieter and a little late. So the copy is lined up with
    the block at the delay that fits best, scaled to the level it came back at,
    and subtracted. What is left is him - including when he talks over the
    machine, which is the case that matters.

    It answers None unless the fit is strong: the aligned copy has to match the
    block closely, the level it comes back at has to be a room's and not a
    coincidence, and the subtraction has to actually remove most of the block.
    On a weak fit nothing is subtracted and the caller keeps the rule it had, so
    the worst case here is the behaviour before this existed.
    """
    try:
        import numpy
    except Exception:
        return None
    block = _as_float(heard)
    window = _as_float(reference)
    if block is None or window is None:
        return None
    if block.size < 32 or window.size < block.size:
        return None
    if _peak(block) < AUDIBLE_LEVEL:
        return None
    loudest = float(abs(block).max())
    if loudest <= 0.0:
        return None
    best = None
    step = max(1, block.size // LAG_STEPS)
    for start in range(0, window.size - block.size + 1, step):
        piece = window[start:start + block.size]
        energy = float((piece * piece).sum())
        if energy <= 0.0:
            continue
        score = correlation(block, piece)
        if best is None or score > best[0]:
            best = (score, start, piece, energy)
    if best is None:
        return None
    score, _start, piece, energy = best
    if score < STRONG_FIT:
        return None
    gain = float((block * piece).sum() / energy)
    if not (GAIN_RANGE[0] <= gain <= GAIN_RANGE[1]):
        return None
    residual = block - gain * piece
    if float(abs(residual).max()) > RESIDUAL_SHARE * loudest:
        # The subtraction did not take the machine out, so it is not used: the
        # caller falls back to dropping the block, which is what it did before.
        return None
    try:
        return numpy.clip(residual * 32768.0, -32768.0, 32767.0).astype("int16")
    except Exception:
        return None


def looks_like_the_machine(heard, reference, threshold: float = ECHO_CORRELATION) -> bool:
    """Whether a block of microphone sound is really the output, played back.

    ``reference`` is the output over the window the block could have come from,
    which is a little longer than the block because the room delays it. The
    block is compared at every offset inside that window and the best match
    wins, so the delay of the room does not have to be known in advance.
    """
    block = _as_float(heard)
    window = _as_float(reference)
    if block is None or window is None:
        return False
    if block.size < 32 or window.size < block.size:
        return False
    if _peak(block) < AUDIBLE_LEVEL:
        return False
    best = correlation(block, window[:block.size])
    if best >= threshold:
        return True
    step = max(1, block.size // 8)
    for start in range(step, window.size - block.size + 1, step):
        score = correlation(block, window[start:start + block.size])
        if score > best:
            best = score
            if best >= threshold:
                return True
    return best >= threshold


class OutputWatcher:
    """What the default output is playing, kept for the last few seconds.

    One loopback recorder runs on its own thread and keeps a short history, so
    the question "is the machine talking" and the question "what was it playing
    just now" are both answered from the same recording. Nothing is kept beyond
    the history: this is a comparison window, not a recording of his screen
    reader.

    Every method is safe when the output cannot be read at all: the level is
    nought and there is no history, so the microphone behaves as it always did.
    """

    def __init__(self, rate: int = 16000, block_seconds: float = 0.1,
                 history_seconds: float = HISTORY_SECONDS,
                 opener: Optional[Callable[[int, int], object]] = None) -> None:
        self.rate = rate
        self.block = max(1, int(rate * block_seconds))
        self.history_blocks = max(4, int(history_seconds / block_seconds))
        self._opener = opener
        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._blocks = []          # the newest blocks of output, oldest first
        self._level = 0
        self._quiet_since = time.monotonic()
        self._failure = ""
        self._started = False

    # ------------------------------------------------------------- opening

    def _open(self):
        """A loopback recorder for the default speaker, or None."""
        if self._opener is not None:
            return self._opener(self.rate, self.block)
        try:
            import soundcard
        except Exception as exc:  # no package: the gate stays open
            self._failure = "the soundcard package is not here: " + str(exc)
            return None
        try:
            speaker = soundcard.default_speaker()
            if speaker is None:
                self._failure = "there is no output device to listen to"
                return None
            loopback = soundcard.get_microphone(id=str(speaker.name), include_loopback=True)
            if loopback is None:
                self._failure = "this output device cannot be read back"
                return None
            return loopback
        except Exception as exc:
            self._failure = "the output could not be opened: " + str(exc)
            return None

    def start(self) -> "OutputWatcher":
        if self._started:
            return self
        device = self._open()
        if device is None:
            return self
        self._started = True
        self._thread = threading.Thread(target=self._run, args=(device,),
                                        name="AIO output watcher", daemon=True)
        self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(1.0)
        self._thread = None
        self._started = False

    def _run(self, device) -> None:
        try:
            with device.recorder(samplerate=self.rate, channels=1,
                                 blocksize=self.block) as recorder:
                while not self._stop.is_set():
                    try:
                        data = recorder.record(numframes=self.block)
                    except Exception as exc:
                        self._failure = "the output stopped being readable: " + str(exc)
                        return
                    array = _as_float(data)
                    if array is None:
                        return
                    level = _peak(array)
                    now = time.monotonic()
                    with self._lock:
                        self._blocks.append(array)
                        if len(self._blocks) > self.history_blocks:
                            self._blocks.pop(0)
                        self._level = level
                        if level > TALKING_LEVEL:
                            self._quiet_since = now
        except Exception as exc:
            self._failure = "the output could not be listened to: " + str(exc)

    # ------------------------------------------------------------ answers

    @property
    def failure(self) -> str:
        """Why the output cannot be measured here, or nothing when it can."""
        return self._failure

    def level(self) -> int:
        with self._lock:
            return self._level

    def machine_talking(self) -> bool:
        return self.level() > TALKING_LEVEL

    def quiet_for(self) -> float:
        """How long the output has been quiet, in seconds."""
        with self._lock:
            return max(0.0, time.monotonic() - self._quiet_since)

    def quiet_enough(self, seconds: float = QUIET_SECONDS) -> bool:
        return self.quiet_for() >= seconds

    def wait_until_quiet(self, limit: float = 2.0,
                         clock: Callable[[], float] = time.monotonic,
                         sleep: Callable[[float], None] = time.sleep) -> bool:
        """Wait, but never longer than ``limit``, for the machine to stop talking.

        The limit is what keeps the app out of a trap: if the output meter is
        wrong, or the app's own voice is being read back, the wait ends and the
        microphone opens anyway rather than the app sitting silent for ever.
        """
        if self._failure or not self._started:
            # Nothing can be measured here, so there is nothing to wait for: the
            # microphone must behave exactly as it did before this existed.
            return True
        deadline = clock() + max(0.0, limit)
        while clock() < deadline:
            if self.quiet_enough():
                return True
            sleep(0.02)
        return self.quiet_enough()

    def reference(self, seconds: float = LAG_SECONDS + 0.2):
        """The output of the last few moments, oldest first, for comparison."""
        with self._lock:
            blocks = list(self._blocks)
        if not blocks:
            return None
        wanted = max(1, int(seconds * self.rate / float(self.block)))
        chosen = blocks[-wanted:]
        try:
            import numpy
        except Exception:
            return None
        return numpy.concatenate(chosen) if chosen else None


#: One watcher for the whole program: the loopback device can only be opened
#: once, and every part of the app asks the same question of the same answer.
_WATCHER: Optional[OutputWatcher] = None
_WATCHER_LOCK = threading.Lock()


def watcher() -> OutputWatcher:
    """The program's one output watcher, started the first time it is asked for."""
    global _WATCHER
    with _WATCHER_LOCK:
        if _WATCHER is None:
            _WATCHER = OutputWatcher().start()
        return _WATCHER


def reset_for_tests() -> None:
    """Throw the shared watcher away, so a test can put its own in place."""
    global _WATCHER
    with _WATCHER_LOCK:
        if _WATCHER is not None:
            _WATCHER.stop()
        _WATCHER = None


def describe() -> str:
    """One line about whether the machine's own voice can be told apart here."""
    one = watcher()
    if one.failure:
        return ("The machine's own sound cannot be measured on this computer, so the "
                "microphone listens as it always did: " + one.failure)
    return ("The machine's own sound is measured: while anything plays through the "
            "speakers the microphone waits, and what the speakers play is not taken "
            "for his words.")
