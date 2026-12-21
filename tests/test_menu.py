"""Tests for the settings screen and the voice list."""
import tempfile
import unittest
from unittest import mock

from assistant import speech
from assistant.commands import menu_cmd
from assistant import ai
from assistant.cli import dispatch
from tests.helpers import make_context


class MenuTests(unittest.TestCase):
    def test_the_screen_lists_numbered_choices(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["5", "13"])
            result = dispatch("menu", [], context)
        self.assertTrue(result.ok, result.text)
        screen = "\n".join(output)
        for number in ("1.", "2.", "3.", "4.", "5.", "6.", "7.", "8.", "9.", "10.", "11."):
            self.assertIn(number, screen)
        self.assertIn("Voice:", screen)
        self.assertIn("AI provider:", screen)

    def test_closing_with_no_answer_changes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=[""])
            result = dispatch("menu", [], context)
        self.assertTrue(result.ok)
        self.assertIn("Nothing was changed", result.text)
        self.assertTrue(context.config.get("speech_enabled"))

    def test_the_voice_can_be_turned_off_and_saved(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["1", "13"])
            dispatch("menu", [], context)
            self.assertFalse(context.speaker.enabled)
            self.assertFalse(context.config.get("speech_enabled"))
            saved = context.config.path.read_text(encoding="utf-8")
        self.assertIn('"speech_enabled": false', saved)
        self.assertTrue(any("voice is off" in line for line in output))

    def test_the_speed_is_stored_and_bounded(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["3", "4", "13"])
            dispatch("menu", [], context)
            self.assertEqual(context.config.get("speech_rate"), 4)
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["3", "99", "13"])
            dispatch("menu", [], context)
            self.assertEqual(context.config.get("speech_rate"), 0)

    def test_slower_and_faster_words_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["3", "faster", "13"])
            dispatch("menu", [], context)
        self.assertEqual(context.config.get("speech_rate"), 1)

    def test_the_summary_reads_every_setting(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["12", "13"])
            dispatch("menu", [], context)
        joined = "\n".join(output)
        for key in context.config.keys():
            self.assertIn(key, joined)

    def test_an_unknown_number_asks_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["99", "13"])
            dispatch("menu", [], context)
        self.assertTrue(any("number from 1 to" in line for line in output))

    def test_a_machine_with_no_voice_choice_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["2", "13"])
            with mock.patch.object(speech, "list_voices", return_value=[]):
                dispatch("menu", [], context)
        self.assertTrue(any("does not offer a choice of voice" in line for line in output))

    def test_a_voice_can_be_chosen_from_a_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["2", "2", "13"])
            with mock.patch.object(speech, "list_voices", return_value=["David", "Zira"]):
                dispatch("menu", [], context)
            self.assertEqual(context.config.get("speech_voice"), "Zira")
            saved = context.config.path.read_text(encoding="utf-8")
        self.assertIn("Zira", saved)
        self.assertTrue(any("Zira" in line for line in output))

    def test_a_voice_number_off_the_list_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["2", "99", "13"])
            with mock.patch.object(speech, "list_voices", return_value=["David"]):
                dispatch("menu", [], context)
            self.assertEqual(context.config.get("speech_voice"), "")
        self.assertTrue(any("not one of the numbers" in line for line in output))

    def test_the_screen_never_needs_a_mouse(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, scripted = make_context(tmp, answers=["1", "1", "13"])
            dispatch("menu", [], context)
        self.assertTrue(scripted.prompts)
        self.assertTrue(all(prompt.endswith(": ") or "Number" in prompt for prompt in scripted.prompts))


class NameAndRoleChoiceTests(unittest.TestCase):
    def test_the_screen_shows_the_name_and_the_role(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["12"])
            dispatch("menu", [], context)
        joined = "\n".join(output)
        self.assertIn("What it calls itself", joined)
        self.assertIn("What you mostly do here", joined)

    def test_the_name_can_be_changed_and_is_saved(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["7", "Gita", "13"])
            dispatch("menu", [], context)
            saved = context.config.path.read_text(encoding="utf-8")
        self.assertIn("Gita", saved)
        self.assertTrue(any("call itself Gita" in line for line in output))

    def test_an_empty_name_keeps_the_current_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["7", "", "13"])
            dispatch("menu", [], context)
        self.assertEqual(context.config.get("assistant_name"), "")
        self.assertTrue(any("Nothing was changed" in line for line in output))

    def test_the_role_can_be_changed_from_the_screen(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["8", "3", "13"])
            dispatch("menu", [], context)
        self.assertEqual(context.config.get("role"), "writer")
        self.assertTrue(any("Set up for writer" in line for line in output))

    def test_the_update_check_is_on_the_screen_and_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["11", "13"])
            dispatch("menu", [], context)
        joined = "\n".join(output)
        self.assertIn("Check for updates", joined)
        self.assertIn("could not check", joined)

    def test_a_role_number_off_the_list_changes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["8", "42", "13"])
            dispatch("menu", [], context)
        self.assertEqual(context.config.get("role"), "")
        self.assertTrue(any("not one of the numbers" in line for line in output))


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
        self.assertIn("does not report a list of voice names", result.text)




class EngineAndModelTests(unittest.TestCase):
    def test_the_engine_list_marks_what_is_ready(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["4", "13"])
            dispatch("menu", [], context)
        joined = "\n".join(output)
        self.assertIn("Voice engines", joined)
        self.assertIn("kokoro", joined)
        self.assertIn("not available", joined)

    def test_choosing_an_engine_is_saved(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["4", "1", "13"])
            dispatch("menu", [], context)
            self.assertEqual(context.config.get("speech_backend"), "windows-sapi")

    def test_an_engine_that_is_not_ready_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["4", "4", "13"])
            dispatch("menu", [], context)
        self.assertTrue(any("not ready" in line for line in output), output)

    def test_the_model_list_comes_from_the_server(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["5", "2", "13"])
            context.config.set("ai_provider", "ollama")
            with mock.patch.object(menu_cmd.ai, "models", return_value=["llama3.2", "qwen2.5"]):
                dispatch("menu", [], context)
            self.assertEqual(context.config.get("ai_model"), "qwen2.5")
        self.assertTrue(any("llama3.2" in line for line in output))

    def test_no_model_list_is_explained_not_crashed(self):
        from assistant.ai import AIError

        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["5", "13"])
            context.config.set("ai_provider", "ollama")
            with mock.patch.object(menu_cmd.ai, "models", side_effect=AIError("nothing answered at http://localhost:11434")):
                result = dispatch("menu", [], context)
        self.assertTrue(result.ok)
        self.assertTrue(any("No model list could be read" in line for line in output), output)

    def test_the_provider_can_be_changed(self):
        with tempfile.TemporaryDirectory() as tmp:
            position = str(list(ai.PROVIDERS).index("ollama") + 1)
            context, output, _scripted = make_context(tmp, answers=["6", position, "13"])
            dispatch("menu", [], context)
            self.assertEqual(context.config.get("ai_provider"), "ollama")
        self.assertTrue(any("ollama" in line for line in output))

    def test_a_remote_provider_asks_for_a_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["6", "1", "ghp_secret_token", "13"])
            dispatch("menu", [], context)
            self.assertEqual(context.config.get("ai_provider"), "github")
            self.assertEqual(context.config.get("ai_key"), "ghp_secret_token")
        self.assertTrue(any("visible on the screen" in line for line in output))


if __name__ == "__main__":
    unittest.main()


class MicrophoneSwitchTests(unittest.TestCase):
    def test_the_microphone_can_be_switched_off_and_on_from_the_screen(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["9", "13"])
            dispatch("menu", [], context)
            self.assertFalse(context.config.get("microphone_enabled"))
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["9", "9", "13"])
            with mock.patch("assistant.listening.available", return_value=True):
                dispatch("menu", [], context)
            self.assertTrue(context.config.get("microphone_enabled"))
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["9", "9", "13"])
            with mock.patch("assistant.listening.available", return_value=False):
                dispatch("menu", [], context)
            self.assertFalse(context.config.get("microphone_enabled"))
        self.assertTrue(any("nothing was changed" in line for line in output))
        self.assertTrue(any("Microphone: on" in line for line in output))

    def test_the_fallback_provider_can_be_chosen_from_the_screen(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["10", "2", "claude-sonnet-4-5", "13"])
            dispatch("menu", [], context)
            self.assertTrue(context.config.get("ai_fallback_provider"))
            self.assertEqual(context.config.get("ai_fallback_model"), "claude-sonnet-4-5")
        self.assertTrue(any("fails" in line for line in output))


class ApiPageTests(unittest.TestCase):
    def test_apikey_names_the_page_for_the_chosen_provider_and_opens_it(self):
        from assistant import ai

        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=[])
            context.config.set("ai_provider", "anthropic")
            with mock.patch("assistant.winutil.open_target",
                            return_value=(True, "Opening the page")) as opener:
                dispatch("apikey", [], context)
            opener.assert_called_once()
        joined = "\n".join(output)
        self.assertIn("https://console.anthropic.com/settings/keys", joined)
        self.assertIn("anthropic", joined)
        self.assertNotIn("sk-", joined)

    def test_ollama_needs_no_key_and_no_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=[])
            context.config.set("ai_provider", "ollama")
            dispatch("apikey", [], context)
        self.assertTrue(any("needs no key" in line for line in output))
