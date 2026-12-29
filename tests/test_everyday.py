"""The everyday commands: the gaps he said were missing, held by tests."""
import tempfile
import unittest

from assistant import ai, nlu, roles
from assistant.cli import dispatch
from assistant.commands import load_all
from assistant.registry import registry
from tests.helpers import make_context

load_all()


class SpellTests(unittest.TestCase):
    def run_it(self, words):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            return dispatch("spell", words, context)

    def test_a_word_is_said_letter_by_letter(self):
        result = self.run_it(["cat"])
        self.assertTrue(result.ok, result.text)
        self.assertIn("see, ay, tee", result.text)

    def test_a_word_he_cannot_see_is_spelled_the_way_it_sounds(self):
        # "necessary" is the word people ask about, and the letters have to be
        # the spoken names: a person listening cannot read "c".
        result = self.run_it(["necessary"])
        self.assertIn("en, ee, see, ee, ess, ess, ay, ar, why", result.text)

    def test_digits_and_symbols_are_named(self):
        result = self.run_it(["a1@b.com"])
        self.assertIn("ay, 1, at, bee, dot, see, oh, em", result.text)

    def test_nothing_to_spell_says_what_to_do(self):
        result = self.run_it([])
        self.assertFalse(result.ok)
        self.assertIn("spell necessary", result.text)


class ConvertTests(unittest.TestCase):
    def run_it(self, words):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            return dispatch("convert", words, context)

    def test_length(self):
        self.assertIn("6.213712", self.run_it(["10", "km", "to", "miles"]).text)

    def test_temperature_is_not_a_multiplication(self):
        self.assertIn("86", self.run_it(["30", "c", "to", "f"]).text)
        self.assertIn("0", self.run_it(["32", "f", "to", "c"]).text)

    def test_weight(self):
        self.assertIn("2.204623", self.run_it(["1", "kg", "to", "pounds"]).text)

    def test_two_different_kinds_are_refused_rather_than_guessed(self):
        result = self.run_it(["5", "kg", "to", "miles"])
        self.assertIn("different things", result.text)

    def test_a_unit_it_does_not_know_says_so_and_shows_the_shape(self):
        result = self.run_it(["5", "furlongs", "to", "km"])
        self.assertIn("I do not know furlongs", result.text)
        self.assertIn("convert 10 km to miles", result.text)


class UntilTests(unittest.TestCase):
    def run_it(self, words):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            return dispatch("until", words, context)

    def test_a_date_comes_back_as_days(self):
        result = self.run_it(["2099-01-01"])
        self.assertTrue(result.ok, result.text)
        self.assertIn("days until", result.text)

    def test_today_and_tomorrow_are_said_in_words(self):
        self.assertIn("today", self.run_it(["today"]).text)
        self.assertIn("Tomorrow", self.run_it(["tomorrow"]).text)

    def test_a_date_it_cannot_read_asks_for_one_it_can(self):
        result = self.run_it(["sometime"])
        self.assertFalse(result.ok)
        self.assertIn("until 23 january", result.text)


class WorldTimeTests(unittest.TestCase):
    def run_it(self, words):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            return dispatch("worldtime", words, context)

    def test_a_city_it_knows(self):
        result = self.run_it(["london"])
        self.assertTrue(result.ok, result.text)
        self.assertIn("It is", result.text)
        self.assertIn("London", result.text)

    def test_a_city_it_does_not_know_is_named_rather_than_guessed(self):
        result = self.run_it(["atlantis"])
        self.assertFalse(result.ok)
        self.assertIn("I do not know the time in atlantis", result.text)
        self.assertIn("london", result.text)


class RandomTests(unittest.TestCase):
    def run_it(self, words):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            return dispatch("random", words, context)

    def test_a_coin_is_one_of_two_answers(self):
        self.assertIn(self.run_it(["coin"]).text.strip("."), ("Heads", "Tails"))

    def test_a_die_is_between_one_and_six(self):
        for _ in range(20):
            self.assertIn(int(self.run_it(["dice"]).text.strip(".")), range(1, 7))

    def test_a_choice_comes_from_his_own_list(self):
        self.assertIn(self.run_it(["tea", "or", "coffee"]).text.strip("."),
                      ("tea", "coffee"))

    def test_one_thing_is_not_a_choice(self):
        result = self.run_it(["tea"])
        self.assertFalse(result.ok)
        self.assertIn("at least two", result.text)


class PercentTests(unittest.TestCase):
    def run_it(self, words):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            return dispatch("percent", words, context)

    def test_a_percentage_of_a_number(self):
        self.assertIn("360", self.run_it(["15", "of", "2400"]).text)

    def test_what_percentage_one_is_of_another(self):
        self.assertIn("75 percent", self.run_it(["45", "out", "of", "60"]).text)

    def test_it_asks_for_the_shape_when_it_has_no_numbers(self):
        self.assertIn("percent 15 of 2400", self.run_it([]).text)


class SpeechSpeedTests(unittest.TestCase):
    def test_slower_and_faster_move_the_rate_and_stay_in_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            self.assertEqual(int(context.config.get("speech_rate")), 0)
            self.assertIn("slower", dispatch("slower", [], context).text)
            self.assertEqual(int(context.config.get("speech_rate")), -1)
            self.assertIn("Back to the normal speed",
                          dispatch("faster", [], context).text)
            self.assertEqual(int(context.config.get("speech_rate")), 0)
            for _ in range(40):
                dispatch("faster", [], context)
            self.assertEqual(int(context.config.get("speech_rate")), 10, "ten is the top")
            self.assertIn("as fast as it goes", dispatch("faster", [], context).text)
            for _ in range(40):
                dispatch("slower", [], context)
            self.assertEqual(int(context.config.get("speech_rate")), -10, "minus ten is the bottom")


class SayingThemTests(unittest.TestCase):
    """Each one reaches its command from the words a person would say."""

    def test_the_phrases_he_would_say(self):
        for line, command in (("spell necessary", "spell"),
                              ("how do you spell committee", "spell"),
                              ("convert 10 km to miles", "convert"),
                              ("10 km to miles", "convert"),
                              ("how many days until 23 january", "until"),
                              ("what time is it in london", "worldtime"),
                              ("what is 15 percent of 2400", "percent"),
                              ("flip a coin", "random"),
                              ("roll a dice", "random"),
                              ("speak slower", "slower"),
                              ("speak faster", "faster")):
            found = nlu.interpret(line, registry)
            self.assertIsNotNone(found, line)
            self.assertEqual(found.command, command, line)


class TheNameItGoesByTests(unittest.TestCase):
    """He heard it call itself Jarvis. It was inventing a name, and now it is told."""

    def test_the_default_name_is_the_apps_own_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            self.assertEqual(roles.name_of(context.config), roles.DEFAULT_NAME)
            self.assertIn(roles.DEFAULT_NAME, ai.persona(context.config))

    def test_a_name_he_sets_is_the_name_it_says(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            context.config.set("assistant_name", "Mitra")
            self.assertIn("Mitra", ai.persona(context.config))
            self.assertNotIn("Jarvis", ai.persona(context.config))

    def test_the_model_is_told_never_to_invent_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            self.assertIn("Never invent", ai.persona(context.config))
