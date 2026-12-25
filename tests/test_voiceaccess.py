"""Tests for the Voice Access words: what each phrase becomes, and what is refused."""
import tempfile
import unittest
from unittest import mock

from assistant import uia, voiceaccess, winutil
from assistant.cli import resolve
from tests.helpers import make_context


class PhraseTests(unittest.TestCase):
    def check(self, said, command, *args):
        plan = voiceaccess.resolve(said)
        self.assertIsNotNone(plan, said)
        self.assertEqual(plan.command, command, said)
        self.assertEqual(plan.args, tuple(args), said)

    def test_opening_switching_and_closing(self):
        self.check("open notepad", "app", "notepad")
        self.check("start chrome", "app", "chrome")
        self.check("switch to notepad", "switchto", "notepad")
        self.check("go to file explorer", "switchto", "file explorer")
        self.check("close notepad", "closewindow", "notepad")

    def test_numbers_and_clicking(self):
        self.check("show numbers", "numbers")
        self.check("show numbers here", "numbers")
        self.check("hide numbers", "numbers", "hide")
        self.check("click 4", "click", "4")
        self.check("click number 12", "click", "12")
        self.check("click save", "click", "save")
        self.check("click the ok button", "click", "ok button")

    def test_keys_and_editing(self):
        self.check("press control s", "press", "control s")
        self.check("press alt tab", "press", "alt tab")
        self.check("select all", "press", "control a")
        self.check("copy", "press", "control c")
        self.check("paste", "press", "control v")
        self.check("undo", "press", "control z")
        self.check("delete that", "press", "delete")
        self.check("press enter", "press", "enter")
        # The desktop and the task view need the real Windows key, which
        # SendKeys cannot send, so they go through the window command.
        self.check("show desktop", "window", "show desktop")
        self.check("task view", "window", "task view")

    def test_the_window_verbs(self):
        self.check("minimise the window", "window", "minimise")
        self.check("maximise", "window", "maximise")
        self.check("restore the window", "window", "restore")
        self.check("snap window left", "window", "snap left")
        self.check("snap the window to the right", "window", "snap right")
        self.check("move the window left", "window", "snap left")
        self.check("switch window", "window", "switch")

    def test_the_triple_click_and_the_media_keys(self):
        self.check("triple click 4", "tripleclick", "4")
        self.check("triple click save", "tripleclick", "save")
        self.check("next track", "media", "next track")
        self.check("pause music", "media", "pause")
        self.check("media next", "media", "next track")

    def test_selecting_and_deleting_by_word_and_line(self):
        self.check("select previous word", "press", "control shift left")
        self.check("select next line", "press", "control shift down")
        self.check("delete previous word", "press", "control backspace")
        self.check("go to the end of the document", "press", "control end")

    def test_a_key_pressed_a_number_of_times(self):
        self.check("press tab three times", "press", "tab", "3", "times")
        self.check("press down 5 times", "press", "down", "5", "times")

    def test_scrolling(self):
        self.check("scroll up", "scroll", "up", "3")
        self.check("scroll down twice", "scroll", "down", "2")
        self.check("scroll down 5", "scroll", "down", "5")

    def test_the_machine(self):
        self.check("volume up", "volume", "up")
        self.check("volume down 5", "volume", "down", "5")
        self.check("mute", "volume", "mute")
        self.check("brightness up", "brightness", "up", "10")
        self.check("brightness down 20", "brightness", "down", "20")
        self.check("wifi off", "wifi", "off")
        self.check("turn on wifi", "wifi", "on")
        self.check("lock", "lock")
        self.check("sleep", "sleep")
        self.check("restart", "restart")
        self.check("shut down", "shutdown")
        self.check("settings", "open", "ms-settings:")

    def test_searching_and_typing(self):
        self.check("search the web for train times", "search", "train times")
        self.check("look up the weather", "search", "the weather")
        self.check("type hello there", "type", "hello there")

    def test_his_own_phrases_work_beside_the_windows_ones(self):
        self.check("kholo notepad", "app", "notepad")
        self.check("band karo notepad", "closewindow", "notepad")
        self.check("awaaz badhao", "volume", "up")
        self.check("awaaz kam karo", "volume", "down")
        self.check("numbers dikhao", "numbers")
        self.check("upar karo", "scroll", "up", "3")
        self.check("neeche karo", "scroll", "down", "3")
        self.check("agla window", "press", "alt tab")

    def test_close_means_close_the_assistant(self):
        for said in ("close", "quit", "exit", "goodbye", "close the assistant",
                     "band karo"):
            self.check(said, "exit")

    def test_openclaw_is_reached_by_voice_too(self):
        self.check("ask openclaw to summarise my notes", "openclo", "ask",
                   "summarise my notes")
        self.check("openclaw summarise my notes", "openclo", "ask", "summarise my notes")
        self.check("openclaw status", "openclo")
        self.check("openclaw channels", "openclo", "channels")
        self.check("openclaw connect", "openclo", "connect")
        self.check("openclaw install", "openclo", "install")
        self.check("openclaw models", "openclo", "models")
        self.check("openclaw gateway status", "openclo", "gateway", "status")

    def test_every_language_is_offered_not_a_short_list(self):
        from assistant import hearing

        self.assertGreaterEqual(len(hearing.LANGUAGES), 95)
        for name in ("greek", "hebrew", "hungarian", "vietnamese", "thai",
                     "chinese", "cantonese", "sanskrit", "afrikaans", "amharic"):
            self.assertIn(name, hearing.LANGUAGES)

    def test_a_language_with_no_voice_is_said_to_be_missing(self):
        from assistant import speech

        with mock.patch.object(speech, "list_voices",
                                                      return_value=["Microsoft David"]), \
                mock.patch.object(speech, "voice_for_language",
                                                         return_value=""):
            said = speech.voice_gap("hindi")
        self.assertIn("No voice that speaks hindi", said)
        self.assertIn("Windows Settings", said)
        self.assertEqual(speech.voice_gap("auto"), "")

    def test_something_unrelated_is_left_alone(self):
        for said in ("what is the time", "add a note buy milk", "battery", ""):
            self.assertIsNone(voiceaccess.resolve(said), said)

    def test_every_plan_names_a_real_command(self):
        from assistant.commands import load_all
        from assistant.registry import registry

        load_all()
        for said in ("open notepad", "show numbers", "click 2", "scroll up",
                     "press control s", "switchto notepad", "closewindow notepad",
                     "brightness up", "wifi on", "sleep", "search the web for x",
                     "type hello"):
            plan = voiceaccess.resolve(said)
            self.assertIsNotNone(plan, said)
            self.assertIsNotNone(registry.get(plan.command), plan.command)

    def test_a_spoken_phrase_reaches_its_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            name, args = resolve("show numbers", ["show", "numbers"], "show numbers", context)
        self.assertEqual(name, "numbers")
        self.assertEqual(args, [])

    def test_the_list_of_words_is_readable(self):
        text = voiceaccess.describe()
        for words in ("show numbers", "click", "scroll", "volume", "lock", "search"):
            self.assertIn(words, text)
        self.assertIn("kholo", text)


class ScreenTests(unittest.TestCase):
    def test_on_a_machine_that_is_not_windows_nothing_is_pretended(self):
        if winutil.is_windows():
            self.skipTest("this is Windows")
        controls, error = uia.show_numbers()
        self.assertEqual(controls, [])
        self.assertIn("needs Windows", error)
        self.assertIn("needs Windows", uia.click_name("save"))
        self.assertIn("needs Windows", uia.press("control s"))
        self.assertIn("needs Windows", uia.scroll("up"))
        self.assertIn("needs Windows", uia.activate("notepad"))
        self.assertIn("needs Windows", uia.brightness("up"))
        self.assertIn("needs Windows", uia.wifi(False))

    def test_a_number_before_the_list_says_what_to_do(self):
        uia._LAST = []
        self.assertIn("show numbers", uia.click_number(3))

    def test_a_number_means_the_control_that_was_read_out(self):
        uia._LAST = [uia.Control(1, "Save", "Button", 10, 20),
                     uia.Control(2, "Cancel", "Button", 30, 40)]
        clicked = []
        original = uia.click_point
        uia.click_point = lambda x, y, button="left", count=1: clicked.append((x, y)) or ""
        try:
            self.assertEqual(uia.click_number(2), "Clicked Cancel.")
            self.assertEqual(clicked, [(30, 40)])
            self.assertIn("no number 9", uia.click_number(9))
        finally:
            uia.click_point = original
            uia._LAST = []

    def test_keys_are_translated_to_what_windows_expects(self):
        self.assertEqual(uia.to_sendkeys("control s"), "^s")
        self.assertEqual(uia.to_sendkeys("control shift s"), "^+s")
        self.assertEqual(uia.to_sendkeys("alt tab"), "%{TAB}")
        self.assertEqual(uia.to_sendkeys("enter"), "{ENTER}")
        self.assertEqual(uia.to_sendkeys("f5"), "{F5}")
        self.assertEqual(uia.to_sendkeys(""), "")


if __name__ == "__main__":
    unittest.main()
