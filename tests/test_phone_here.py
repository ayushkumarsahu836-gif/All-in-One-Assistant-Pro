"""The phone's own place, and the check a dictated line passes before it runs.

He is in Baripada, Mayurbhanj. The weather used to be asked with no place at all,
so the service guessed from the network address and answered about Bhubaneswar -
a confident answer about a town he is not in, which is the whole complaint. So the
phone finds a fix, names the district, and the answer says which place it used; and
when there is no fix the reason is said plainly instead.

The other half is the announcement trim: a dictated line is checked before it is
run, so a transcript that reaches nothing is not run at all.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

BRIDGE_DIR = Path(__file__).resolve().parent.parent / "android" / "app" / "src" / "main" / "python"
if str(BRIDGE_DIR) not in sys.path:
    sys.path.insert(0, str(BRIDGE_DIR))

import androidbridge  # noqa: E402  (after the path is set)

BARIPADA = {"lat": 21.94, "lon": 86.72, "label": "Baripada, Mayurbhanj", "source": "fix"}


class PhonePlaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="phone-here-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.before = dict(os.environ)
        self.addCleanup(self.restore)
        androidbridge.start(self.tmp)

    def restore(self):
        for key in ("HOME", "XDG_CONFIG_HOME", "APPDATA", "ALLINONE_PLATFORM"):
            if key in self.before:
                os.environ[key] = self.before[key]
            else:
                os.environ.pop(key, None)

    def test_a_fix_is_remembered_with_its_name(self):
        saved = json.loads(androidbridge.set_here(json.dumps(BARIPADA)))
        self.assertEqual(saved["source"], "fix")
        self.assertEqual(saved["label"], "Baripada, Mayurbhanj")

    def test_the_weather_is_asked_about_the_phone_itself(self):
        androidbridge.set_here(json.dumps(BARIPADA))
        line, said = androidbridge._weather_with_place("weather")
        self.assertEqual(line, "weather 21.94,86.72")
        self.assertEqual(said, "Using your location: Baripada, Mayurbhanj.")
        line, said = androidbridge._weather_with_place("weather in Delhi")
        self.assertEqual(line, "weather in Delhi")
        self.assertEqual(said, "")

    def test_a_place_it_cannot_read_is_never_swapped_for_the_phone(self):
        androidbridge.set_here(json.dumps(BARIPADA))
        line, said = androidbridge._weather_with_place("weather Delhi")
        self.assertEqual(line, "weather Delhi")
        self.assertIn("could not tell which place", said)

    def test_the_answer_says_which_place_it_used(self):
        androidbridge.set_here(json.dumps(BARIPADA))
        self.assertEqual(androidbridge._here_sentence(androidbridge._state["here"]),
                         "Using your location: Baripada, Mayurbhanj.")

    def test_a_refusal_is_said_plainly_and_never_guesses(self):
        androidbridge.set_here(json.dumps({"source": "denied"}))
        sentence = androidbridge._here_sentence(androidbridge._state["here"])
        self.assertIn("cannot get your location", sentence)
        self.assertIn("network suggests", sentence)
        # With no fix the weather is left as it was, so the fallback is named.
        line, said = androidbridge._weather_with_place("weather")
        self.assertEqual(line, "weather")
        self.assertIn("cannot get your location", said)

    def test_location_switched_off_says_that_instead(self):
        androidbridge.set_here(json.dumps({"source": "off"}))
        sentence = androidbridge._here_sentence(androidbridge._state["here"])
        self.assertIn("switched off", sentence)

    def test_a_slow_fix_says_it_fell_back(self):
        androidbridge.set_here(json.dumps({"source": "timeout"}))
        sentence = androidbridge._here_sentence(androidbridge._state["here"])
        self.assertIn("could not get a location fix", sentence)

    def test_a_fix_without_a_name_still_says_where_it_came_from(self):
        androidbridge.set_here(json.dumps({"lat": 1.0, "lon": 2.0, "source": "fix"}))
        self.assertEqual(androidbridge._here_sentence(androidbridge._state["here"]),
                         "Using the place your phone reported.")


class CheckLineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="phone-check-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.before = dict(os.environ)
        self.addCleanup(self.restore)
        androidbridge.start(self.tmp)

    def restore(self):
        for key in ("HOME", "XDG_CONFIG_HOME", "APPDATA", "ALLINONE_PLATFORM"):
            if key in self.before:
                os.environ[key] = self.before[key]
            else:
                os.environ.pop(key, None)

    def test_a_known_phrase_maps_to_its_command(self):
        answer = json.loads(androidbridge.check_line("time"))
        self.assertTrue(answer["maps"])
        self.assertEqual(answer["command"], "time")

    def test_nonsense_maps_to_nothing_without_a_model(self):
        with mock.patch("assistant.ai.ask", side_effect=RuntimeError("no key")):
            answer = json.loads(androidbridge.check_line("please tell me what hour it is now"))
        self.assertFalse(answer["maps"])

    def test_the_model_can_map_a_sentence_in_another_language(self):
        # A sentence the phrases do not know, so the model is the only way in.
        with mock.patch("assistant.ai.ask",
                        return_value='{"command": "time", "arguments": []}'):
            answer = json.loads(androidbridge.check_line("please tell me what hour it is now"))
        self.assertTrue(answer["maps"])
        self.assertEqual(answer["command"], "time")
        self.assertEqual(answer["line"], "time")

    def test_a_phrase_it_already_knows_is_checked_without_the_model(self):
        with mock.patch("assistant.ai.ask",
                        side_effect=AssertionError("the model was asked")):
            answer = json.loads(androidbridge.check_line("abhi kitna samay hua"))
        self.assertTrue(answer["maps"])
        self.assertEqual(answer["command"], "time")
        self.assertEqual(answer["line"], "abhi kitna samay hua")

    def test_the_check_never_names_a_command_that_does_not_exist(self):
        with mock.patch("assistant.ai.ask", return_value='{"command": "launch_missiles"}'):
            answer = json.loads(androidbridge.check_line("do something odd"))
        self.assertFalse(answer["maps"])
        self.assertEqual(answer["command"], "")


if __name__ == "__main__":
    unittest.main()
