"""Stopping the voice really stops it - which is what dictation depends on.

He reported the app talking over him while he dictated. Emptying the queue is
not stopping: the sentence already being spoken carries on to its end unless the
thing making the sound is stopped too. These tests hold both halves.
"""
import threading
import time
import unittest

from assistant import speech
from assistant.speech import Backend, CommandBackend, PowerShellBackend, Speaker, SpeechInterrupted
from tests.helpers import needs_posix


class SlowBackend(Backend):
    """A voice that takes half a second per sentence, and says what it was asked."""

    name = "slow"
    available = True

    def __init__(self, seconds=0.4):
        self.spoken = []
        self.stops = 0
        self.seconds = seconds

    def speak(self, text):
        self.spoken.append(text)
        time.sleep(self.seconds)

    def stop(self):
        self.stops += 1


class QueueTests(unittest.TestCase):
    def test_stopping_drops_what_was_waiting(self):
        backend = SlowBackend()
        speaker = Speaker(backend=backend)
        speaker.say("one")
        speaker.say("two")
        speaker.say("three")
        time.sleep(0.1)
        speaker.stop()
        speaker.wait(3.0)
        time.sleep(0.5)
        self.assertEqual(backend.spoken, ["one"])

    def test_stopping_reaches_the_backend_itself(self):
        backend = SlowBackend()
        speaker = Speaker(backend=backend)
        speaker.say("one")
        time.sleep(0.05)
        speaker.stop()
        self.assertGreaterEqual(backend.stops, 1)


class RealProcessTests(unittest.TestCase):
    """A voice made of a child process: stopping it has to end that process."""

    @needs_posix
    def test_a_voice_that_runs_a_program_stops_mid_sentence(self):
        backend = CommandBackend("sleep", "sleep", [])
        self.assertTrue(backend.available)
        finished = threading.Event()

        def speak():
            try:
                backend.speak("5")
            except SpeechInterrupted:
                pass
            finally:
                finished.set()

        threading.Thread(target=speak, daemon=True).start()
        time.sleep(0.25)
        began = time.monotonic()
        backend.stop()
        self.assertTrue(finished.wait(2.5),
                        "the sentence kept running after stop(): the child was never stopped")
        self.assertLess(time.monotonic() - began, 2.5)

    @needs_posix
    def test_a_stopped_sentence_is_not_counted_as_a_broken_voice(self):
        """Four stops in a row must not switch the voice off for good."""
        backend = CommandBackend("sleep", "sleep", [])
        speaker = Speaker(backend=backend)
        for _ in range(4):
            speaker.say("5")
            time.sleep(0.15)
            speaker.stop()
            speaker.wait(2.0)
        time.sleep(0.3)
        self.assertTrue(speaker.enabled, "stopping the voice switched it off: " + str(speaker.error))


class WindowsVoiceTests(unittest.TestCase):
    """The default Windows voice is a child process too, and is stopped the same way."""

    class FakeChild:
        def __init__(self):
            self.terminated = False
            self._done = False

        def poll(self):
            return 0 if self._done else None

        def terminate(self):
            self.terminated = True
            self._done = True

        def kill(self):
            self.terminated = True
            self._done = True

        def wait(self, timeout=None):
            return 0

    def test_stopping_terminates_the_sentence_being_spoken(self):
        backend = PowerShellBackend()
        child = self.FakeChild()
        backend._child = child
        backend.stop()
        self.assertTrue(child.terminated)
        self.assertIsNone(backend._child)

    def test_stopping_when_nothing_is_playing_is_harmless(self):
        backend = PowerShellBackend()
        backend.stop()
        self.assertIsNone(backend._child)


class SoundTests(unittest.TestCase):
    """A voice that plays a WAV file has no stop() of its own, so it registers one."""

    def tearDown(self):
        speech._clear_sound()

    def test_the_sound_being_played_can_be_stopped(self):
        called = []
        speech._register_sound(lambda: called.append(True))
        self.assertTrue(speech.stop_sound())
        self.assertEqual(called, [True])

    def test_nothing_playing_means_nothing_to_stop(self):
        self.assertFalse(speech.stop_sound())

    def test_the_speaker_stops_the_sound_as_well_as_the_backend(self):
        called = []
        speaker = Speaker(backend=SlowBackend())
        speech._register_sound(lambda: called.append(True))
        speaker.stop()
        self.assertEqual(called, [True])


if __name__ == "__main__":
    unittest.main()
