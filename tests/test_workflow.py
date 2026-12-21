"""The build workflow, as a file that can be read.

These tests read the workflow text. They do not run GitHub Actions, and a green
run here says nothing about whether a build on a runner succeeds; the point is
that the three systems are asked for, that every job runs the tests first, and
that nothing in the workflow starts the program it built.
"""
from __future__ import annotations

import pathlib
import unittest

WORKFLOW = pathlib.Path(__file__).resolve().parent.parent / ".github" / "workflows" / "build-installer.yml"


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.text = WORKFLOW.read_text(encoding="utf-8")

    def test_the_file_is_there(self):
        self.assertTrue(WORKFLOW.exists())

    def test_all_three_systems_are_built(self):
        for runner in ("windows-latest", "ubuntu-latest", "macos-latest"):
            self.assertIn("runs-on: " + runner, self.text)

    def test_every_job_runs_the_tests_before_building(self):
        self.assertEqual(self.text.count("python -m unittest discover -s tests -t ."), 3)

    def test_the_installer_is_attached_only_for_a_tag(self):
        self.assertIn("startsWith(github.ref, 'refs/tags/v')", self.text)

    def test_the_built_program_is_never_started(self):
        for line in self.text.splitlines():
            stripped = line.strip()
            self.assertFalse(stripped.startswith("./dist/"), stripped)
            self.assertNotIn("dist/All-in-One-Assistant-Pro --", stripped)
            self.assertNotIn("start dist", stripped)

    def test_it_is_triggered_by_a_tag_or_by_hand(self):
        self.assertIn('      - "v*"', self.text)
        self.assertIn("workflow_dispatch:", self.text)


INSTALLER = pathlib.Path(__file__).resolve().parent.parent / "installer" / "All-in-One-Assistant-Pro.iss"


class InstallerScriptTests(unittest.TestCase):
    """The Inno Setup script: a stock wizard, keyboard only, no silent default."""

    def setUp(self):
        self.text = INSTALLER.read_text(encoding="utf-8")

    def test_the_licence_must_be_accepted(self):
        self.assertIn("LicenseFile=", self.text)

    def test_there_is_a_privacy_page(self):
        self.assertIn("InfoBeforeFile=..\\PRIVACY.md", self.text)
        privacy = pathlib.Path(__file__).resolve().parent.parent / "PRIVACY.md"
        self.assertTrue(privacy.exists())
        body = privacy.read_text(encoding="utf-8")
        for needed in ("settings", "notes", "timers", "chats", "skills", "key", "Ollama"):
            self.assertIn(needed, body)

    def test_the_version_is_in_the_title_and_the_pages(self):
        self.assertIn("WindowTitle={#MyAppName} {#MyAppVersion} Setup", self.text)
        self.assertIn("WelcomeLabel1=", self.text)
        self.assertIn("FinishedHeadingLabel=", self.text)

    def test_the_wizard_pages_are_all_there(self):
        self.assertIn("DisableWelcomePage=no", self.text)
        self.assertIn("DisableReadyPage=no", self.text)
        self.assertIn("DisableFinishedPage=no", self.text)
        self.assertIn("DisableProgramGroupPage=no", self.text)

    def test_there_is_an_optional_desktop_icon_and_a_launch_checkbox(self):
        self.assertIn('Name: "desktopicon"', self.text)
        self.assertIn("postinstall", self.text)

    def test_no_custom_pages(self):
        for forbidden in ("CreateInputOptionPage", "CreateInputQueryPage",
                          "CreateCustomPage", "CreateOutputMsgPage"):
            self.assertNotIn(forbidden, self.text)

    def test_it_never_installs_silently_by_default(self):
        self.assertNotIn("/SILENT", self.text)
        self.assertNotIn("/VERYSILENT", self.text)

    def test_the_uninstaller_leaves_the_persons_data_alone(self):
        self.assertIn("[UninstallDelete]", self.text)
        section = self.text.split("[UninstallDelete]")[1]
        self.assertNotIn("APPDATA", section)
        self.assertIn("settings", self.text.lower())
        self.assertIn("UninstallDisplayIcon=", self.text)


if __name__ == "__main__":
    unittest.main()
