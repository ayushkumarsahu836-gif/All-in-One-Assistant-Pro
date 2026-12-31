"""Tests for the correction between hearing a phrase and acting on it.

The defect he reported: the app transcribes what it hears and then acts on it
literally, so a word written slightly wrong becomes a command nobody has and he
gets no answer. These tests hold the correction layer to three rules - it repairs
what it knows, it never edits his own words, and when it cannot decide it says so
instead of guessing.
"""
import io
import tempfile
import unittest
import wave
from unittest import mock

from assistant import correction, hearing, vocabulary
from assistant.commands import load_all
from tests.helpers import make_context

load_all()


class TheWordsItPutsRightTests(unittest.TestCase):
    def test_a_program_name_heard_wrong_is_the_program(self):
        for said, want in (("open exel", "open Excel"),
                           ("open xcell", "open xcell"),
                           ("open uni gram", "open Unigram"),
                           ("open google crome", "open Google Chrome"),
                           ("open note pad", "open Notepad")):
            fixed = correction.correct(said)
            self.assertEqual(fixed.text, want, said)

    def test_the_program_it_took_is_named_so_he_knows_what_ran(self):
        fixed = correction.correct("open exel")
        self.assertIn("Excel", fixed.announcement())
        self.assertIn("exel", fixed.announcement())

    def test_a_command_heard_wrong_is_the_command(self):
        for said, want in (("timres", "timers"),
                           ("open timres", "open timers")):
            fixed = correction.correct(said)
            self.assertEqual(fixed.text, want, said)
            self.assertTrue(fixed.changes, said)

    def test_two_letters_the_wrong_way_round_is_one_mistake(self):
        # "timres" is "timers" with two letters swapped, which is how a
        # recogniser writes a word it nearly knew.
        self.assertEqual(correction.correct("timres").text, "timers")

    def test_a_multi_word_name_is_not_broken_into_a_command(self):
        # "file" is one letter from the command "files"; the name must survive.
        fixed = correction.correct("open file exploer")
        self.assertEqual(fixed.text, "open File Explorer")


class ItNeverEditsHisOwnWordsTests(unittest.TestCase):
    def test_an_ordinary_sentence_is_left_alone(self):
        for said in ("the door is open", "set a timer for 5 minutes",
                     "remind me to call the bank tomorrow"):
            fixed = correction.correct(said)
            self.assertEqual(fixed.text, said, said)
            self.assertEqual(fixed.changes, [], said)

    def test_a_common_word_is_not_turned_into_a_command(self):
        # "door" is one letter from "dir", which is a command. A sentence about
        # a door is not a command.
        self.assertEqual(correction.correct("the door is open").text,
                         "the door is open")

    def test_a_short_word_is_never_touched(self):
        for said in ("no", "go", "up", "on", "in"):
            self.assertEqual(correction.correct(said).text, said, said)

    def test_dictation_keeps_every_mis_hearing(self):
        from assistant import dictation

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch.object(hearing, "hear", autospec=True) as fake:
                fake.return_value = hearing.Hearing(text="open exel", confidence=0.9,
                                                    engine=hearing.ENGINE_LOCAL)
                dictation.capture(context)
        self.assertIs(fake.call_args.kwargs.get("names"), False)


class WhenItCannotDecideTests(unittest.TestCase):
    def test_a_word_that_could_be_two_commands_is_reported_not_chosen(self):
        fixed = correction.correct("timr")
        self.assertEqual(fixed.text, "timr", "it must not pick one of the two")
        self.assertTrue(fixed.uncertain)
        heard, options = fixed.uncertain[0]
        self.assertEqual(heard, "timr")
        self.assertIn("timer", options)
        self.assertIn("time", options)

    def test_it_says_it_is_not_sure_so_the_phrase_is_asked_about(self):
        fixed = correction.correct("nots")
        self.assertFalse(fixed.sure)

    def test_a_phrase_it_can_decide_is_sure(self):
        self.assertTrue(correction.correct("open exel").sure)


class ThePhraseIsDoubtfulWhenTheWordIsTests(unittest.TestCase):
    def wav(self):
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(16000)
            handle.writeframes(b"\x00\x00" * 1600)
        return buffer.getvalue()

    def test_an_undecided_word_makes_the_whole_phrase_a_question(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch.object(hearing, "local_ready", return_value=(True, "")), \
                    mock.patch.object(hearing, "record_phrase",
                                      return_value=(self.wav(), 50, "")), \
                    mock.patch.object(hearing, "transcribe_local",
                                      return_value=hearing.Hearing(
                                          text="timr", confidence=0.95,
                                          engine=hearing.ENGINE_LOCAL)):
                heard = hearing.hear(context.config)
        self.assertTrue(heard.ok)
        self.assertTrue(heard.uncertain)
        self.assertTrue(heard.unsure, "the phrase must be read back and asked about")

    def test_a_word_it_can_decide_is_repaired_and_the_phrase_is_not_doubted(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch.object(hearing, "local_ready", return_value=(True, "")), \
                    mock.patch.object(hearing, "record_phrase",
                                      return_value=(self.wav(), 50, "")), \
                    mock.patch.object(hearing, "transcribe_local",
                                      return_value=hearing.Hearing(
                                          text="open exel", confidence=0.95,
                                          engine=hearing.ENGINE_LOCAL)):
                heard = hearing.hear(context.config)
        self.assertEqual(heard.text, "open Excel")
        self.assertFalse(heard.unsure)
        self.assertIn("Excel", heard.announcement)


class TheKnownListTests(unittest.TestCase):
    def test_every_command_word_is_in_the_list(self):
        words = correction.command_words()
        for name in ("open", "timers", "weather", "battery", "names"):
            self.assertIn(name, words)

    def test_the_list_is_read_once_and_kept(self):
        first = correction.command_words()
        self.assertIs(first is correction.command_words(), False)
        self.assertEqual(first, correction.command_words())
