"""Tests for telling the machine's voice apart from his.

No audio hardware is needed: the output is a scripted level and scripted
samples, and the correlation is done on signals built here. The one thing these
tests cannot do is prove the acoustic path in his room; that is what the Windows
run with a virtual cable is for.
"""
from __future__ import annotations

import math
import unittest

from assistant import hearing, machinevoice

try:  # numpy arrives with the hearing engine, after the tests in a build
    import numpy  # noqa: F401

    HAVE_NUMPY = True
except Exception:
    HAVE_NUMPY = False


class FakeWatcher:
    """A watcher that answers from a script instead of from a sound card."""

    def __init__(self, level=0, reference=None, failure=""):
        self._level = level
        self._reference = reference
        self.failure = failure
        self.waited = 0
        self._started = True

    def level(self):
        return self._level

    def machine_talking(self):
        return self._level > machinevoice.TALKING_LEVEL

    def reference(self, seconds=0.0):
        return self._reference

    def wait_until_quiet(self, limit=2.0):
        self.waited += 1
        return not self.machine_talking()


class CorrelationTests(unittest.TestCase):
    def setUp(self):
        try:
            import numpy  # noqa: F401
        except Exception:
            self.skipTest("numpy is not here")

    def tone(self, seconds=0.1, rate=16000, frequency=220.0, loudness=0.2):
        import numpy

        moments = numpy.arange(int(rate * seconds)) / float(rate)
        return (numpy.sin(2 * numpy.pi * frequency * moments) * loudness).astype("float32")

    def test_a_copy_of_the_output_is_the_machine(self):
        played = self.tone()
        quieter = played * 0.3
        self.assertGreater(machinevoice.correlation(played, quieter), 0.99)
        self.assertTrue(machinevoice.looks_like_the_machine(quieter, played))

    def test_his_voice_over_an_announcement_is_not_the_machine(self):
        import numpy

        played = self.tone(frequency=220.0)
        his = self.tone(frequency=900.0, loudness=0.25)
        mixed = played * 0.2 + his
        self.assertLess(machinevoice.correlation(mixed, played), 0.55)
        self.assertFalse(machinevoice.looks_like_the_machine(mixed, played))

    def test_a_late_copy_is_still_recognised(self):
        import numpy

        played = self.tone(seconds=0.4)
        delayed = played[int(0.12 * 16000):]
        window = numpy.concatenate([played, numpy.zeros(1600, dtype="float32")])
        self.assertTrue(machinevoice.looks_like_the_machine(delayed * 0.4, window))

    def test_silence_is_never_the_machine(self):
        import numpy

        quiet = numpy.zeros(1600, dtype="float32")
        self.assertFalse(machinevoice.looks_like_the_machine(quiet, quiet))


class Clock:
    """A clock the test moves itself, so a slow machine cannot change the answer.

    The wait is measured in real seconds on a real machine, and a runner that is
    busy with 1500 other tests can overshoot a tenth of a second by half a
    second - which once failed this test on macOS while nothing was wrong with
    the code. The wait already takes its clock and its sleep as arguments, so
    the test hands it a clock it controls.
    """

    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += max(0.0, seconds)


class GateTests(unittest.TestCase):
    def test_the_microphone_waits_while_the_machine_talks(self):
        gate = machinevoice.OutputWatcher(opener=lambda rate, block: None)
        gate._started = True
        gate._failure = ""
        gate._level = 40
        clock = Clock()
        # The watcher measures its own quiet on the real clock, so the moment it
        # went quiet is a real moment; only the wait's deadline is faked.
        gate._quiet_since = machinevoice.time.monotonic()
        started = clock()
        self.assertFalse(gate.wait_until_quiet(0.15, clock=clock, sleep=clock.sleep))
        self.assertGreaterEqual(clock() - started, 0.1)

    def test_the_wait_always_ends_so_the_app_can_never_go_deaf(self):
        gate = machinevoice.OutputWatcher(opener=lambda rate, block: None)
        gate._started = True
        gate._level = 90
        clock = Clock()
        gate._quiet_since = machinevoice.time.monotonic()
        started = clock()
        gate.wait_until_quiet(0.2, clock=clock, sleep=clock.sleep)
        self.assertLess(clock() - started, 1.0)

    def test_a_quiet_machine_is_not_waited_for(self):
        gate = machinevoice.OutputWatcher(opener=lambda rate, block: None)
        gate._started = True
        gate._level = 0
        clock = Clock()
        # quiet_for is measured on the real clock inside the watcher, so the
        # moment the machine went quiet is set back on that clock, not the fake one.
        gate._quiet_since = machinevoice.time.monotonic() - 5.0
        started = clock()
        self.assertTrue(gate.wait_until_quiet(2.0, clock=clock, sleep=clock.sleep))
        self.assertEqual(clock() - started, 0.0)

    def test_a_machine_that_cannot_measure_the_output_never_blocks(self):
        watcher = machinevoice.OutputWatcher(opener=lambda rate, block: None)
        watcher._failure = "no output device"
        started = machinevoice.time.monotonic()
        self.assertTrue(watcher.wait_until_quiet(5.0))
        self.assertLess(machinevoice.time.monotonic() - started, 0.2)
        self.assertFalse(watcher.machine_talking())


class PhraseTests(unittest.TestCase):
    """What record_phrase does with sound while the speakers are playing."""

    def setUp(self):
        try:
            import numpy  # noqa: F401
        except Exception:
            self.skipTest("numpy is not here")

    def blocks(self, count, value=1200):
        import numpy

        for _ in range(count):
            yield (numpy.ones(1600, dtype="int16") * value)

    def room_then_speech(self, quiet=200, loud=12000, quiet_blocks=3, loud_blocks=6):
        """The room first, then his voice: what a phrase looks like in the levels."""
        import numpy

        for _ in range(quiet_blocks):
            yield (numpy.ones(1600, dtype="int16") * quiet)
        for _ in range(loud_blocks):
            yield (numpy.ones(1600, dtype="int16") * loud)

    def test_the_machines_own_sound_is_not_his_phrase(self):
        import numpy

        played = (numpy.sin(numpy.arange(3200) / 7.0) * 8000).astype("float32")
        watcher = FakeWatcher(level=50, reference=played)
        pcm, level, error = hearing.record_phrase(blocks=self.blocks(4, 0), output=watcher)
        self.assertEqual(pcm, b"")
        self.assertEqual(error, "")

    def test_a_silent_room_still_comes_back_empty_and_quiet(self):
        watcher = FakeWatcher(level=0)
        pcm, level, error = hearing.record_phrase(blocks=self.blocks(4, 0), output=watcher)
        self.assertEqual(pcm, b"")
        self.assertEqual(level, 0)
        self.assertEqual(error, "")

    def test_his_words_are_still_recorded_when_nothing_is_playing(self):
        watcher = FakeWatcher(level=0)
        pcm, level, error = hearing.record_phrase(blocks=self.room_then_speech(), output=watcher)
        self.assertTrue(pcm, "his phrase has to survive the new gate")
        self.assertGreater(level, 0)
        self.assertEqual(error, "")

    def test_his_words_are_kept_when_they_do_not_match_what_is_playing(self):
        import numpy

        played = (numpy.sin(numpy.arange(1600) / 3.0) * 6000).astype("float32")
        his = (numpy.sin(numpy.arange(1600) / 1.1) * 9000).astype("float32")
        watcher = FakeWatcher(level=50, reference=played)
        room = (numpy.ones(1600, dtype="int16") * 200 for _ in range(3))
        speaking = (his.astype("int16") for _ in range(6))
        blocks = list(room) + list(speaking)
        pcm, level, error = hearing.record_phrase(blocks=iter(blocks), output=watcher)
        self.assertTrue(pcm, "his voice over an announcement must not be dropped")
        self.assertEqual(error, "")


@unittest.skipUnless(HAVE_NUMPY, "numpy comes with the hearing engine")
class TheMachineTakenOutTests(unittest.TestCase):
    """Echo cancellation, gated so that it can only help.

    The rig here is synthetic and it is named as such: a known signal stands in
    for what the speakers play (a speech-like pair of tones), and a different
    known signal stands in for him. The microphone gets the machine's copy at a
    room's delay and level, plus his voice, and the question is what the
    recogniser would have been given.
    """

    RATE = 16000
    BLOCK = 1600   # a tenth of a second, as the microphone delivers it

    def machine(self, seconds=2.0, seed=7):
        import numpy

        moments = numpy.arange(int(self.RATE * seconds)) / float(self.RATE)
        # A voice is not one tone: two of them, with a wobble, is close enough to
        # something the recogniser would be given.
        signal = (0.30 * numpy.sin(2 * math.pi * 210 * moments)
                  + 0.18 * numpy.sin(2 * math.pi * 430 * moments))
        return signal.astype("float32")

    def his(self, seconds=2.0, seed=11):
        import numpy

        moments = numpy.arange(int(self.RATE * seconds)) / float(self.RATE)
        return (0.14 * numpy.sin(2 * math.pi * 780 * moments)).astype("float32")

    def mixed(self, machine, his, delay=800, gain=0.55):
        """What the microphone hears: the machine, late and quiet, plus him."""
        import numpy

        block = his.copy()
        block[delay:] += gain * machine[:machine.size - delay]
        return numpy.clip(block * 32768.0, -32768, 32767).astype("int16")

    def test_a_strong_fit_takes_the_machine_out_and_leaves_him(self):
        import numpy

        machine, his = self.machine(), self.his()
        heard = self.mixed(machine, his)[self.BLOCK:self.BLOCK * 2]
        reference = numpy.concatenate([machine, machine]) * 32768.0
        reference = reference.astype("int16")
        cleaned = machinevoice.subtract_the_machine(heard, reference)
        self.assertIsNotNone(cleaned, "the fit here is strong, so it must be used")
        before = machinevoice.correlation(heard.astype("float32") / 32768.0, machine[:self.BLOCK])
        after = machinevoice.correlation(cleaned.astype("float32") / 32768.0, machine[:self.BLOCK])
        him = machinevoice.correlation(cleaned.astype("float32") / 32768.0,
                                       his[self.BLOCK:self.BLOCK * 2])
        self.assertLess(abs(after), 0.2, "the machine's copy is gone")
        self.assertGreater(abs(him), 0.85, "and his voice is still there")
        self.assertLess(abs(after), abs(before), "which is the whole point")

    def test_a_block_that_is_only_the_machine_becomes_silence(self):
        import numpy

        machine = self.machine()
        heard = (machine[:self.BLOCK] * 0.55 * 32768.0).astype("int16")
        reference = numpy.concatenate([machine, machine]) * 32768.0
        cleaned = machinevoice.subtract_the_machine(heard, reference.astype("int16"))
        self.assertIsNotNone(cleaned)
        self.assertLess(machinevoice.level_of(cleaned), machinevoice.AUDIBLE_LEVEL,
                        "nothing of his was in it, so nothing is left")

    def test_a_weak_fit_subtracts_nothing_at_all(self):
        import numpy

        # He is talking and the machine is quiet: there is no copy to take out,
        # so the block must come back untouched - as None, meaning "use the old
        # rule", which for a block like this is to keep it.
        his = (self.his()[:self.BLOCK] * 32768.0).astype("int16")
        reference = (self.machine() * 32768.0).astype("int16")
        self.assertIsNone(machinevoice.subtract_the_machine(his, reference))

    def test_a_fit_that_removes_too_little_is_not_used(self):
        import random

        import numpy

        # The reference lines up a little, but most of the block is something
        # else: subtracting would leave a smear of both, so it is refused and the
        # old rule stands.
        rng = random.Random(3)
        noise = numpy.array([rng.uniform(-0.5, 0.5) for _ in range(self.BLOCK)], dtype="float32")
        heard = numpy.clip((0.05 * self.machine()[:self.BLOCK] + noise) * 32768.0,
                           -32768, 32767).astype("int16")
        reference = (self.machine() * 32768.0).astype("int16")
        self.assertIsNone(machinevoice.subtract_the_machine(heard, reference))


if __name__ == "__main__":
    unittest.main()
