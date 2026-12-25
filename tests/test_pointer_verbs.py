"""The click verbs Voice Access has and we were missing, and the gate in front of them.

A blind user opens an item by double clicking it and reaches a menu by right
clicking it, so these are not decoration. The gate checks the name of the thing
being acted on, not the verb, which is the point of these tests: a double click
on something called Delete must ask exactly as a single click does.
"""
import tempfile
import unittest
from unittest import mock

from assistant import gate, uia, voiceaccess
from assistant.cli import dispatch, run_line
from assistant.commands import load_all
from tests.helpers import make_context

load_all()


class PhraseTests(unittest.TestCase):
    def setUp(self):
        voiceaccess.forget()

    def test_a_double_click_by_number_and_by_name(self):
        cases = {
            "double click 4": ("doubleclick", ("4",)),
            "doubleclick 4": ("doubleclick", ("4",)),
            "double-click 3": ("doubleclick", ("3",)),
            "double click save": ("doubleclick", ("save",)),
            "double click the search field": ("doubleclick", ("search field",)),
        }
        for phrase, (command, args) in cases.items():
            plan = voiceaccess.resolve(phrase)
            self.assertIsNotNone(plan, phrase)
            self.assertEqual(plan.command, command, phrase)
            self.assertEqual(plan.args, args, phrase)

    def test_a_right_click_by_number_and_by_name(self):
        cases = {
            "right click 2": ("rightclick", ("2",)),
            "right-click 2": ("rightclick", ("2",)),
            "right click the file name": ("rightclick", ("file name",)),
            "right click on the folder": ("rightclick", ("folder",)),
        }
        for phrase, (command, args) in cases.items():
            plan = voiceaccess.resolve(phrase)
            self.assertIsNotNone(plan, phrase)
            self.assertEqual(plan.command, command, phrase)
            self.assertEqual(plan.args, args, phrase)

    def test_select_was_already_a_click_and_still_is(self):
        plan = voiceaccess.resolve("select 3")
        self.assertEqual(plan.command, "click")
        self.assertEqual(plan.args, ("3",))

    def test_press_with_a_number_still_clicks_it(self):
        """It did before these changes, and a person's habits do not move."""
        plan = voiceaccess.resolve("press 3")
        self.assertEqual(plan.command, "click")
        self.assertEqual(plan.args, ("3",))

    def test_insert_puts_words_in_the_field_like_type_does(self):
        plan = voiceaccess.resolve("insert hello there")
        self.assertEqual(plan.command, "type")
        self.assertEqual(plan.args, ("hello there",))

    def test_the_wheel_goes_sideways_too(self):
        self.assertEqual(voiceaccess.resolve("scroll left").args, ("left", "3"))
        self.assertEqual(voiceaccess.resolve("scroll right twice").args, ("right", "2"))
        self.assertEqual(voiceaccess.resolve("scroll down").args, ("down", "3"))

    def test_a_sentence_is_still_left_to_the_model(self):
        for phrase in ("double check the spelling", "right now is fine",
                       "select the best option for me"):
            plan = voiceaccess.resolve(phrase)
            self.assertTrue(plan is None or plan.command not in ("doubleclick", "rightclick"),
                            phrase)


class GateTests(unittest.TestCase):
    """The gate checks the name, so every click verb passes through it."""

    def test_a_double_click_on_delete_asks_for_the_word(self):
        verdict = gate.check("doubleclick", ["Delete"])
        self.assertEqual(verdict.decision, "ask")
        self.assertEqual(verdict.word, "DELETE")

    def test_a_right_click_on_send_asks(self):
        self.assertEqual(gate.check("rightclick", ["Send"]).decision, "ask")

    def test_a_double_click_by_number_is_checked_against_the_name_he_heard(self):
        with mock.patch.object(uia, "name_of", return_value="Delete all"):
            self.assertEqual(gate.check("doubleclick", ["4"]).decision, "ask")
        with mock.patch.object(uia, "name_of", return_value="Open"):
            self.assertEqual(gate.check("doubleclick", ["4"]).decision, "allow")

    def test_an_ordinary_double_or_right_click_does_not_ask_at_the_gate(self):
        for command in ("doubleclick", "rightclick"):
            for name in ("Save", "Next", "Open", "Cancel"):
                self.assertEqual(gate.check(command, [name]).decision, "allow", (command, name))

    def test_the_gate_still_fires_through_the_whole_command_loop(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, scripted = make_context(tmp, answers=["yes"])
            result = run_line("double click Delete", context)
            self.assertFalse(result.ok)
            self.assertIn("Cancelled", result.text)
            self.assertEqual(len(scripted.prompts), 1)
            self.assertIn("DELETE", scripted.prompts[0])


class CommandTests(unittest.TestCase):
    """What each command actually asks the screen layer for."""

    def test_a_double_click_asks_twice_at_the_control(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, scripted = make_context(tmp, answers=["yes"])
            with mock.patch("assistant.commands.voiceaccess_cmd._needs_windows",
                            return_value=None), \
                    mock.patch("assistant.uia.click_number",
                               return_value="Double-clicked Open.") as clicked:
                result = dispatch("doubleclick", ["4"], context)
        self.assertTrue(result.ok, result.text)
        self.assertEqual(clicked.call_args[1].get("count"), 2)
        self.assertIn("Double-clicked", result.text)
        self.assertEqual(len(scripted.prompts), 1)

    def test_a_right_click_uses_the_right_button_and_says_it_opens_a_menu(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, scripted = make_context(tmp, answers=["yes"])
            with mock.patch("assistant.commands.voiceaccess_cmd._needs_windows",
                            return_value=None), \
                    mock.patch("assistant.uia.click_name",
                               return_value="Right-clicked report.txt.") as clicked:
                result = dispatch("rightclick", ["report.txt"], context)
        self.assertTrue(result.ok, result.text)
        self.assertEqual(clicked.call_args[1].get("button"), "right")
        self.assertIn("menu", scripted.prompts[0])

    def test_a_single_click_is_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["yes"])
            with mock.patch("assistant.commands.voiceaccess_cmd._needs_windows",
                            return_value=None), \
                    mock.patch("assistant.uia.click_name",
                               return_value="Clicked Save.") as clicked:
                result = dispatch("click", ["Save"], context)
        self.assertTrue(result.ok, result.text)
        self.assertEqual(clicked.call_args[1].get("button"), "left")
        self.assertEqual(clicked.call_args[1].get("count"), 1)

    def test_scroll_left_reaches_the_screen_layer(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch("assistant.commands.voiceaccess_cmd._needs_windows",
                            return_value=None), \
                    mock.patch("assistant.uia.scroll",
                               return_value="Scrolled left.") as scrolled:
                result = dispatch("scroll", ["left"], context)
        self.assertTrue(result.ok, result.text)
        self.assertEqual(scrolled.call_args[0][0], "left")

    def test_a_direction_that_is_not_a_direction_is_refused_in_words(self):
        with mock.patch.object(uia, "_needs_windows", return_value=None):
            said = uia.scroll("sideways").lower()
        self.assertIn("scroll up", said)
        self.assertIn("scroll left", said)


class VerbTests(unittest.TestCase):
    def test_the_message_names_what_was_done(self):
        self.assertEqual(uia.click_verb(), "Clicked")
        self.assertEqual(uia.click_verb(count=2), "Double-clicked")
        self.assertEqual(uia.click_verb(button="right"), "Right-clicked")


if __name__ == "__main__":
    unittest.main()
