"""Tests for spoken output and the speech queue."""
import time
import unittest

from assistant.speech import Backend, NullBackend, Speaker, clean
from tests.helpers import RecordingBackend


class FailingBackend(Backend):
    name = "failing"
    available = True

    def __init__(self):
        self.calls = 0

    def speak(self, text):
        self.calls += 1
        raise RuntimeError("the voice broke")


class CleanTests(unittest.TestCase):
    def test_whitespace_is_collapsed(self):
        self.assertEqual(clean("  one\n\n two   three "), "one two three")

    def test_empty_stays_empty(self):
        self.assertEqual(clean(""), "")
        self.assertEqual(clean(None), "")


class SpeakerTests(unittest.TestCase):
    def test_says_what_it_is_given(self):
        backend = RecordingBackend()
        speaker = Speaker(backend=backend)
        speaker.say("hello")
        speaker.say("  second   line ")
        speaker.wait(2.0)
        speaker.close()
        self.assertEqual(backend.spoken, ["hello", "second line"])

    def test_wait_does_not_hang_when_idle(self):
        speaker = Speaker(backend=RecordingBackend())
        started = time.monotonic()
        speaker.wait(5.0)
        self.assertLess(time.monotonic() - started, 1.0)

    def test_disabled_speaker_stays_quiet(self):
        backend = RecordingBackend()
        speaker = Speaker(backend=backend, enabled=False)
        speaker.say("nothing should happen")
        speaker.wait(1.0)
        self.assertFalse(speaker.enabled)
        self.assertEqual(backend.spoken, [])

    def test_no_backend_means_text_only(self):
        speaker = Speaker(backend=NullBackend(), enabled=True)
        self.assertFalse(speaker.enabled)
        self.assertEqual(speaker.voice_name, "none")
        speaker.say("still fine")

    def test_a_broken_voice_never_raises(self):
        backend = FailingBackend()
        speaker = Speaker(backend=backend)
        speaker.say("one")
        speaker.say("two")
        speaker.wait(5.0)
        self.assertFalse(speaker.enabled)
        self.assertIn("broke", speaker.error or "")

    def test_text_is_trimmed_before_speaking(self):
        backend = RecordingBackend()
        speaker = Speaker(backend=backend)
        speaker.say("   ")
        speaker.wait(1.0)
        self.assertEqual(backend.spoken, [])


if __name__ == "__main__":
    unittest.main()
