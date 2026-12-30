"""Tests for hearing: which engine listens, in which language, and how sure it is."""
import io
import json
import tempfile
import unittest
from unittest import mock

from assistant import hearing, machinevoice
from tests.helpers import make_context

#: numpy arrives with the hearing engine, and these tests record sound, so on a
#: machine where the engine is not installed yet there is nothing to record with.
try:
    import numpy as _numpy  # noqa: F401
    HAVE_NUMPY = True
except Exception:
    HAVE_NUMPY = False


def make_config(tmp, **values):
    context, _output, _scripted = make_context(tmp)
    for key, value in values.items():
        context.config.set(key, value)
    return context.config


class LanguageTests(unittest.TestCase):
    """No language is ever handed to the engine: it works each phrase out itself."""

    def test_every_phrase_is_read_in_its_own_language(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp, stt_language="hindi")
            self.assertIsNone(hearing.language_of(config))
            config.set("stt_language", "english")
            self.assertIsNone(hearing.language_of(config))
            config.set("stt_language", "auto")
            self.assertIsNone(hearing.language_of(config))

    def test_a_code_left_in_the_file_by_an_older_copy_is_ignored(self):
        # Otherwise a copy that once said "english" would keep forcing English
        # on a Hindi sentence, which is the thing he asked to stop.
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp, stt_language="kn")
            self.assertIsNone(hearing.language_of(config))
            config.set("stt_language", "not a language")
            self.assertIsNone(hearing.language_of(config))

    def test_the_engine_still_knows_every_language_it_can_hear(self):
        self.assertGreaterEqual(len(hearing.LANGUAGES), 30)
        for name in ("bengali", "tamil", "telugu", "urdu", "arabic", "spanish",
                     "french", "japanese", "chinese", "russian", "swahili"):
            self.assertIn(name, hearing.LANGUAGES)
            self.assertTrue(hearing.LANGUAGES[name])


class HearingResultTests(unittest.TestCase):
    def test_a_phrase_is_read_back_with_its_engine_and_sureness(self):
        heard = hearing.Hearing(text="read the time", engine=hearing.ENGINE_LOCAL,
                                confidence=0.9, level=42)
        self.assertTrue(heard.ok)
        self.assertFalse(heard.unsure)
        line = heard.describe()
        self.assertIn("read the time", line)
        self.assertIn("faster-whisper", line)
        self.assertIn("90", line)

    def test_a_doubtful_phrase_is_unsure(self):
        heard = hearing.Hearing(text="delete the notes", engine=hearing.ENGINE_LOCAL,
                                confidence=0.3)
        self.assertTrue(heard.unsure)

    def test_an_engine_without_a_confidence_says_so_rather_than_inventing_one(self):
        heard = hearing.Hearing(text="open notes", engine=hearing.ENGINE_WINDOWS)
        self.assertIn("does not report", heard.describe())

    def test_no_words_is_not_ok(self):
        self.assertFalse(hearing.Hearing(text="   ").ok)


class EngineTests(unittest.TestCase):
    def test_faster_whisper_missing_is_named_plainly(self):
        def refuse(*_args, **_kwargs):
            raise ImportError("no faster_whisper here")

        with mock.patch.object(hearing, "_load_model", refuse):
            heard = hearing.transcribe_local(b"RIFFxxxxWAVE", size="small")
        self.assertFalse(heard.ok)
        self.assertIn("hearing engine", heard.error)
        self.assertIn("faster-whisper", heard.error)
        # The ImportError's own words are kept for the log, not said aloud.
        self.assertNotIn("no faster_whisper here", heard.error)
        self.assertIn("no faster_whisper here", heard.detail)

    def test_no_sound_is_not_sent_to_the_engine(self):
        heard = hearing.transcribe_local(b"", size="small")
        self.assertFalse(heard.ok)
        self.assertIn("no sound", heard.error)

    def test_the_api_needs_an_address_and_a_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp)
            ready, why = hearing.api_ready(config)
            self.assertFalse(ready)
            self.assertIn("stt_api_url", why)
            config.set("stt_api_url", "https://example.invalid/v1")
            config.set("stt_api_key", "KEY")
            self.assertTrue(hearing.api_ready(config)[0])

    def test_the_api_returns_its_words(self):
        class FakeResponse:
            def read(self):
                return json.dumps({"text": "read the time"}).encode()

            def __enter__(self):
                return self

            def __exit__(self, *_exc):
                return False

        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp, stt_api_url="https://example.invalid/v1",
                                 stt_api_key="KEY")
            with mock.patch("urllib.request.urlopen", return_value=FakeResponse()):
                heard = hearing.transcribe_api(hearing.wav_bytes(b"\x00\x00" * 160),
                                               config)
        self.assertTrue(heard.ok)
        self.assertEqual(heard.text, "read the time")
        self.assertEqual(heard.engine, hearing.ENGINE_API)

    def test_the_windows_recogniser_is_not_in_the_listening_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp, stt_engine="windows")
            with mock.patch.object(hearing, "transcribe_windows",
                                   return_value=hearing.Hearing(text="hello",
                                                                engine=hearing.ENGINE_WINDOWS)):
                heard = hearing.hear(config)
        self.assertFalse(heard.ok)
        self.assertIn("no longer used", heard.error)

    def test_automatic_does_not_fall_back_to_the_windows_recogniser(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp)
            with mock.patch.object(hearing, "local_ready", return_value=(False, "not installed")), \
                    mock.patch.object(hearing, "transcribe_windows",
                                      return_value=hearing.Hearing(text="open notes",
                                                                   engine=hearing.ENGINE_WINDOWS)):
                heard = hearing.hear(config)
        self.assertFalse(heard.ok)
        self.assertEqual(heard.text, "")
        self.assertIn("Nothing is listening", heard.error)

    def test_nothing_available_says_what_to_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp)
            with mock.patch.object(hearing, "local_ready", return_value=(False, "no faster-whisper")):
                heard = hearing.hear(config)
        self.assertFalse(heard.ok)
        self.assertIn("Nothing is listening", heard.error)
        self.assertIn("Install the hearing engine", heard.error)

    def test_the_engine_missing_message_says_what_to_do(self):
        said = hearing.engine_missing_message()
        self.assertIn("not in this copy of the program", said)
        self.assertIn("Install hearing", said)
        self.assertNotIn("pip", said)

    def test_nothing_the_person_sees_tells_them_to_run_pip(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp)
            for line in (hearing.describe(config), hearing.engine_missing_message(),
                         hearing.install_engine(config),
                         hearing.local_ready()[1]):
                self.assertNotIn("pip install", line)
                self.assertNotIn("python -m", line)

    def test_the_engine_is_fetched_as_wheels_with_no_pip(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp)
            with mock.patch.object(hearing, "_wheel_url",
                                   side_effect=OSError("no build for this system")):
                worked, why = hearing.install_packages(config)
        self.assertFalse(worked)
        self.assertIn("could not be fetched", why)
        self.assertNotIn("pip", why)

    def test_installing_without_the_engine_says_why(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp)
            with mock.patch.object(hearing, "install_packages",
                                   return_value=(False, "no build for this system")):
                said = hearing.install_engine(config)
        self.assertIn("no build for this system", said)

    def test_the_models_folder_sits_beside_the_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp)
            self.assertIn("models", hearing.model_folder(config))
        self.assertEqual(hearing.installed_models(config), [])

    def test_describe_says_which_engine_will_hear(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp)
            with mock.patch.object(hearing, "local_ready", return_value=(True, "")):
                line = hearing.describe(config)
            self.assertIn("faster-whisper", line)
            self.assertIn("small", line)


def _numpy_here() -> bool:
    """Whether numpy is installed, which the recorder needs to read sound."""
    try:
        import numpy  # noqa: F401
    except Exception:
        return False
    return True


@unittest.skipUnless(_numpy_here(), "numpy is needed to simulate a microphone")
class TurnTakingTests(unittest.TestCase):
    """When a phrase ends: he stops talking, not a timer.

    A simulated microphone feeds the recorder the sound it would have read, so
    the rule that ends a phrase is tested without a microphone in the room. The
    build machines run the tests before they install the hearing engine, so the
    class skips there; it runs wherever numpy is present.
    """

    RATE = 16000

    def blocks(self, script):
        """Turn (seconds, level out of 100) pairs into the blocks a microphone gives."""
        import numpy
        block = int(self.RATE * 0.1)
        for seconds, level in script:
            peak = int(level / 100.0 * 32768)
            for _ in range(max(1, int(round(seconds / 0.1)))):
                yield numpy.full(block, peak, dtype="int16")

    def record(self, script, **options):
        import numpy  # noqa: F401  (the recorder needs it, as on a real machine)
        return hearing.record_phrase(rate=self.RATE, blocks=self.blocks(script), **options)

    def test_a_whole_dictation_is_kept_even_when_it_runs_past_the_old_eight_seconds(self):
        # A noisy room, then twelve seconds of speech, then quiet. The old
        # recorder stopped at eight seconds and the assistant answered into the
        # rest of the sentence; this one keeps all of it and waits for the pause.
        wav, level, error = self.record(
            [(0.4, 8), (12.0, 60), (2.0, 4)])
        self.assertEqual(error, "")
        self.assertGreater(level, 50)
        seconds = (len(wav) - 44) / 2.0 / self.RATE
        self.assertGreater(seconds, 12.0)
        self.assertLess(seconds, 14.0)

    def test_a_breath_in_the_middle_does_not_end_the_phrase(self):
        # 0.6s of quiet is a comma, not the end of a sentence.
        wav, _level, error = self.record(
            [(0.4, 8), (2.0, 60), (0.6, 5), (2.0, 60), (2.0, 4)])
        self.assertEqual(error, "")
        seconds = (len(wav) - 44) / 2.0 / self.RATE
        self.assertGreater(seconds, 4.0)

    def test_a_real_pause_ends_the_phrase_about_a_second_after_the_voice(self):
        wav, _level, _error = self.record(
            [(0.4, 8), (1.0, 60), (3.0, 4)])
        seconds = (len(wav) - 44) / 2.0 / self.RATE
        self.assertGreaterEqual(seconds, 1.4)
        self.assertLess(seconds, 2.6)

    def test_a_silent_microphone_comes_back_empty_after_the_wait(self):
        wav, _level, error = self.record([(9.0, 6)], wait=2.0)
        self.assertEqual(wav, b"")
        self.assertEqual(error, "")

    def test_a_loud_room_is_not_mistaken_for_speech(self):
        # A fan at 20 out of 100 with nobody talking is the room, not him.
        wav, _level, _error = self.record([(6.0, 20)], wait=2.0)
        self.assertEqual(wav, b"")

    def test_the_phrase_still_stops_at_the_longest_allowed(self):
        wav, _level, _error = self.record(
            [(0.4, 8), (40.0, 60)], max_seconds=5.0)
        seconds = (len(wav) - 44) / 2.0 / self.RATE
        self.assertLess(seconds, 6.0)


class DecodeAndFailureTests(unittest.TestCase):
    """The sound is read here, and a failure is one plain sentence."""

    def wav(self, samples=16000, rate=16000, channels=1, width=2):
        """A WAV of a tone, built with the standard library so this runs anywhere."""
        import array
        import math
        import wave as wavemod
        import io

        values = array.array("h", (int(math.sin(index * 0.05) * 8000) for index in range(samples)))
        if channels == 2:
            stereo = array.array("h")
            for value in values:
                stereo.append(value)
                stereo.append(value)
            values = stereo
        tone = values
        buffer = io.BytesIO()
        with wavemod.open(buffer, "wb") as handle:
            handle.setnchannels(channels)
            handle.setsampwidth(width)
            handle.setframerate(rate)
            handle.writeframes(tone.tobytes())
        return buffer.getvalue()

    @unittest.skipUnless(_numpy_here(), "numpy is needed to read sound")
    def test_the_sound_is_read_here_as_a_float_array(self):
        import numpy

        sound = hearing.samples_from_wav(self.wav())
        self.assertEqual(sound.dtype, numpy.float32)
        self.assertEqual(sound.shape, (16000,))
        self.assertLessEqual(float(abs(sound).max()), 1.0)

    @unittest.skipUnless(_numpy_here(), "numpy is needed to read sound")
    def test_two_channels_are_averaged_into_one(self):
        sound = hearing.samples_from_wav(self.wav(channels=2))
        self.assertEqual(sound.shape, (16000,))

    def test_sound_that_is_not_the_form_we_record_is_refused(self):
        with self.assertRaises(ValueError):
            hearing.samples_from_wav(self.wav(rate=44100))

    @unittest.skipUnless(_numpy_here(), "numpy is needed to read sound")
    def test_the_model_is_given_the_sound_itself_not_a_file(self):
        # This is the defect he hit: handing faster-whisper a file sent it into
        # its PyAV decoder, which asks for an argument PyAV 19 removed, so every
        # phrase failed with "open() got an unexpected keyword argument
        # 'metadata_errors'". The model now gets the samples.
        import numpy

        seen = {}

        class FakeModel:
            def transcribe(self, audio, **options):
                seen["audio"] = audio
                seen["options"] = options
                return [], type("Info", (), {"language": "en"})()

        with mock.patch.object(hearing, "_load_model", return_value=FakeModel()):
            heard = hearing.transcribe_local(self.wav())
        self.assertIsInstance(seen["audio"], numpy.ndarray)
        self.assertEqual(heard.engine, hearing.ENGINE_LOCAL)
        self.assertEqual(heard.error, "")

    @unittest.skipUnless(_numpy_here(), "numpy is needed to read sound")
    def test_a_decoder_failure_is_one_plain_sentence(self):
        class Broken:
            def transcribe(self, audio, **options):
                raise TypeError("open() got an unexpected keyword argument 'metadata_errors'")

        with mock.patch.object(hearing, "_load_model", return_value=Broken()):
            heard = hearing.transcribe_local(self.wav())
        self.assertEqual(heard.error, hearing.HEARING_FAILED)
        self.assertNotIn("TypeError", heard.error)
        self.assertNotIn("metadata_errors", heard.error)
        self.assertIn("microphone", heard.error)
        # The technical reason is kept for the log, not for his ears.
        self.assertIn("metadata_errors", heard.detail)


@unittest.skipUnless(HAVE_NUMPY, "numpy comes with the hearing engine")
class TheMeterAndTheEarlyEndTests(unittest.TestCase):
    """What the strip shows, and what ends a phrase before the silence does."""

    RATE = 16000

    def blocks(self, script):
        import numpy

        block = int(self.RATE * 0.1)
        for seconds, level in script:
            peak = int(level / 100.0 * 32768)
            for _ in range(max(1, int(round(seconds / 0.1)))):
                yield numpy.full(block, peak, dtype="int16")

    def test_every_block_is_reported_and_the_strip_falls_to_nought(self):
        levels = []
        hearing.record_phrase(rate=self.RATE, blocks=self.blocks([(0.3, 2), (0.4, 60), (1.0, 2)]),
                              on_level=levels.append, silence=0.4)
        self.assertTrue(levels, "the meter is driven by the microphone")
        self.assertGreater(max(levels), 40, "his voice moves it")
        self.assertEqual(levels[-1], 0, "and it drops when the microphone closes")

    def test_the_phrase_ends_when_the_words_are_known_not_when_the_quiet_is(self):
        import numpy

        block = int(self.RATE * 0.1)
        read = {"n": 0}
        quiet = int(2 / 100.0 * 32768)
        loud = int(60 / 100.0 * 32768)

        def blocks():
            # The room first, as a real microphone gives it, then his voice.
            for _ in range(3):
                read["n"] += 1
                yield numpy.full(block, quiet, dtype="int16")
            for _ in range(60):
                read["n"] += 1
                yield numpy.full(block, loud, dtype="int16")

        def known():
            return read["n"] >= 8

        wav, _level, error = hearing.record_phrase(rate=self.RATE, blocks=blocks(),
                                                   end_early=known, silence=2.0)
        self.assertEqual(error, "")
        self.assertTrue(wav)
        self.assertLess(read["n"], 20, "the words are known, so the phrase is over")

    def test_the_whole_phrase_is_read_by_the_phrase_engine(self):
        """One clean reading of the whole phrase, not an answer from its middle.

        He asked for this in his own words: the reading that arrives while he is
        still speaking is shown, and the words that are acted on are read from
        the finished phrase. A streaming reading that looks like a command is
        not acted on any more.
        """
        from unittest import mock

        from assistant import streaming

        def slow_blocks():
            """A microphone that arrives at the speed a microphone really does."""
            import time as clock

            import numpy

            block = int(self.RATE * 0.1)
            for level in (2, 2, 60, 60, 60, 60, 60, 60, 60, 60):
                clock.sleep(0.1)
                yield numpy.full(block, int(level / 100.0 * 32768), dtype="int16")

        class Settling:
            """A streaming ear that reads the sentence as it arrives."""

            def __init__(self):
                self.text_ = ""

            def feed(self, samples):
                self.text_ = "open notepad"
                return self.text_

            def text(self):
                return self.text_

            def ended(self):
                return False

            def reset(self):
                pass

        asked = []

        def phrase_engine(*args, **options):
            asked.append(options)
            return hearing.Hearing(text="open notepad", engine=hearing.ENGINE_LOCAL,
                                   confidence=0.9)

        with mock.patch.object(hearing, "local_ready", return_value=(True, "")), \
                mock.patch.object(streaming, "open_streamer", return_value=Settling()), \
                mock.patch.object(hearing, "transcribe_local", side_effect=phrase_engine), \
                mock.patch.object(hearing, "_microphone_blocks",
                                  side_effect=lambda rate, block: slow_blocks()):
            heard = hearing.hear(None, quick=True)
        self.assertTrue(heard.ok, heard.error)
        self.assertEqual(heard.engine, hearing.ENGINE_LOCAL,
                         "the finished phrase is read, not the streaming guess")
        # The name comes back spelled the way the program spells it.
        self.assertEqual(heard.text, "open Notepad")
        self.assertEqual(len(asked), 1, "the phrase engine read the whole phrase once")
        self.assertTrue(asked[0].get("hint"), "the names are given to the engine")


class TheModelHeChoseTests(unittest.TestCase):
    """The model chosen in the settings is the one that gets installed.

    It was not: install_engine had "small" as its own default, so pressing
    Install hearing downloaded small whatever the settings said, and the model he
    picked was the one left out. He reported that as models that were left out
    not installed.
    """

    def test_the_settings_decide_and_nothing_else_does(self):
        import sys
        import types

        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp)
            config.set("stt_model", "medium")
            asked = {}

            def fake_download(repo_id="", **_kwargs):
                asked["repo"] = repo_id

            module = types.ModuleType("huggingface_hub")
            module.snapshot_download = fake_download
            saved = sys.modules.get("huggingface_hub")
            sys.modules["huggingface_hub"] = module
            try:
                with mock.patch.object(hearing, "engine_present", return_value=True), \
                        mock.patch.object(hearing, "microphone_present", return_value=True):
                    said = hearing.install_engine(config)
            finally:
                if saved is not None:
                    sys.modules["huggingface_hub"] = saved
                else:
                    sys.modules.pop("huggingface_hub", None)
        self.assertIn("medium", asked.get("repo", ""), said)
        self.assertIn("medium", said)


@unittest.skipUnless(HAVE_NUMPY, "numpy comes with the hearing engine")
class WhatTheRecogniserIsGivenTests(unittest.TestCase):
    """The end of the echo work: what actually reaches the streaming ear.

    The machine is playing and he talks over it. The block the recogniser is fed
    must be his voice, not the machine's. The rig is synthetic and named so: two
    tones standing in for the two voices, at a room's delay and level. A real
    room is still his machine's to confirm.
    """

    RATE = 16000
    BLOCK = 1600

    class Watcher:
        """The output, playing, with a reference of what it is playing."""

        def __init__(self, reference):
            self._reference = reference

        def machine_talking(self):
            return True

        def reference(self):
            return self._reference

        def wait_until_quiet(self, _seconds):
            return True

    class Ears:
        """A streaming ear that keeps every block it was given."""

        def __init__(self):
            self.heard = []

        def feed(self, samples):
            self.heard.append(samples.copy())
            return ""

        def text(self):
            return ""

        def ended(self):
            return False

        def reset(self):
            pass

    def signals(self, seconds=2.0):
        import numpy

        moments = numpy.arange(int(self.RATE * seconds)) / float(self.RATE)
        machine = (0.30 * numpy.sin(2 * numpy.pi * 210 * moments)
                   + 0.18 * numpy.sin(2 * numpy.pi * 430 * moments)).astype("float32")
        his = (0.14 * numpy.sin(2 * numpy.pi * 780 * moments)).astype("float32")
        return machine, his

    def blocks(self, machine, his, delay=800, gain=0.55):
        import numpy

        mixed = his.copy()
        mixed[delay:] += gain * machine[:machine.size - delay]
        mixed = numpy.clip(mixed * 32768.0, -32768, 32767).astype("int16")
        for start in range(0, mixed.size - self.BLOCK, self.BLOCK):
            yield mixed[start:start + self.BLOCK]

    def test_his_words_reach_the_ear_when_the_machine_is_talking(self):
        import numpy

        machine, his = self.signals()
        reference = numpy.concatenate([machine, machine]) * 32768.0
        ears = self.Ears()
        hearing.record_phrase(rate=self.RATE, stream=ears,
                              blocks=self.blocks(machine, his),
                              output=self.Watcher(reference.astype("int16")),
                              silence=0.4, wait=0.0)
        self.assertTrue(ears.heard, "the ear was given sound")
        got = numpy.concatenate(ears.heard).astype("float32") / 32768.0
        machine_share = abs(machinevoice.correlation(got, machine[:got.size]))
        his_share = abs(machinevoice.correlation(got, his[:got.size]))
        self.assertLess(machine_share, 0.25, "the machine's copy was taken out")
        self.assertGreater(his_share, 0.8, "and his voice is what is left")

    def test_with_no_reference_nothing_is_subtracted(self):
        import numpy

        machine, _his = self.signals()
        # No loopback to read means no copy to subtract and nothing to compare:
        # the microphone fails open, exactly as it did before any of this, which
        # is the fault he would rather have than a listener that goes deaf.
        class NoReference(self.Watcher):
            def reference(self):
                return None

        played = (machine[:self.BLOCK] * 32768.0).astype("int16")
        ears = self.Ears()
        hearing.record_phrase(rate=self.RATE, stream=ears,
                              blocks=(block for block in [played] * 30),
                              output=NoReference(None), silence=0.4, wait=0.0)
        self.assertEqual(len(ears.heard), 30, "with nothing to compare, nothing is dropped")


if __name__ == "__main__":
    unittest.main()

@unittest.skipUnless(HAVE_NUMPY, "numpy comes with the hearing engine")
class BargeInTests(unittest.TestCase):
    """He talks over the answer, and the answer stops where it is.

    The answer is the machine's own voice, so it arrives in the microphone as a
    copy of the loopback. A block that is that copy is not him and must never
    stop anything. A block that is louder than the loopback can account for is
    him on top of it, and two of those in a row stop the answer.
    """

    RATE = 16000

    class Watcher:
        """The output, playing, with a reference that is what it plays."""

        def __init__(self, talking=True, reference=None):
            self.talking = talking
            self._reference = reference

        def machine_talking(self):
            return self.talking

        def reference(self):
            return self._reference

        def wait_until_quiet(self, _seconds):
            raise AssertionError("the microphone must not wait while it is listening over the answer")

    def blocks(self, script):
        import numpy

        block = int(self.RATE * 0.1)
        for seconds, level in script:
            peak = int(level / 100.0 * 32768)
            for _ in range(max(1, int(round(seconds / 0.1)))):
                yield numpy.full(block, peak, dtype="int16")

    def test_his_voice_over_the_answer_stops_it(self):
        cut = []
        hearing.record_phrase(rate=self.RATE, blocks=self.blocks([(0.6, 60), (0.6, 2)]),
                              output=self.Watcher(talking=True, reference=None),
                              interrupt=lambda: cut.append(True))
        self.assertTrue(cut, "talking over the answer stops it")

    def test_it_stops_after_a_fifth_of_a_second_not_after_the_sentence(self):
        import numpy

        cut_at = []
        block = int(self.RATE * 0.1)
        counter = {"n": 0}

        def blocks():
            for index in range(40):
                counter["n"] = index
                level = 60 if index >= 5 else 2
                yield numpy.full(block, int(level / 100.0 * 32768), dtype="int16")

        hearing.record_phrase(rate=self.RATE, blocks=blocks(),
                              output=self.Watcher(talking=True, reference=None),
                              interrupt=lambda: cut_at.append(counter["n"]))
        self.assertTrue(cut_at)
        self.assertLessEqual(cut_at[0], 7, "two blocks of his voice, and no more")

    def test_the_answer_playing_back_never_stops_it(self):
        import math

        import numpy

        cut = []
        block = int(self.RATE * 0.1)
        # The microphone hears exactly what the speakers play: the same numbers,
        # and a sound with a shape rather than a flat level, which has nothing
        # to compare.
        moments = numpy.arange(block * 20) / float(self.RATE)
        played = (9000 * numpy.sin(2 * math.pi * 220 * moments)).astype("int16")

        def blocks():
            for index in range(20):
                yield played[index * block:(index + 1) * block]

        hearing.record_phrase(rate=self.RATE, blocks=blocks(),
                              output=self.Watcher(talking=True, reference=played),
                              interrupt=lambda: cut.append(True))
        self.assertEqual(cut, [], "the app's own voice is not him")

    def test_nothing_is_cut_when_nothing_is_playing(self):
        cut = []
        hearing.record_phrase(rate=self.RATE, blocks=self.blocks([(0.6, 60), (0.6, 2)]),
                              output=self.Watcher(talking=False, reference=None),
                              interrupt=lambda: cut.append(True))
        self.assertEqual(cut, [], "with nothing playing there is nothing to stop")

    def test_without_an_interrupt_the_microphone_waits_as_it_always_did(self):
        class Waiting:
            waited = False

            def machine_talking(self):
                return True

            def reference(self):
                return None

            def wait_until_quiet(self, _seconds):
                Waiting.waited = True

        hearing.record_phrase(rate=self.RATE, blocks=self.blocks([(0.3, 2)]),
                              output=Waiting())
        self.assertTrue(Waiting.waited, "dictate and press-to-talk still wait for quiet")

