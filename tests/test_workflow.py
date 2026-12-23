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

    def test_every_platform_and_architecture_is_asked_for(self):
        # ubuntu-22.04 rather than ubuntu-latest on purpose: a program built on a
        # newer Ubuntu asks for a newer C library than Debian 12 or Ubuntu 22.04
        # have, and then it does not start on the machines people run.
        for runner in ("windows-latest", "ubuntu-22.04", "ubuntu-24.04-arm"):
            self.assertIn(runner, self.text)
        # The Mac job names its image, either the latest label or an explicit one.
        self.assertTrue("runner: macos-latest" in self.text or "runner: macos-15" in self.text,
                        "the macOS job must name a runner")

    def test_the_linux_x64_program_is_built_where_older_machines_can_run_it(self):
        self.assertIn("runner: ubuntu-22.04", self.text)
        self.assertNotIn("runner: ubuntu-latest", self.text)

    def test_only_generally_available_runner_labels_are_used(self):
        # A label that does not exist queues forever instead of failing, so the
        # workflow names only labels that are generally available.
        for label in ("windows-11-arm", "macos-13", "macos-12"):
            self.assertNotIn("runs-on: " + label, self.text)

    def test_the_windows_x64_installer_job_stands_on_its_own(self):
        self.assertIn("Build the installer", self.text)
        self.assertIn("if: matrix.arch == 'x64'", self.text)

    def test_every_artifact_name_carries_its_architecture(self):
        # The 32-bit Windows build is no longer a deliverable, so it is not here.
        for label in ("win-x64", "linux-x64", "linux-arm64", "macos-arm64"):
            self.assertIn(label, self.text)

    def test_a_linux_package_is_built(self):
        self.assertIn("dpkg-deb", self.text)
        self.assertIn("dist/*.deb", self.text)

    def test_a_cell_that_cannot_build_is_marked_not_built_not_faked(self):
        readme = (pathlib.Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
        self.assertIn("not built", readme)
        self.assertIn("no generally available runner label", readme)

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
        # WindowTitle is not an [Setup] directive; the window title is the
        # SetupWindowTitle message, which is where the version goes.
        self.assertNotIn("\nWindowTitle=", self.text)
        self.assertIn("SetupWindowTitle=Setup - {#MyAppName} {#MyAppVersion} ({#MyAppArch})", self.text)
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


ROOT = pathlib.Path(__file__).resolve().parent.parent


class PagesTests(unittest.TestCase):
    """The landing page and the files that must stay beside it."""

    def test_the_landing_page_is_there_and_accessible(self):
        page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        self.assertIn("<title>", page)
        self.assertIn('name="description"', page)
        self.assertIn('rel="canonical"', page)
        self.assertEqual(page.count("<h1>"), 1)
        self.assertNotIn("<script", page)
        self.assertIn("https://github.com/ayushkumarsahu836-gif/All-in-One-Assistant-Pro", page)

    def test_the_google_verification_file_is_exactly_one_line(self):
        path = ROOT / "docs" / "google78d04e375c9e4507.html"
        self.assertTrue(path.exists(), "deleting this un-verifies the site with Google")
        self.assertEqual(path.read_text(encoding="utf-8").strip(),
                         "google-site-verification: google78d04e375c9e4507.html")
        self.assertEqual(len(path.read_text(encoding="utf-8").strip().splitlines()), 1)

    def test_the_readme_says_not_to_delete_it(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("Do not delete `docs/google78d04e375c9e4507.html`", readme)
        docs = (ROOT / "docs" / "README.md").read_text(encoding="utf-8")
        self.assertIn("Google site verification", docs)


if __name__ == "__main__":
    unittest.main()
