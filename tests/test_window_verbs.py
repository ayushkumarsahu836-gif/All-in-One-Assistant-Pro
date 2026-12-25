"""The window verbs, the triple click, the media keys and the keyboard.

Everything here drives Windows, so Windows is pretended and the PowerShell layer
is stubbed: what is checked is which action each word reaches, which is the part
that can be wrong without anybody seeing it.
"""
import tempfile
import unittest
from unittest import mock

from assistant.cli import resolve
from assistant.commands import load_all
from assistant.registry import parse_line
from tests.helpers import make_context


def run(line):
    """Run one spoken or typed line the way the command line does."""
    load_all()
    with tempfile.TemporaryDirectory() as tmp:
        context = make_context(tmp)[0]
        name, args, raw = parse_line(line)
        name, args = resolve(name, list(args), raw, context)
        from assistant.cli import dispatch

        with mock.patch("assistant.winutil.is_windows", return_value=True):
            return dispatch(name, args, context)


class WindowVerbTests(unittest.TestCase):
    """Snap, minimise, restore, the task view and the desktop, by name."""

    def test_snapping_uses_the_real_windows_key(self):
        # SendKeys' "win" is Control Escape, which is not the Windows key, so a
        # snap has to go through the Windows key itself.
        with mock.patch("assistant.uia.win_key", return_value="") as key:
            result = run("snap window left")
        self.assertTrue(result.ok, result.text)
        key.assert_called_once_with("left")

    def test_minimise_maximise_and_restore_are_the_menu_keys(self):
        for line, keys in (("minimise the window", "alt space n"),
                           ("maximise", "alt space x"),
                           ("restore the window", "alt space r")):
            with mock.patch("assistant.uia.press", return_value="Pressed.") as press:
                result = run(line)
            self.assertTrue(result.ok, line)
            press.assert_called_once_with(keys)

    def test_the_task_view_and_the_desktop_need_the_windows_key_too(self):
        with mock.patch("assistant.uia.win_key", return_value="") as key:
            run("task view")
        key.assert_called_once_with("tab")
        with mock.patch("assistant.uia.win_key", return_value="") as key:
            run("show desktop")
        key.assert_called_once_with("d")

    def test_switching_windows_is_alt_tab(self):
        with mock.patch("assistant.uia.press", return_value="Pressed.") as press:
            result = run("switch window")
        self.assertTrue(result.ok, result.text)
        press.assert_called_once_with("alt tab")

    def test_an_unknown_window_action_says_what_it_can_do(self):
        result = run("window sideways")
        self.assertFalse(result.ok)
        self.assertIn("snap left", result.text)

    def test_a_failure_from_windows_is_reported_and_not_hidden(self):
        with mock.patch("assistant.uia.win_key",
                        return_value="The keys could not be sent. Access is denied."):
            result = run("snap window right")
        self.assertFalse(result.ok)
        self.assertIn("denied", result.text)


class PressCountTests(unittest.TestCase):
    def test_a_key_pressed_three_times(self):
        with mock.patch("assistant.uia.press", return_value="Pressed tab.") as press:
            run("press tab three times")
        press.assert_called_once_with("tab", times=3)

    def test_a_key_pressed_a_number_of_times(self):
        with mock.patch("assistant.uia.press", return_value="Pressed down.") as press:
            run("press down 5 times")
        press.assert_called_once_with("down", times=5)

    def test_one_press_stays_one_press(self):
        with mock.patch("assistant.uia.press", return_value="Pressed control s.") as press:
            run("press control s")
        press.assert_called_once_with("control s", times=1)


class TripleClickTests(unittest.TestCase):
    def test_a_number_is_triple_clicked(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            asked = []
            context.confirm = lambda question: asked.append(question) or True
            with mock.patch("assistant.winutil.is_windows", return_value=True), \
                 mock.patch("assistant.uia.click_number", return_value="") as click:
                from assistant.commands.voiceaccess_cmd import cmd_tripleclick

                result = cmd_tripleclick(context, ["4"])
        self.assertTrue(asked, "a triple click must ask before it acts")
        self.assertIn("triple", asked[0])
        self.assertTrue(result.ok, result.text)
        self.assertEqual(click.call_args[0][0], 4)
        self.assertEqual(click.call_args[1]["count"], 3)


class MediaAndKeyboardTests(unittest.TestCase):
    def test_next_track_sends_the_media_key(self):
        with mock.patch("assistant.uia.media", return_value="Done.") as media:
            result = run("next track")
        self.assertTrue(result.ok, result.text)
        media.assert_called_once_with("next track")

    def test_the_on_screen_keyboard_opens(self):
        with mock.patch("assistant.winutil.start_process",
                        return_value=(True, "Started osk.exe")) as started:
            result = run("keyboard show")
        self.assertTrue(result.ok, result.text)
        started.assert_called_once_with(["osk.exe"])


class SwitchToWordsTests(unittest.TestCase):
    def test_switch_to_a_program_searches_for_the_program(self):
        # "switch to chrome" arrives as "to chrome", and the window is called
        # chrome, so the pointing words are taken off.
        with mock.patch("assistant.uia.activate", return_value="Switched to chrome.") as go:
            result = run("switch to chrome")
        self.assertTrue(result.ok, result.text)
        go.assert_called_once_with("chrome")

    def test_a_bare_switch_asks_which_window(self):
        with mock.patch("assistant.uia.activate") as go:
            result = run("switchto")
        self.assertFalse(result.ok)
        self.assertIn("Which window", result.text)
        go.assert_not_called()


class CloseTheFocusedWindowTests(unittest.TestCase):
    def test_close_the_window_names_it_from_its_title_and_asks_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            asked = {}

            def confirm(question):
                asked["question"] = question
                return False

            context.confirm = confirm
            with mock.patch("assistant.winutil.is_windows", return_value=True), \
                 mock.patch("assistant.uia.foreground_title", return_value="Untitled - Notepad"), \
                 mock.patch("assistant.uia.press") as press:
                from assistant.commands.voiceaccess_cmd import cmd_closewindow

                result = cmd_closewindow(context, ["window"])
        self.assertTrue(result.ok, result.text)
        self.assertIn("Untitled - Notepad", asked["question"])
        press.assert_not_called()


if __name__ == "__main__":
    unittest.main()
