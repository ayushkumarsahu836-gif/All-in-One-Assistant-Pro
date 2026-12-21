"""Tests for spoken output and the speech queue."""
import time
import unittest
from unittest import mock

from assistant import winutil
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


class PowerShellScriptTests(unittest.TestCase):
    """The Windows voice script is built here, so its text can be checked."""

    def build(self, **kwargs):
        with mock.patch.object(winutil, "is_windows", return_value=True), mock.patch.object(
            winutil, "run_powershell", return_value=(0, "", "")
        ) as run:
            winutil.speak_with_powershell("hello", **kwargs)
        return run.call_args[0][0]

    def test_a_chosen_voice_is_selected_and_quoted_safely(self):
        script = self.build(rate=1, volume=80, voice="Microsoft Zira O'Brien")
        self.assertIn("SelectVoice('Microsoft Zira O''Brien')", script)
        self.assertIn("$voice.Rate = 1;", script)
        self.assertIn("$voice.Volume = 80;", script)

    def test_no_chosen_voice_means_no_selection(self):
        self.assertNotIn("SelectVoice", self.build())

    def test_the_words_never_reach_the_command_line(self):
        script = self.build()
        self.assertNotIn("hello", script)
        self.assertIn("Get-Content -Raw -LiteralPath", script)


if __name__ == "__main__":
    unittest.main()
