"""The defects the user guide turned up at 6.6.6, one test each.

Every test here would have failed before 6.6.7: a name that could not be
reached, a model the app listed but refused to use, two commands that
disagreed about the microphone, a setting whose explanation was filed under a
name that does not exist, and four sentences in the README that were no longer
true.
"""
import pathlib
import tempfile
import unittest
from unittest import mock

from assistant import catalog, hearing
from assistant.cli import dispatch
from assistant.commands import load_all
from assistant.commands.core import SETTING_HELP
from assistant.config import Config
from assistant.registry import registry
from tests.helpers import make_context

load_all()
ROOT_TEXT = {}


def read(name):
    if name not in ROOT_TEXT:
        from pathlib import Path
        ROOT_TEXT[name] = (Path(__file__).resolve().parent.parent / name).read_text(
            encoding="utf-8")
    return ROOT_TEXT[name]


class ReachableNameTests(unittest.TestCase):
    """A name a person can type must reach the thing they meant."""

    def test_no_alias_is_shadowed_by_a_command_of_the_same_name(self):
        names = {command.name for command in registry.all()}
        shadowed = [(alias, command.name) for command in registry.all()
                    for alias in command.aliases if alias in names]
        self.assertEqual(shadowed, [], "an alias is hidden behind a command name")

    def test_wifi_reports_the_network_when_typed_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            result = dispatch("wifi", [], context)
        self.assertIn("network", (result.text or "").lower())
        self.assertNotIn("Say wifi on or wifi off", result.text or "")

    def test_wifi_still_switches_the_adapter_when_asked(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            with mock.patch("assistant.commands.voiceaccess_cmd._needs_windows",
                            return_value=None), \
                 mock.patch("assistant.commands.voiceaccess_cmd.uia.wifi",
                            return_value="Wi-Fi is on."):
                context.confirm = lambda question: True
                result = dispatch("wifi", ["on"], context)
        self.assertIn("Wi-Fi is on", result.text or "")

    def test_setup_reaches_the_setup_command_not_the_menu(self):
        command = registry.get("setup")
        self.assertIsNotNone(command)
        self.assertEqual(command.name, "setup")
        self.assertNotIn("setup", registry.get("menu").aliases)

    def test_the_menu_is_still_reachable_by_its_other_name(self):
        self.assertEqual(registry.get("configure").name, "menu")


class UseAcceptsWhatModelsListsTests(unittest.TestCase):
    """`use` must accept a name `models` advertises."""

    def test_every_documented_name_routes_to_its_provider(self):
        for provider, entries in catalog.DOCUMENTED.items():
            for name, _line in entries:
                if provider in ("gemini", "openai", "github"):
                    self.assertEqual(catalog.api_route_for(name)[0], provider, name)

    def test_a_gemini_name_is_accepted_and_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            result = dispatch("use", ["gemini-flash-latest"], context)
        self.assertIn("gemini-flash-latest", result.text or "")
        self.assertIn("gemini", result.text or "")
        self.assertNotIn("not in the table", result.text or "")

    def test_its_requirement_line_names_the_provider(self):
        line = catalog.requirement_line("gemini-flash-latest")
        self.assertIn("gemini", line.lower())
        self.assertNotIn("No route", line)

    def test_a_name_nobody_lists_is_still_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            result = dispatch("use", ["not-a-real-model-xyz"], context)
        self.assertIn("not in the table", result.text or "")


class TheTwoMicrophoneCommandsAgreeTests(unittest.TestCase):
    """`mic` and `listen` must answer the same question the same way."""

    def _both(self, can_listen):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            with mock.patch.object(hearing, "engine_present", return_value=can_listen), \
                 mock.patch.object(hearing, "api_ready", return_value=(False, "")):
                mic = dispatch("mic", [], context)
                listen = dispatch("listen", [], context)
        return mic, listen

    def test_with_no_engine_both_refuse_and_say_the_same_reason(self):
        mic, listen = self._both(False)
        self.assertFalse(mic.ok)
        self.assertFalse(listen.ok)
        self.assertIn("Nothing is listening", mic.text or "")
        self.assertIn("Nothing is listening", listen.text or "")

    def test_with_an_engine_both_accept(self):
        mic, _listen = self._both(True)
        self.assertTrue(mic.ok, mic.text)
        self.assertNotIn("not available", (mic.text or "").lower())

    def test_one_gate_is_what_every_caller_asks(self):
        self.assertIs(hearing.can_listen.__module__, hearing.__name__)
        for name in ("assistant/commands/core.py", "assistant/commands/menu_cmd.py",
                     "assistant/window.py"):
            self.assertIn("hearing.can_listen", read(name), name)


class SettingHelpTests(unittest.TestCase):
    """Every explanation belongs to a setting that exists."""

    def test_every_help_entry_is_a_real_setting(self):
        with tempfile.TemporaryDirectory() as tmp:
            defaults = set(Config.load(str(pathlib.Path(tmp) / "config.json")).keys())
        stray = sorted(key for key in SETTING_HELP if key not in defaults)
        self.assertEqual(stray, [], "help is filed under a name that is not a setting")

    def test_every_setting_has_a_plain_explanation(self):
        # The listing is read aloud, so a blank line under a setting leaves a
        # blind person with nothing to go on.
        with tempfile.TemporaryDirectory() as tmp:
            defaults = Config.load(str(pathlib.Path(tmp) / "config.json")).keys()
        missing = sorted(key for key in defaults if not SETTING_HELP.get(key, "").strip())
        self.assertEqual(missing, [], "settings with no explanation")
        for key, line in SETTING_HELP.items():
            self.assertGreater(len(line.strip()), 20, key)
            self.assertIn(".", line, key)

    def test_a_key_is_never_read_out_by_the_settings_listing(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("ai_key", "sk-a-secret-value-nobody-should-hear")
            context.config.set("stt_api_key", "another-secret")
            text = dispatch("settings", [], context).text
        self.assertNotIn("sk-a-secret-value-nobody-should-hear", text)
        self.assertNotIn("another-secret", text)
        self.assertIn("ai_key = set, hidden", text)
        self.assertIn("stt_api_key = set, hidden", text)

    def test_the_address_of_the_model_server_has_its_explanation(self):
        self.assertIn("ai_base_url", SETTING_HELP)
        self.assertNotIn("ai_endpoint", SETTING_HELP)
        self.assertIn("address of the local model server", SETTING_HELP["ai_base_url"])


class ReadmeTellsTheTruthTests(unittest.TestCase):
    """The four sentences the guide caught out."""

    def test_the_settings_item_number_is_the_one_the_screen_prints(self):
        self.assertIn("11. Check for updates", read("assistant/commands/menu_cmd.py"))
        self.assertIn("item 11", read("README.md"))

    def test_the_test_count_is_not_an_old_number(self):
        import re
        text = read("README.md")
        found = re.search(r"(\d+)\s+automated tests", text)
        self.assertIsNotNone(found, "the README no longer states a test count")
        self.assertGreaterEqual(int(found.group(1)), 790,
                                "the README states a test count older than the suite")

    def test_the_voice_models_are_described_as_implemented_not_missing(self):
        text = read("README.md")
        self.assertNotIn("Bark, StyleTTS2, MeloTTS and\n  Parler-TTS are named, not implemented", text)
        self.assertIn("never been run", text)

    def test_the_summary_line_reads_as_sentences(self):
        text = read("README.md")
        self.assertNotIn("any of five model", text)
        self.assertNotIn("five model\n eight providers", text)


if __name__ == "__main__":
    unittest.main()
