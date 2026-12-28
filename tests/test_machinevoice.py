"""Tests for telling the machine's voice apart from his.

No audio hardware is needed: the output is a scripted level and scripted
samples, and the correlation is done on signals built here. The one thing these
tests cannot do is prove the acoustic path in his room; that is what the Windows
run with a virtual cable is for.
"""
from __future__ import annotations

import unittest

from assistant import hearing, machinevoice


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


class GateTests(unittest.TestCase):
    def test_the_microphone_waits_while_the_machine_talks(self):
        watcher = FakeWatcher(level=40)
        gate = machinevoice.OutputWatcher(opener=lambda rate, block: None)
        gate._started = True
        gate._failure = ""
        gate._level = 40
        gate._quiet_since = machinevoice.time.monotonic()
        started = machinevoice.time.monotonic()
        self.assertFalse(gate.wait_until_quiet(0.15))
        self.assertGreaterEqual(machinevoice.time.monotonic() - started, 0.1)

    def test_the_wait_always_ends_so_the_app_can_never_go_deaf(self):
        gate = machinevoice.OutputWatcher(opener=lambda rate, block: None)
        gate._started = True
        gate._level = 90
        gate._quiet_since = machinevoice.time.monotonic()
        started = machinevoice.time.monotonic()
        gate.wait_until_quiet(0.2)
        self.assertLess(machinevoice.time.monotonic() - started, 1.0)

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


if __name__ == "__main__":
    unittest.main()
