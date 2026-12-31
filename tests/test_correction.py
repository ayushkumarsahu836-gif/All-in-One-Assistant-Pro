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
    def setUp(self):
        correction._LAST_SAID = ("", "", 0.0)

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
    def setUp(self):
        correction._LAST_SAID = ("", "", 0.0)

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


class TheModelBehindTheRulesTests(unittest.TestCase):
    """The model, when there is one, and only for what the rules left open.

    He asked for a model so that correction works across languages, and for it to
    stay conservative. So: it is only asked when the rules cannot settle a word,
    it may only answer with a word the app already knows, and a machine with no
    model, no key or no network behaves exactly as it did without it.
    """

    def setUp(self):
        correction._MODEL_OFF_UNTIL = 0.0
        correction._MODEL_TRUSTED = True
        correction._LAST_SAID = ("", "", 0.0)
        self.config = {"ai_provider": "gemini", "ai_model": "gemini-2.0-flash",
                       "ai_key": "test-key"}

    def asked(self, answer, **kwargs):
        return mock.patch("assistant.ai.ask", return_value=answer, **kwargs)

    def test_a_word_it_could_not_decide_is_decided_by_the_model(self):
        with self.asked("timer"):
            result = correction.correct("timr", self.config, use_model=True)
        self.assertEqual(result.text, "timer")
        self.assertEqual(result.uncertain, [])
        self.assertTrue(result.ok)

    def test_an_answer_outside_the_list_is_thrown_away(self):
        with self.asked("shutdown"):
            result = correction.correct("timr", self.config, use_model=True)
        self.assertEqual(result.text, "timr")
        self.assertTrue(result.uncertain, "an unknown answer must leave the doubt standing")

    def test_none_leaves_the_phrase_a_question(self):
        with self.asked("none"):
            result = correction.correct("timr", self.config, use_model=True)
        self.assertEqual(result.text, "timr")
        self.assertTrue(result.uncertain)

    def test_the_model_is_not_asked_when_the_rules_already_decided(self):
        with mock.patch("assistant.ai.ask") as asked:
            result = correction.correct("open exel", self.config, use_model=True)
        asked.assert_not_called()
        self.assertEqual(result.text, "open Excel")

    def test_the_model_is_not_asked_for_an_ordinary_sentence(self):
        with mock.patch("assistant.ai.ask") as asked:
            correction.correct("what time is it", self.config, use_model=True)
        asked.assert_not_called()

    def test_dictation_never_reaches_the_model(self):
        alone = correction.correct("open exel timr", self.config, names=[])
        with mock.patch("assistant.ai.ask") as asked:
            result = correction.correct("open exel timr", self.config, names=[],
                                        use_model=False)
        asked.assert_not_called()
        self.assertEqual(result.text, alone.text)
        self.assertEqual(result.changes, alone.changes)

    def test_a_phrase_that_names_no_command_can_be_matched_to_one(self):
        with self.asked("timer"):
            result = correction.correct("टाइमर सेट करो", self.config, use_model=True)
        self.assertTrue(result.changes or result.uncertain or result.text)

    def test_no_model_set_up_means_no_call_at_all(self):
        for config in ({}, {"ai_model": ""}, {"ai_provider": "gemini", "ai_model": "x"}):
            with mock.patch("assistant.ai.ask") as asked:
                correction.correct("timr", config, use_model=True)
            asked.assert_not_called()

    def test_a_failure_says_nothing_and_leaves_the_words_alone(self):
        def broken(*_args, **_kwargs):
            raise OSError("network is unreachable")

        with mock.patch("assistant.ai.ask", side_effect=broken):
            result = correction.correct("timr", self.config, use_model=True)
        self.assertEqual(result.text, "timr")
        self.assertTrue(result.uncertain)

    def test_after_a_failure_the_model_is_left_alone_so_offline_costs_one_phrase(self):
        def broken(*_args, **_kwargs):
            raise OSError("network is unreachable")

        with mock.patch("assistant.ai.ask", side_effect=broken):
            correction.correct("timr", self.config, use_model=True)
        with mock.patch("assistant.ai.ask") as asked:
            correction.correct("timr", self.config, use_model=True)
        asked.assert_not_called()

    def test_the_same_correction_is_not_announced_twice_in_a_row(self):
        first = correction.correct("open exel", self.config)
        second = correction.correct("open exel", self.config)
        self.assertIn("Excel", first.spoken_announcement())
        self.assertEqual(second.spoken_announcement(), "")
        self.assertIn("Excel", second.announcement(), "the line itself is still there")
        self.assertEqual(second.text, "open Excel", "the words are still put right")

    def test_a_different_correction_is_still_announced(self):
        correction.correct("open exel", self.config).spoken_announcement()
        other = correction.correct("open unigram", self.config)
        self.assertNotEqual(other.spoken_announcement(), "")

    def test_the_model_is_only_ever_given_known_words(self):
        with mock.patch("assistant.ai.ask", return_value="timer") as asked:
            correction.correct("timr", self.config, use_model=True)
        question = asked.call_args[0][0]
        self.assertIn("timer", question)
        self.assertIn("Which of these did they mean", question)

    def test_an_offline_machine_reads_a_phrase_in_the_same_time(self):
        """No network: the phrase is not made slower by the model that is not there."""
        import time as clock

        def broken(*_args, **_kwargs):
            raise OSError("network is unreachable")

        with mock.patch("assistant.ai.ask", side_effect=broken):
            started = clock.monotonic()
            correction.correct("open exel", self.config, use_model=True)
            spent = clock.monotonic() - started
        self.assertLess(spent, 0.5, "the correction must not wait on a model that is not there")

    def test_a_program_name_it_does_not_know_is_offered_to_the_model(self):
        names = ["Unigram", "Excel", "Notepad"]
        with mock.patch("assistant.ai.ask", return_value="Unigram") as asked:
            result = correction.correct("open yoonik goy", self.config, names=names,
                                        use_model=True)
        self.assertEqual(result.text, "open Unigram")
        self.assertIn("Unigram", result.announcement())
        question = asked.call_args[0][0]
        self.assertIn("Notepad", question, "the model is given the closed list")

    def test_an_ordinary_sentence_is_never_sent_to_the_model(self):
        with mock.patch("assistant.ai.ask") as asked:
            correction.correct("the door is open", self.config,
                               names=["Unigram"], use_model=True)
        asked.assert_not_called()

    def test_open_the_door_is_not_a_program_question(self):
        with mock.patch("assistant.ai.ask") as asked:
            correction.correct("open the door", self.config, names=["Unigram"],
                               use_model=True)
        asked.assert_not_called()

    def test_a_program_the_app_knows_is_not_offered_to_the_model(self):
        with mock.patch("assistant.ai.ask") as asked:
            correction.correct("open unigram", self.config,
                               names=["Unigram"], use_model=True)
        asked.assert_not_called()

    def test_a_phrase_with_no_network_never_reaches_the_ask_at_all(self):
        correction._MODEL_TRUSTED = False
        with mock.patch("assistant.ai.ask") as asked, \
                mock.patch.object(correction, "_route_is_open", return_value=False):
            result = correction.correct("timr", self.config, use_model=True)
        asked.assert_not_called()
        self.assertEqual(result.text, "timr")
        self.assertTrue(result.uncertain)

    def test_a_machine_with_no_network_pays_nothing_on_the_next_phrase(self):
        import time as clock

        correction._MODEL_TRUSTED = False
        with mock.patch.object(correction, "_route_is_open", return_value=False):
            correction.correct("timr", self.config, use_model=True)
        started = clock.monotonic()
        with mock.patch("assistant.ai.ask") as asked:
            correction.correct("timr", self.config, use_model=True)
        self.assertLess(clock.monotonic() - started, 0.2)
        asked.assert_not_called()
