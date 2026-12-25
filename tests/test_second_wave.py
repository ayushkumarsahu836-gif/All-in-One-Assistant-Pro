"""The second wave: what is in front, read the window, screenshots, clipboard, type and enter."""
import tempfile
import unittest
from unittest import mock

from assistant.cli import dispatch
from assistant.commands import load_all
from tests.helpers import make_context


def run(name, args=()):
    load_all()
    with tempfile.TemporaryDirectory() as tmp:
        context = make_context(tmp)[0]
        with mock.patch("assistant.winutil.is_windows", return_value=True):
            return dispatch(name, list(args), context)


class WhatIsInFrontTests(unittest.TestCase):
    def test_it_names_the_window_that_has_focus(self):
        with mock.patch("assistant.uia.foreground_title", return_value="Untitled - Notepad"):
            result = run("front")
        self.assertTrue(result.ok, result.text)
        self.assertIn("Untitled - Notepad", result.text)

    def test_a_title_it_cannot_read_is_said_plainly(self):
        with mock.patch("assistant.uia.foreground_title", return_value=""):
            result = run("front")
        self.assertTrue(result.ok)
        self.assertIn("could not read", result.text)


class ReadTheWindowTests(unittest.TestCase):
    def test_it_reads_the_title_and_what_is_on_the_window(self):
        with mock.patch("assistant.uia.read_window",
                        return_value=("Notes", ["button Save", "text field Title"], "")):
            result = run("readwindow")
        self.assertTrue(result.ok, result.text)
        self.assertIn("Notes", result.text)
        self.assertIn("button Save", result.text)
        self.assertIn("text field Title", result.text)

    def test_an_empty_window_says_so_rather_than_nothing(self):
        with mock.patch("assistant.uia.read_window", return_value=("Calculator", [], "")):
            result = run("readwindow")
        self.assertTrue(result.ok)
        self.assertIn("Calculator", result.text)
        self.assertIn("nothing else", result.text)

    def test_a_window_that_cannot_be_read_is_a_failure_with_the_reason(self):
        with mock.patch("assistant.uia.read_window",
                        return_value=("", [], "The window could not be read. Access is denied.")):
            result = run("readwindow")
        self.assertFalse(result.ok)
        self.assertIn("denied", result.text)


class ScreenshotTests(unittest.TestCase):
    def test_a_screenshot_says_where_the_picture_is(self):
        where = "/home/someone/Pictures/Assistant screenshots/screen 2026-12-25 17-00-00.png"
        with mock.patch("assistant.uia.screenshot", return_value=where) as shot:
            result = run("screenshot")
        self.assertTrue(result.ok, result.text)
        self.assertIn(where, result.text)
        self.assertTrue(shot.call_args[1]["whole_screen"])

    def test_the_window_in_front_can_be_photographed_on_its_own(self):
        with mock.patch("assistant.uia.screenshot", return_value="/tmp/window.png") as shot:
            run("screenshot", ["window"])
        self.assertFalse(shot.call_args[1]["whole_screen"])


class ClipboardTests(unittest.TestCase):
    def test_it_reads_what_was_last_copied(self):
        with mock.patch("assistant.winutil.read_clipboard", return_value=(True, "  the words\n")):
            result = run("clipboard")
        self.assertTrue(result.ok, result.text)
        self.assertIn("the words", result.text)

    def test_an_empty_clipboard_is_said_rather_than_read_out_empty(self):
        with mock.patch("assistant.winutil.read_clipboard", return_value=(True, "")):
            result = run("clipboard")
        self.assertTrue(result.ok)
        self.assertIn("empty", result.text)

    def test_a_clipboard_that_cannot_be_read_is_a_failure(self):
        with mock.patch("assistant.winutil.read_clipboard",
                        return_value=(False, "the clipboard could not be read")):
            result = run("clipboard")
        self.assertFalse(result.ok)
        self.assertIn("could not read", result.text)


class TypeAndEnterTests(unittest.TestCase):
    def test_it_goes_through_the_same_switch_as_typing(self):
        # Typing into other windows is off by default, and the one-step version
        # must not be a way round that.
        result = run("typein", ["hello"])
        self.assertFalse(result.ok)
        self.assertIn("allow_typing", result.text)

    def test_with_typing_on_it_presses_enter_through_the_line_break_gate(self):
        load_all()
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            context.config.set("allow_typing", True)
            asked = []
            context.typed_confirm = lambda word, question: asked.append(word) or False
            with mock.patch("assistant.winutil.is_windows", return_value=True), \
                 mock.patch("assistant.winutil.have_module", return_value=True):
                result = dispatch("typein", ["hello"], context)
        self.assertTrue(result.ok, result.text)
        self.assertEqual(asked, ["SEND"], "pressing Enter after typing can send a message")
        self.assertIn("Cancelled", result.text)


if __name__ == "__main__":
    unittest.main()
