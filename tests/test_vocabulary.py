"""Tests for the names the microphone is given, and the repair of what it hears.

The defect behind all of this: he said "Unigram" and the app heard "N", then
opened whatever that letter found. Three separate things are checked here -
the line the recogniser is given, the words put right afterwards, and the rule
that stops a half-heard name from being acted on at all.
"""
import tempfile
import unittest
from unittest import mock

from assistant import hearing, live, vocabulary
from tests.helpers import make_context


def make_config(tmp, **values):
    context, _output, _scripted = make_context(tmp)
    for key, value in values.items():
        context.config.set(key, value)
    return context.config


class TheLineGivenToTheEngineTests(unittest.TestCase):
    def test_the_names_he_says_are_in_it(self):
        line = vocabulary.prompt()
        for name in ("Unigram", "NVDA", "JAWS", "Notepad", "Chrome"):
            self.assertIn(name, line)

    def test_it_reads_as_a_sentence_and_ends_with_a_full_stop(self):
        line = vocabulary.prompt()
        self.assertTrue(line.startswith("The speaker says these names:"))
        self.assertTrue(line.endswith("."))

    def test_it_is_cut_at_a_name_and_never_half_a_name(self):
        line = vocabulary.prompt(limit=120)
        self.assertLessEqual(len(line), 160)
        for name in vocabulary.words():
            if name in line:
                continue
            self.assertNotIn(name[:-1], line.replace("The speaker says these names:", ""))

    def test_his_own_words_come_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp, stt_words="Kumbhakar, Unigram")
            line = vocabulary.prompt(config)
        self.assertIn("Kumbhakar", line)
        self.assertLess(line.index("Kumbhakar"), line.index("Unigram"))

    def test_the_words_he_added_are_expected_and_nothing_else(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp)
            self.assertNotIn("Kumbhakar", vocabulary.words(config))
            config.set("stt_words", "Kumbhakar, Odia")
            self.assertIn("Kumbhakar", vocabulary.words(config))
            self.assertIn("Odia", vocabulary.words(config))

    def test_the_same_name_twice_is_only_given_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp, stt_words="unigram, Unigram")
            names = [name.lower() for name in vocabulary.words(config)]
        self.assertEqual(names.count("unigram"), 1)


class TheRepairTests(unittest.TestCase):
    def test_a_name_split_in_two_is_joined(self):
        for said, want in (("open uni gram", "open Unigram"),
                           ("open note pad", "open Notepad"),
                           ("open file exploer", "open File Explorer")):
            fixed, fixes = vocabulary.repair(said)
            self.assertEqual(fixed, want, said)
            self.assertTrue(fixes, said)

    def test_a_name_one_letter_out_is_put_right(self):
        for said, want in (("open nvdia", "open NVDA"),
                           ("open notepd", "open Notepad"),
                           ("open whatsap", "open WhatsApp")):
            fixed, _fixes = vocabulary.repair(said)
            self.assertEqual(fixed, want, said)

    def test_a_name_is_spelled_the_way_the_program_spells_it(self):
        fixed, _fixes = vocabulary.repair("open jaws")
        self.assertEqual(fixed, "open JAWS")

    def test_a_word_with_two_equally_good_names_is_left_alone(self):
        # "code" is one letter from "node" and one from "codes": a spelling
        # cannot settle which was meant, so nothing is changed.
        fixed, _fixes = vocabulary.repair("open code")
        self.assertEqual(fixed, "open code")

    def test_an_ordinary_sentence_is_not_rewritten(self):
        for said in ("the door is open", "what is the weather today",
                     "send a message to my mother"):
            fixed, _fixes = vocabulary.repair(said)
            self.assertEqual(fixed, said)

    def test_a_command_word_is_never_turned_into_a_name(self):
        fixed, _fixes = vocabulary.repair("show the settings and close it")
        self.assertIn("settings", fixed)
        self.assertIn("close", fixed)

    def test_hindi_letters_are_left_to_the_hindi_reader(self):
        said = "नोटपैड खोलो"
        fixed, fixes = vocabulary.repair(said)
        self.assertEqual(fixed, said)
        self.assertEqual(fixes, [])

    def test_the_change_is_reported_so_it_can_be_said_or_logged(self):
        _fixed, fixes = vocabulary.repair("open uni gram")
        self.assertEqual(fixes[0][1], "Unigram")

    def test_his_own_name_is_put_right_too(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp, stt_words="Kumbhakar")
            fixed, _fixes = vocabulary.repair("open kumbakar", vocabulary.words(config))
        self.assertEqual(fixed, "open Kumbhakar")


class WhetherANameCanBeActedOnTests(unittest.TestCase):
    def test_a_name_the_app_knows_is_yes(self):
        for said in ("notepad", "Unigram", "NVDA", "downloads", "my documents notepad"):
            self.assertTrue(vocabulary.knows(said), said)

    def test_a_sound_that_is_not_a_name_is_no(self):
        # What the Hindi ear wrote for "open unigram": not a word in any
        # language, and not something the app can open.
        for said in ("yoonik goy", "opan yoonik goy", "chhal"):
            self.assertFalse(vocabulary.knows(said), said)

    def test_a_path_is_always_a_name(self):
        for said in ("C:\\Users\\Ayush", "/home/ayush", "notes.txt", "https://example.com"):
            self.assertTrue(vocabulary.knows(said), said)


class ALostFirstSyllableIsNotACommandTests(unittest.TestCase):
    def test_one_letter_is_not_a_name(self):
        self.assertFalse(live.names_enough("open n"))
        self.assertFalse(live.names_enough("open"))
        self.assertTrue(live.names_enough("open no"))

    def test_a_command_with_no_name_is_unaffected(self):
        for said in ("timers", "stop", "what is the weather"):
            self.assertTrue(live.names_enough(said), said)

    def test_the_early_end_does_not_fire_on_a_lost_word(self):
        early = live.EarlyPhrase(reads=live.reads_plainly)
        self.assertFalse(early._acts("open n"))
        self.assertFalse(early._acts("open yoonik goy"))
        self.assertTrue(early._acts("open notepad"))


class WhichEarWinsTests(unittest.TestCase):
    def test_a_correct_english_reading_is_not_thrown_away(self):
        # This is the defect: the Hindi model writes Devanagari for an English
        # sentence, and its reading used to win because of the letters alone.
        self.assertFalse(hearing._stream_wins("ओपन यूनिक गोय", "Open Unigram."))

    def test_hindi_is_still_the_streaming_models_to_read(self):
        self.assertTrue(hearing._stream_wins("नोटपैड खोलो", "नोटपैड खोलो"))

    def test_anything_beats_nothing(self):
        self.assertTrue(hearing._stream_wins("ओपन यूनिक", ""))
        self.assertFalse(hearing._stream_wins("", "open unigram"))

    def test_no_other_language_is_read_as_invented_hindi(self):
        # The streaming model is Hindi only. A sentence in German, Tamil or
        # Spanish keeps the phrase engine's reading, whatever the Hindi model
        # thought it heard.
        for written, spoken in (("Öffne Notizblock", "de"), ("குறிப்பேடு", "ta"),
                                ("abre el navegador", "es"), ("открой блокнот", "ru")):
            self.assertFalse(hearing._stream_wins("ओपन यूनिक", written, spoken), spoken)

    def test_hindi_is_decided_by_the_language_the_engine_heard(self):
        self.assertTrue(hearing._stream_wins("नोटपैड खोलो", "notapaid kholo", "hi"))

    def test_hindi_still_works_when_the_phrase_engine_wrote_english_letters(self):
        # An English setting makes the phrase engine write Hindi speech in
        # English letters: "notapaid kholo" is what it makes of नोटपैड खोलो. That
        # reads as a command already, so its reading is kept and the name is put
        # right afterwards - Hindi does not lose its route by this change.
        self.assertFalse(hearing._stream_wins("नोटपैड खोलो", "notapaid kholo"))
        fixed, _fixes = vocabulary.repair("open notapaid")
        self.assertEqual(fixed, "open Notepad")

    def test_a_correct_english_command_is_never_replaced_by_a_hindi_guess(self):
        self.assertFalse(hearing._stream_wins("ओपन यूनिक गोय", "open unigram"))


class TheQuietMicrophoneTests(unittest.TestCase):
    def test_a_quiet_phrase_is_lifted(self):
        import numpy

        quiet = (numpy.ones(1600, dtype="float32") * 0.005)
        lifted, gain = hearing.normalise(quiet)
        self.assertGreater(gain, 3.0)
        # The lift is capped, so the peak rises by the cap and no further.
        self.assertAlmostEqual(float(numpy.max(numpy.abs(lifted))),
                               0.005 * (10 ** (gain / 20.0)), places=4)

    def test_a_loud_phrase_is_left_alone(self):
        import numpy

        loud = numpy.sin(numpy.arange(1600) / 5.0).astype("float32") * 0.8
        lifted, gain = hearing.normalise(loud)
        self.assertEqual(gain, 0.0)
        self.assertTrue((lifted == loud).all())

    def test_nothing_is_ever_clipped(self):
        import numpy

        quiet = numpy.sin(numpy.arange(1600) / 5.0).astype("float32") * 0.002
        lifted, _gain = hearing.normalise(quiet)
        self.assertLessEqual(float(numpy.max(numpy.abs(lifted))), 0.95)

    def test_silence_is_not_amplified_into_noise(self):
        import numpy

        silence = numpy.zeros(1600, dtype="float32")
        lifted, gain = hearing.normalise(silence)
        self.assertEqual(gain, 0.0)
        self.assertEqual(float(numpy.max(numpy.abs(lifted))), 0.0)


class TheMicrophoneTests(unittest.TestCase):
    def test_a_microphone_that_will_not_open_at_16k_still_works(self):
        import numpy

        sound = numpy.arange(4800, dtype="int16")
        read = hearing.resample(sound, 48000, 16000)
        self.assertEqual(read.size, 1600)

    def test_a_pretend_microphone_is_skipped_when_a_real_one_is_there(self):
        devices = [
            {"name": "CABLE Output (VB-Audio Virtual Cable)", "max_input_channels": 2},
            {"name": "Microphone (Realtek Audio)", "max_input_channels": 2},
        ]
        fake = mock.MagicMock()
        fake.query_devices.return_value = devices
        fake.default.device = (0, 0)
        with mock.patch.dict("sys.modules", {"sounddevice": fake}):
            self.assertEqual(hearing.input_device(), 1)

    def test_the_pretend_one_is_used_when_it_is_all_there_is(self):
        devices = [{"name": "Stereo Mix (Realtek)", "max_input_channels": 2}]
        fake = mock.MagicMock()
        fake.query_devices.return_value = devices
        fake.default.device = (0, 0)
        with mock.patch.dict("sys.modules", {"sounddevice": fake}):
            self.assertEqual(hearing.input_device(), 0)

    def test_a_microphone_he_named_is_the_one_used(self):
        devices = [
            {"name": "Microphone (Realtek Audio)", "max_input_channels": 2},
            {"name": "Headset Microphone (USB)", "max_input_channels": 2},
        ]
        fake = mock.MagicMock()
        fake.query_devices.return_value = devices
        fake.default.device = (0, 0)
        with tempfile.TemporaryDirectory() as tmp:
            config = make_config(tmp, stt_device="headset")
            with mock.patch.dict("sys.modules", {"sounddevice": fake}):
                self.assertEqual(hearing.input_device(config), 1)


class WhatTheModelIsToldTests(unittest.TestCase):
    def wav(self):
        import io
        import wave

        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(16000)
            handle.writeframes(b"\x00\x00" * 16000)
        return buffer.getvalue()

    def test_the_names_are_put_in_front_of_the_model(self):
        seen = {}

        class FakeModel:
            def transcribe(self, audio, **options):
                seen.update(options)
                return [], type("Info", (), {"language": "en"})()

        with mock.patch.object(hearing, "_load_model", return_value=FakeModel()):
            hearing.transcribe_local(self.wav(), hint="The speaker says these names: Unigram.")
        self.assertEqual(seen.get("initial_prompt"),
                         "The speaker says these names: Unigram.")

    def test_one_phrase_is_never_context_for_the_next(self):
        seen = {}

        class FakeModel:
            def transcribe(self, audio, **options):
                seen.update(options)
                return [], type("Info", (), {"language": "en"})()

        with mock.patch.object(hearing, "_load_model", return_value=FakeModel()):
            hearing.transcribe_local(self.wav())
        self.assertIs(seen.get("condition_on_previous_text"), False)
        self.assertNotIn("initial_prompt", seen)


class DictationIsHisOwnSentenceTests(unittest.TestCase):
    def test_the_words_are_not_rewritten_while_he_is_dictating(self):
        from assistant import dictation

        seen = {}

        def fake_hear(config, **options):
            seen.update(options)
            return hearing.Hearing(text="open note pad", engine=hearing.ENGINE_LOCAL,
                                   confidence=0.9, level=50)

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch.object(hearing, "hear", side_effect=fake_hear):
                result = dictation.capture(context)
        self.assertEqual(seen.get("names"), False)
        self.assertEqual(result.text, "open note pad")


class AOneLetterProgramIsRefusedTests(unittest.TestCase):
    def test_it_asks_instead_of_searching_for_one_letter(self):
        from assistant.commands import apps

        worked, message = apps.open_app("n")
        self.assertFalse(worked)
        self.assertIn("too short", message)
