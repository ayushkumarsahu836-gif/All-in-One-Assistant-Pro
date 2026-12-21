"""Tests for the settings screen and the voice list."""
import tempfile
import unittest
from unittest import mock

from assistant import speech
from assistant.cli import dispatch
from tests.helpers import make_context


class MenuTests(unittest.TestCase):
    def test_the_screen_lists_numbered_choices(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["5"])
            result = dispatch("menu", [], context)
        self.assertTrue(result.ok, result.text)
        screen = "\n".join(output)
        for number in ("1.", "2.", "3.", "4.", "5."):
            self.assertIn(number, screen)
        self.assertIn("Voice:", screen)

    def test_closing_with_no_answer_changes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=[""])
            result = dispatch("menu", [], context)
        self.assertTrue(result.ok)
        self.assertIn("Nothing was changed", result.text)
        self.assertTrue(context.config.get("speech_enabled"))

    def test_the_voice_can_be_turned_off_and_saved(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["1", "5"])
            dispatch("menu", [], context)
            self.assertFalse(context.speaker.enabled)
            self.assertFalse(context.config.get("speech_enabled"))
            saved = context.config.path.read_text(encoding="utf-8")
        self.assertIn('"speech_enabled": false', saved)
        self.assertTrue(any("voice is off" in line for line in output))

    def test_the_speed_is_stored_and_bounded(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["3", "4", "5"])
            dispatch("menu", [], context)
            self.assertEqual(context.config.get("speech_rate"), 4)
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["3", "99", "5"])
            dispatch("menu", [], context)
            self.assertEqual(context.config.get("speech_rate"), 0)

    def test_slower_and_faster_words_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["3", "faster", "5"])
            dispatch("menu", [], context)
        self.assertEqual(context.config.get("speech_rate"), 1)

    def test_the_summary_reads_every_setting(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["4", "5"])
            dispatch("menu", [], context)
        joined = "\n".join(output)
        for key in context.config.keys():
            self.assertIn(key, joined)

    def test_an_unknown_number_asks_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["9", "5"])
            dispatch("menu", [], context)
        self.assertTrue(any("number from 1 to" in line for line in output))

    def test_a_machine_with_no_voice_choice_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["2", "5"])
            with mock.patch.object(speech, "list_voices", return_value=[]):
                dispatch("menu", [], context)
        self.assertTrue(any("does not offer a choice of voice" in line for line in output))

    def test_a_voice_can_be_chosen_from_a_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["2", "2", "5"])
            with mock.patch.object(speech, "list_voices", return_value=["David", "Zira"]):
                dispatch("menu", [], context)
            self.assertEqual(context.config.get("speech_voice"), "Zira")
            saved = context.config.path.read_text(encoding="utf-8")
        self.assertIn("Zira", saved)
        self.assertTrue(any("Zira" in line for line in output))

    def test_a_voice_number_off_the_list_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["2", "7", "5"])
            with mock.patch.object(speech, "list_voices", return_value=["David"]):
                dispatch("menu", [], context)
            self.assertEqual(context.config.get("speech_voice"), "")
        self.assertTrue(any("not one of the numbers" in line for line in output))

    def test_the_screen_never_needs_a_mouse(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, scripted = make_context(tmp, answers=["1", "1", "5"])
            dispatch("menu", [], context)
        self.assertTrue(scripted.prompts)
        self.assertTrue(all(prompt.endswith(": ") or "Number" in prompt for prompt in scripted.prompts))


class VoicesCommandTests(unittest.TestCase):
    def test_lists_the_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch.object(speech, "list_voices", return_value=["David", "Zira"]):
                result = dispatch("voices", [], context)
        self.assertTrue(result.ok)
        self.assertIn("David", result.text)
        self.assertIn("Zira", result.text)

    def test_says_so_when_there_is_no_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch.object(speech, "list_voices", return_value=[]):
                result = dispatch("voices", [], context)
        self.assertTrue(result.ok)
        self.assertIn("does not report a list of voices", result.text)


if __name__ == "__main__":
    unittest.main()
