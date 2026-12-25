"""Tests for spoken output and the speech queue."""
import threading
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


class CutOffBackend(Backend):
    """A voice that speaks until it is stopped, then fails like a killed process."""

    name = "cut-off"
    available = True

    def __init__(self) -> None:
        self.calls = 0
        self.started = threading.Event()
        self.release = threading.Event()

    def speak(self, text: str) -> None:
        self.calls += 1
        self.started.set()
        self.release.wait(5.0)
        raise RuntimeError("the voice process was stopped")

    def stop(self) -> None:
        self.release.set()


class ClosingStopsTheVoiceTests(unittest.TestCase):
    """Closing the window must not leave a voice process running behind it."""

    def test_nothing_is_spoken_after_close(self):
        backend = RecordingBackend()
        speaker = Speaker(backend=backend)
        for word in ("one", "two", "three"):
            speaker.say(word)
        speaker.close()
        spoken_by_then = list(backend.spoken)
        time.sleep(0.1)
        self.assertEqual(backend.spoken, spoken_by_then)
        speaker.say("after the close")
        time.sleep(0.1)
        self.assertEqual(backend.spoken, spoken_by_then)

    def test_a_queued_sentence_is_dropped_rather_than_spoken(self):
        backend = CutOffBackend()
        speaker = Speaker(backend=backend)
        speaker.say("one")
        speaker.say("two")
        self.assertTrue(backend.started.wait(2.0))
        speaker.close()
        self.assertEqual(backend.calls, 1)
        self.assertFalse(speaker._busy())

    def test_a_voice_cut_off_by_the_close_is_not_tried_again(self):
        # The retry is what started a fresh PowerShell after the window had
        # already swept up the children it knew about, so it is the thing to hold.
        backend = CutOffBackend()
        speaker = Speaker(backend=backend)
        speaker.say("one")
        self.assertTrue(backend.started.wait(2.0))
        speaker.close()
        time.sleep(0.1)
        self.assertEqual(backend.calls, 1)

    def test_closing_twice_is_harmless(self):
        speaker = Speaker(backend=RecordingBackend())
        speaker.close()
        speaker.close()
        self.assertFalse(speaker._busy())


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
        self.assertIn("Get-Content -Raw -Encoding UTF8 -LiteralPath", script)


if __name__ == "__main__":
    unittest.main()


class QwenVoiceTests(unittest.TestCase):
    """Qwen's voice is wired: it speaks through Alibaba's service with a key."""

    def test_without_a_key_it_says_what_is_missing(self):
        from assistant import speech

        backend = speech.QwenTTSBackend(key="")
        self.assertFalse(backend.available)
        self.assertIn("qwen_tts_key", backend.problem)

    def test_it_asks_for_the_sound_and_plays_it(self):
        from assistant import speech

        seen = {}

        class FakeResponse:
            def read(self):
                return b'{"output": {"audio": {"url": "https://example.invalid/a.wav"}}}'

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        def fake_urlopen(request, timeout=120):
            seen["url"] = request.full_url
            seen["body"] = request.data.decode()
            seen["headers"] = dict(request.headers)
            return FakeResponse()

        backend = speech.QwenTTSBackend(key="sk-test", voice="Cherry")
        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen), \
             mock.patch("urllib.request.urlretrieve") as retrieve, \
             mock.patch.object(speech, "play_wav") as play:
            backend.speak("नमस्ते")
        self.assertIn("dashscope", seen["url"])
        import json as _json

        self.assertEqual(_json.loads(seen["body"])["input"]["text"], "नमस्ते")
        self.assertEqual(seen["headers"].get("Authorization"), "Bearer sk-test")
        retrieve.assert_called_once()
        play.assert_called_once()

    def test_cosyvoice_says_what_is_missing_when_it_is_not_installed(self):
        from assistant import speech

        backend = speech.CosyVoiceBackend(model="")
        self.assertFalse(backend.available)
        self.assertIn("cosyvoice_model", backend.problem)

    def test_both_engines_are_in_the_engine_list(self):
        from assistant import speech

        self.assertIn("qwen-tts", speech.BACKENDS)
        self.assertIn("cosyvoice", speech.BACKENDS)


class OptionalVoiceBackendsTests(unittest.TestCase):
    """Bark, MeloTTS, StyleTTS2 and Parler-TTS are wired, and say what they need."""

    def test_each_one_is_in_the_engine_list(self):
        from assistant import speech

        for name in ("bark", "melotts", "styletts2", "parler"):
            self.assertIn(name, speech.BACKENDS)

    def test_each_one_explains_what_is_missing(self):
        from assistant import speech

        cases = [
            (speech.BarkBackend(), "bark"),
            (speech.MeloTTSBackend(), "MeloTTS"),
            (speech.StyleTTS2Backend(), "styletts2_model"),
            (speech.ParlerTTSBackend(), "parler-tts"),
        ]
        for backend, word in cases:
            self.assertFalse(backend.available, backend.name)
            self.assertIn(word.lower(), backend.problem.lower(), backend.name)

    def test_styletts2_asks_for_a_reference_voice_too(self):
        from assistant import speech

        backend = speech.StyleTTS2Backend(model="/tmp/does-not-exist")
        self.assertFalse(backend.available)
        self.assertIn("styletts2_sample", backend.problem)

    def test_melotts_is_wired_to_a_fake_package_and_plays_its_wav(self):
        import sys
        import types

        from assistant import speech

        played = {}

        class FakeModel:
            class hps:
                class data:
                    spk2id = {"EN-US": 0}

            def tts_to_file(self, text, speaker, path, speed=1.0):
                open(path, "wb").write(b"RIFF")

        package = types.ModuleType("melo")
        api = types.ModuleType("melo.api")
        api.TTS = lambda language="EN", device="auto": FakeModel()
        package.api = api
        with mock.patch.dict(sys.modules, {"melo": package, "melo.api": api}), \
             mock.patch.object(speech, "play_wav",
                               side_effect=lambda path, volume: played.setdefault("path", path)):
            backend = speech.MeloTTSBackend()
            self.assertTrue(backend.available)
            backend.speak("नमस्ते")
        self.assertTrue(played["path"].endswith(".wav"))
