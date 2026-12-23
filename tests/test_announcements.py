"""The two spoken lines name the action, not just that work is happening."""
import tempfile
import unittest
from unittest import mock

from assistant import style
from assistant.cli import run_line
from tests.helpers import make_context


def said_for(line, gender=""):
    with tempfile.TemporaryDirectory() as tmp:
        context = make_context(tmp)[0]
        if gender:
            context.config.set("assistant_gender", gender)
        said = []
        context.speaker.say = lambda text: said.append(text)
        result = run_line(line, context)
    return said, result


class TheWordsForTheWorkTests(unittest.TestCase):
    def test_opening_a_program_is_named_in_both_lines(self):
        self.assertEqual(style.action_for("app", "notepad"), "opening Notepad")
        self.assertEqual(style.finished_for("app", "notepad"), "Notepad is open")

    def test_open_names_the_program_the_same_way_app_does(self):
        self.assertEqual(style.action_for("open", "notepad"), "opening Notepad")
        self.assertEqual(style.finished_for("open", "notepad"), "Notepad is open")

    def test_a_program_is_called_by_its_own_label(self):
        self.assertEqual(style.action_for("app", "taskmanager"), "opening Task Manager")

    def test_work_with_no_name_of_its_own_keeps_the_plain_line(self):
        self.assertEqual(style.action_for("zzzz", ""), "")
        self.assertEqual(style.doing(_config(), ""), "OK sir, I am doing this work.")

    def test_the_named_line_carries_his_title(self):
        self.assertEqual(style.doing(_config(), "opening Notepad"), "OK sir, opening Notepad.")
        self.assertEqual(style.doing(_config(female=True), "opening Notepad"),
                         "OK ma'am, opening Notepad.")


def _config(female=False):
    from assistant.config import Config

    config = Config.load("")
    config.set("assistant_gender", "female" if female else "male")
    return config


class TheSpokenPairTests(unittest.TestCase):
    def test_app_names_the_program_before_and_after(self):
        with mock.patch("assistant.commands.apps.open_app",
                        return_value=(True, "Opening Notepad.")):
            said, result = said_for("app notepad")
        self.assertEqual(said, ["OK sir, opening Notepad.", "Notepad is open, sir."])
        self.assertEqual(result.speak, "", "the same words would have been said twice")

    def test_open_names_the_program_the_same_way(self):
        with mock.patch("assistant.commands.apps.open_app",
                        return_value=(True, "Opening Notepad.")):
            said, result = said_for("open notepad")
        self.assertEqual(said, ["OK sir, opening Notepad.", "Notepad is open, sir."])
        self.assertEqual(result.speak, "")

    def test_a_failed_open_still_says_what_it_could_not_do(self):
        with mock.patch("assistant.commands.apps.open_app",
                        return_value=(False, "Could not open Notepad.")):
            said, result = said_for("app notepad")
        self.assertEqual(said, ["OK sir, opening Notepad."])
        self.assertIn("Could not open", result.spoken)

    def test_update_says_what_it_is_checking(self):
        with mock.patch("assistant.commands.core.cmd_update") as updater:
            updater.return_value = type("R", (), {"text": "A newer version is available.",
                                                 "spoken": "A newer version is available.",
                                                 "ok": True, "exit_requested": False,
                                                 "echo": False})()
            said, _result = said_for("update")
        self.assertEqual(said[0], "OK sir, checking for updates.")
        self.assertIn("The update check is done, sir.", said)

    def test_the_voice_is_never_given_two_lines_of_the_same_thing(self):
        with mock.patch("assistant.commands.apps.open_app",
                        return_value=(True, "Opening Notepad.")):
            said, result = said_for("app notepad", gender="female")
        self.assertEqual(said, ["OK ma'am, opening Notepad.", "Notepad is open, ma'am."])


if __name__ == "__main__":
    unittest.main()
