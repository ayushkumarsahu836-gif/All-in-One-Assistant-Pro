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


class WorldTimeWithoutADatabaseTests(unittest.TestCase):
    """Windows Python ships no timezone database, and that must not silence it."""

    def moment(self, month, day=15, hour=12):
        import datetime
        return datetime.datetime(2026, month, day, hour, tzinfo=datetime.timezone.utc)

    def test_every_city_it_offers_has_a_clock_in_the_table(self):
        from assistant.commands import everyday_cmd
        allowed = set(everyday_cmd.NO_CLOCK_WITHOUT_DATABASE)
        missing = sorted({zone for zone in everyday_cmd.CITIES.values()
                          if zone not in everyday_cmd.ZONE_CLOCKS and zone not in allowed})
        self.assertEqual(missing, [], "these cities would fail on Windows: " + ", ".join(missing))

    def test_the_table_agrees_with_the_timezone_database_every_hour(self):
        import datetime
        from assistant.commands import everyday_cmd
        try:
            from zoneinfo import ZoneInfo
            ZoneInfo("Europe/London")
        except Exception:
            self.skipTest("this machine has no timezone database to check against")
        wrong = []
        for zone in everyday_cmd.ZONE_CLOCKS:
            if zone == "UTC":
                continue
            tz = ZoneInfo(zone)
            start = datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc)
            real = {}
            for hour in range(0, 366 * 24):
                moment = start + datetime.timedelta(hours=hour)
                real[hour] = int(moment.astimezone(tz).utcoffset().total_seconds() // 60)
            for hour, minutes in real.items():
                # The hour a clock changes is left out: two copies of the world's
                # time zone list can disagree by an instant about when the change
                # happens, and an hour at the changeover is not what he asks about.
                around = (real.get(hour - 1), real.get(hour + 1))
                if any(other is not None and other != minutes for other in around):
                    continue
                moment = start + datetime.timedelta(hours=hour)
                ours = everyday_cmd._fallback_offset(zone, moment)
                if ours != minutes:
                    # A place whose clock the law changed recently can be an hour
                    # apart from an older copy of the world's list. That is the
                    # only difference this check lets through, and it is named.
                    if zone in everyday_cmd.RECENTLY_CHANGED and abs(ours - minutes) == 60:
                        continue
                    wrong.append(zone + " at " + moment.isoformat())
                    break
        self.assertEqual(wrong, [], "the table is wrong here: " + ", ".join(wrong))

    def test_the_summer_and_winter_clocks_are_both_right(self):
        from assistant.commands import everyday_cmd as clock
        self.assertEqual(clock._fallback_offset("Europe/London", self.moment(1)), 0)
        self.assertEqual(clock._fallback_offset("Europe/London", self.moment(7)), 60)
        self.assertEqual(clock._fallback_offset("America/New_York", self.moment(1)), -300)
        self.assertEqual(clock._fallback_offset("America/New_York", self.moment(7)), -240)
        self.assertEqual(clock._fallback_offset("Australia/Sydney", self.moment(1)), 660)
        self.assertEqual(clock._fallback_offset("Australia/Sydney", self.moment(7)), 600)
        self.assertEqual(clock._fallback_offset("Asia/Kolkata", self.moment(7)), 330)

    def test_the_answer_comes_from_the_table_when_there_is_no_database(self):
        import sys
        import types
        from unittest import mock
        from assistant.commands import everyday_cmd as clock

        fake = types.ModuleType("zoneinfo")

        def no_database(name):
            raise Exception("no timezone database on this machine")

        fake.ZoneInfo = no_database
        with mock.patch.dict(sys.modules, {"zoneinfo": fake}):
            self.assertEqual(clock._zone_offset("Europe/London", self.moment(7)), 60)
            with tempfile.TemporaryDirectory() as tmp:
                context = make_context(tmp)[0]
                result = dispatch("worldtime", ["london"], context)
        self.assertTrue(result.ok, result.text)
        self.assertIn("It is", result.text)
        self.assertIn("London", result.text)

    def test_a_city_with_no_clock_in_the_table_says_so_instead_of_guessing(self):
        from assistant.commands import everyday_cmd as clock
        self.assertIn("Africa/Casablanca", clock.NO_CLOCK_WITHOUT_DATABASE)
        self.assertIsNone(clock._fallback_offset("Africa/Casablanca", self.moment(7)))
