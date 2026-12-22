"""The documentation must say what the code does. These tests check the claims."""
import pathlib
import re
import unittest

from assistant import __version__, ai, catalog, shortcuts
from tests.helpers import SHIPPED_COMMANDS

ROOT = pathlib.Path(__file__).resolve().parent.parent


def readme() -> str:
    return (ROOT / "README.md").read_text(encoding="utf-8")


class CommandCountTests(unittest.TestCase):
    def test_the_readme_and_the_commands_page_carry_the_real_count(self):
        count = len(SHIPPED_COMMANDS)
        self.assertIn("Total: " + str(count) + " commands.", readme())
        self.assertIn("Total: " + str(count) + " commands.",
                      (ROOT / "docs" / "COMMANDS.md").read_text(encoding="utf-8"))
        self.assertIn(str(count) + " commands", readme())


class FeatureParityTests(unittest.TestCase):
    """The platform list must stay true: every command, at this version."""

    def test_every_shipped_command_is_in_the_parity_list(self):
        text = (ROOT / "docs" / "FEATURE-PARITY.md").read_text(encoding="utf-8")
        for command in SHIPPED_COMMANDS:
            self.assertIn("`" + command.usage + "`", text, command.name)

    def test_the_parity_list_names_this_version(self):
        text = (ROOT / "docs" / "FEATURE-PARITY.md").read_text(encoding="utf-8")
        self.assertIn("version " + __version__, text)

    def test_the_parity_list_states_the_two_routes_and_the_fallback(self):
        text = (ROOT / "docs" / "FEATURE-PARITY.md").read_text(encoding="utf-8")
        self.assertIn("use download", text)
        self.assertIn("use api", text)
        self.assertIn("not a dead end", text)


class ShortcutTableTests(unittest.TestCase):
    def test_every_key_is_in_the_table_with_its_typed_command(self):
        text = readme()
        for key, (action, _words) in shortcuts.KEYS.items():
            row = [line for line in text.splitlines() if line.startswith("| " + key + " |")]
            self.assertTrue(row, key + " is missing from the README table")
            self.assertIn("`" + action + "`", row[0], key + " does not name " + action)

    def test_the_shortcuts_command_and_the_readme_agree(self):
        listed = shortcuts.describe()
        for key in shortcuts.KEYS:
            self.assertIn(key, listed)


class ShortcutReachabilityTests(unittest.TestCase):
    def test_every_shortcut_has_a_key_code_on_both_systems(self):
        windows = set(shortcuts.WINDOWS_FUNCTION_KEYS.values())
        posix = set(shortcuts.POSIX_FUNCTION_KEYS.values())
        for key in shortcuts.KEYS:
            self.assertIn(key, windows, key + " has no Windows key code")
            self.assertIn(key, posix, key + " has no terminal key code")

    def test_the_update_check_has_a_key(self):
        self.assertEqual(shortcuts.command_for("F8"), "update")

    def test_the_function_keys_and_the_arrows_are_not_confused(self):
        self.assertEqual(shortcuts.WINDOWS_FUNCTION_KEYS["D"], "F10")
        self.assertEqual(shortcuts.WINDOWS_ARROW_KEYS["D"], "LEFT")


class CountClaimTests(unittest.TestCase):
    def test_the_voice_engine_claim_matches_the_code(self):
        self.assertEqual(len(catalog.SPEECH_LINES), 21)
        self.assertIn("twenty-one engines", readme())

    def test_the_provider_claim_matches_the_code(self):
        # The word is checked against the count, so adding a provider cannot
        # leave the README claiming an old number.
        words = {8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve"}
        count = len(ai.PROVIDERS)
        self.assertIn(words.get(count, str(count)) + " providers", readme())

    def test_the_safe_command_claim_matches_the_code(self):
        from assistant import modeltools

        self.assertEqual(len(modeltools.ALLOWED), 8)
        self.assertIn("eight safe commands", readme())


class ChangelogTests(unittest.TestCase):
    def test_every_version_is_present_with_its_own_entry(self):
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        versions = ["1." + str(minor) + ".0" for minor in range(0, 10)]
        versions += ["2." + str(minor) + ".0" for minor in range(0, 10)]
        versions += ["3." + str(minor) + ".0" for minor in range(0, 9)]
        versions += ["4.0.0", "4.0.1", "4.0.2", "4.1.0", "4.2.0", "4.2.1"]
        for version in versions:
            self.assertIn("## " + version + " - ", text, version + " has no entry")

    def test_the_current_version_has_an_entry(self):
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("## " + __version__ + " - ", text)

    def test_the_two_real_defects_are_recorded(self):
        text = (CHANGELOG_TEXT := (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
        self.assertIn("No module named", text)
        self.assertIn("msvcrt", text)


class PagesTests(unittest.TestCase):
    def test_every_docs_page_the_readme_needs_exists_and_is_linked(self):
        index = (ROOT / "docs" / "README.md").read_text(encoding="utf-8")
        for name in ("COMMANDS.md", "TESTING.md", "API-SETUP.md", "INSTALLER.md",
                     "PUSH-TO-GITHUB.md"):
            self.assertTrue((ROOT / "docs" / name).exists(), name)
            self.assertIn(name, index, name + " is not listed in docs/README.md")

    def test_privacy_and_security_are_reachable_from_the_readme(self):
        text = readme()
        self.assertIn("PRIVACY.md", text)
        self.assertIn("SECURITY.md", text)
        self.assertTrue((ROOT / "PRIVACY.md").exists())
        self.assertTrue((ROOT / "SECURITY.md").exists())

    def test_the_testing_page_says_how_to_run_the_suite(self):
        text = (ROOT / "docs" / "TESTING.md").read_text(encoding="utf-8")
        self.assertIn("unittest discover", text)
        self.assertIn("the run prints the current number", text)

    def test_the_testing_page_writes_down_no_count_that_can_go_stale(self):
        text = (ROOT / "docs" / "TESTING.md").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"was \d+ when", text),
                          "the testing page still names a test count")

    def test_the_minimum_versions_table_is_there(self):
        text = readme()
        self.assertIn("Windows 10 version 1809", text)
        self.assertIn("| Platform | Minimum | What is built |", text)

    def test_the_recent_changes_section_names_the_current_version(self):
        text = readme()
        self.assertIn("## What changed recently", text)
        self.assertIn(__version__, text)

    def test_the_model_table_states_where_and_what_it_needs(self):
        text = readme()
        self.assertIn("| Model | Memory | Disk | GPU or NPU | Where | Provider |", text)
        for model in ("Nemotron 3.5 Bolt E2B", "Gemma 4 12B", "Muse Glimmer 1.5"):
            self.assertIn(model, text)

    def test_the_maintainer_contact_is_in_the_readme(self):
        self.assertIn("ayushkumarsahu836@gmail.com", readme())


class PrivacyHonestyTests(unittest.TestCase):
    """The policy must say what the code does, including the parts that leave."""

    def policy(self) -> str:
        return (ROOT / "PRIVACY.md").read_text(encoding="utf-8")

    def test_the_program_carries_the_same_policy_as_the_file(self):
        from assistant import documents

        self.assertEqual(documents.PRIVACY.strip(), self.policy().strip())

    def test_the_policy_says_the_recording_goes_to_a_speech_address_if_one_is_set(self):
        text = self.policy()
        self.assertIn("stt_api_url", text)
        self.assertIn("the recording goes to that address", text)
        self.assertIn("Leave the address empty and the microphone never touches the network",
                      text)

    def test_the_policy_says_where_the_hearing_engine_comes_from(self):
        text = self.policy()
        self.assertIn("pypi.org", text)
        self.assertIn("Hugging Face", text)

    def test_the_policy_says_the_update_downloads_the_new_build(self):
        self.assertIn("downloads the new build", self.policy())

    def test_the_policy_does_not_promise_the_voice_never_uses_the_network(self):
        # Speaking is local; hearing can leave the machine. The old sentence
        # said "the voice never uses the network", which stopped being true.
        self.assertNotIn("The voice never uses the network", self.policy())

    def test_the_policy_names_the_person_and_the_address_for_privacy(self):
        text = self.policy()
        self.assertIn("ayushkumarsahu836@gmail.com", text)
        self.assertIn("Ayush Kumar Sahu", text)


if __name__ == "__main__":
    unittest.main()
