"""The features he asked for on 22 December: his name, and a gender for the voice."""
import tempfile
import unittest

from assistant import roles, speech
from assistant.cli import run_line, strip_name
from assistant.config import Config
from tests.helpers import make_context


class GenderSettingTests(unittest.TestCase):
    """A gender he chooses picks the voice, instead of leaving it to chance."""

    VOICES = ["Microsoft David", "Microsoft Zira", "Google UK English Male", "Samantha"]

    def test_a_female_choice_picks_a_female_voice(self):
        self.assertEqual(speech.voice_for_gender(self.VOICES, "female"), "Microsoft Zira")

    def test_a_male_choice_picks_a_male_voice(self):
        self.assertEqual(speech.voice_for_gender(self.VOICES, "male"), "Microsoft David")

    def test_neutral_and_empty_leave_the_choice_alone(self):
        self.assertEqual(speech.voice_for_gender(self.VOICES, "neutral"), "")
        self.assertEqual(speech.voice_for_gender(self.VOICES, ""), "")

    def test_a_voice_is_never_invented(self):
        self.assertEqual(speech.voice_for_gender([], "female"), "")
        self.assertEqual(speech.voice_for_gender(["Voice One"], "male"), "")

    def test_the_setting_exists_and_only_takes_known_answers(self):
        self.assertIn("assistant_gender", Config.load("/tmp/does-not-exist.json").keys())
        self.assertIn("female", speech.GENDERS)
        self.assertIn("male", speech.GENDERS)
        self.assertIn("neutral", speech.GENDERS)


class AnswersToItsNameTests(unittest.TestCase):
    """He can call it by the name he gives it."""

    def test_the_name_at_the_front_is_understood(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            context.config.set("assistant_name", "Jarvis")
            self.assertEqual(strip_name("Jarvis, time", context), "time")
            self.assertEqual(strip_name("Jarvis time", context), "time")

    def test_the_command_still_runs_when_it_is_named_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            context.config.set("assistant_name", "Jarvis")
            result = run_line("Jarvis, time", context)
        self.assertTrue(result.text)

    def test_a_line_without_the_name_is_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            context.config.set("assistant_name", "Jarvis")
            self.assertEqual(strip_name("time", context), "time")

    def test_the_name_alone_is_not_swallowed_into_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            context.config.set("assistant_name", "Jarvis")
            self.assertEqual(strip_name("Jarvis", context), "Jarvis")

    def test_the_name_he_gave_it_is_the_one_used(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            self.assertEqual(roles.name_of(context.config), roles.DEFAULT_NAME)
            context.config.set("assistant_name", "Mitra")
            self.assertEqual(roles.name_of(context.config), "Mitra")


if __name__ == "__main__":
    unittest.main()
