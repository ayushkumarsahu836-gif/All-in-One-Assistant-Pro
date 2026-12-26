"""The update flow's states and words, without a window."""
import os
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from assistant import __version__, updateflow, updates


class StateTests(unittest.TestCase):
    def test_a_newer_version_is_named(self):
        state, sentence = updateflow.check_state(
            "A newer version is available: 9.9.9. You are on version 5.2.1.", "v9.9.9", True)
        self.assertEqual(state, "available")
        self.assertEqual(sentence, "Version 9.9.9 is available.")

    def test_no_update_says_no_update_and_names_what_is_running(self):
        state, sentence = updateflow.check_state(
            "You have the newest version, 5.2.1. The project page is ...", "", True)
        self.assertEqual(state, "none")
        self.assertIn("No update available", sentence)
        self.assertIn(__version__, sentence)

    def test_a_copy_that_cannot_install_offers_the_page(self):
        state, sentence = updateflow.check_state(
            "A newer version is available: 9.9.9.", "v9.9.9", False)
        self.assertEqual(state, "page")
        self.assertIn("cannot install over itself", sentence)

    def test_a_failed_check_is_an_error_with_its_reason(self):
        state, sentence = updateflow.check_state(
            "I could not check for a new version: the network could not be reached.", "", True)
        self.assertEqual(state, "error")
        self.assertIn("network", sentence)

    def test_an_empty_answer_is_an_error_not_a_silent_success(self):
        state, sentence = updateflow.check_state("", "", True)
        self.assertEqual(state, "error")
        self.assertIn("Try again", sentence)


class ProgressTests(unittest.TestCase):
    def test_progress_is_whole_percent(self):
        self.assertEqual(updateflow.progress_text(50, 200), "Downloading the update: 25 percent.")
        self.assertIn("megabytes", updateflow.progress_text(3 * 1024 * 1024, 0))

    def test_it_speaks_at_wide_steps_only(self):
        announced = set()
        said = []
        for written in range(0, 100001, 1000):
            line = updateflow.announcement(written, 100000, announced)
            if line:
                said.append(line)
        self.assertEqual(len(said), len(updateflow.ANNOUNCE_STEPS))
        self.assertIn("10 percent", said[0])
        self.assertIn("90 percent", said[-1])


class ComingBackUpdatedTests(unittest.TestCase):
    def test_the_first_run_says_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.json"
            self.assertEqual(updateflow.updated_since_last_run(config), "")

    def test_a_newer_version_is_announced_once_and_then_not_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.json"
            updateflow.remember_version(config, "1.0.0")
            self.assertEqual(updateflow.updated_since_last_run(config), __version__)
            self.assertEqual(updateflow.updated_since_last_run(config), "")

    def test_an_older_marker_is_not_an_update(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.json"
            updateflow.remember_version(config, "999.0.0")
            self.assertEqual(updateflow.updated_since_last_run(config), "")


class FlowTests(unittest.TestCase):
    """The whole check-download-install flow, with no toolkit and no network."""

    def test_up_to_date_is_a_plain_answer_with_nothing_to_download(self):
        outcome = updateflow.check(fetch=release("v0.0.1"), can_install=True)
        self.assertEqual(outcome.state, "none")
        self.assertIn("No update available", outcome.sentence)
        self.assertIn(__version__, outcome.sentence)
        self.assertFalse(outcome.has_file)

    def test_an_update_names_the_version_and_the_file_it_would_download(self):
        outcome = updateflow.check(fetch=release("v9.9.9"), can_install=True)
        self.assertEqual(outcome.state, "available")
        self.assertEqual(outcome.version, "9.9.9")
        self.assertEqual(outcome.sentence, "Version 9.9.9 is available.")
        self.assertTrue(outcome.has_file)
        self.assertTrue(outcome.name)
        self.assertTrue(outcome.url.startswith("https://"))
        self.assertGreater(outcome.size, 0)

    def test_a_copy_that_cannot_install_offers_the_page_and_no_download(self):
        outcome = updateflow.check(fetch=release("v9.9.9"), can_install=False)
        self.assertEqual(outcome.state, "page")
        self.assertIn("cannot install over itself", outcome.sentence)
        self.assertFalse(outcome.has_file)

    def test_a_release_with_no_file_for_this_machine_offers_the_page(self):
        def no_file(_fetch=None):
            raise updates.NoInstaller("the newer release has no setup file attached to it")

        outcome = updateflow.check(fetch=release("v9.9.9"), can_install=True,
                                  machine_file=no_file)
        self.assertEqual(outcome.state, "page")
        self.assertIn("no setup file", outcome.sentence)
        self.assertFalse(outcome.has_file)

    def test_a_check_that_cannot_reach_github_is_an_error_and_downloads_nothing(self):
        def offline(_url):
            raise updates.UpdateError("the network could not be reached")

        outcome = updateflow.check(fetch=offline, can_install=True)
        self.assertEqual(outcome.state, "error")
        self.assertIn("network", outcome.sentence)
        self.assertFalse(outcome.has_file)

    def test_the_download_runs_with_the_file_the_check_found(self):
        outcome = updateflow.check(fetch=release("v9.9.9"), can_install=True)
        asked = {}

        def apply(url, name, size, progress=None):
            asked.update(url=url, name=name, size=size, progress=progress)
            return "The update is installing now, and the app will come back on the new version by itself."

        done = updateflow.install(outcome, progress=lambda a, b: None, apply=apply)
        self.assertEqual(done.state, "installing")
        self.assertEqual(asked["url"], outcome.url)
        self.assertEqual(asked["name"], outcome.name)
        self.assertEqual(asked["size"], outcome.size)
        self.assertIsNotNone(asked["progress"])
        self.assertIn("installing now", done.sentence)

    def test_a_download_that_fails_says_so_and_replaces_nothing(self):
        outcome = updateflow.check(fetch=release("v9.9.9"), can_install=True)

        def apply(_url, _name, _size, progress=None):
            raise updates.UpdateError("the download failed: the network stopped")

        done = updateflow.install(outcome, apply=apply)
        self.assertEqual(done.state, "failed")
        self.assertIn("did not finish", done.sentence)
        self.assertIn("network stopped", done.sentence)
        self.assertIn("Nothing was replaced", done.sentence)

    def test_there_is_nothing_to_install_when_the_check_found_no_file(self):
        outcome = updateflow.check(fetch=release("v0.0.1"), can_install=True)
        done = updateflow.install(outcome, apply=lambda *a, **k: "should not run")
        self.assertEqual(done.state, "failed")
        self.assertIn("nothing to install", done.sentence.lower())


class FakeWindow:
    """A window with only the one thing the settings button needs."""

    def __init__(self):
        self.checks = 0

    def check_for_updates(self):
        self.checks += 1


class SettingsButtonTests(unittest.TestCase):
    """One flow, two buttons: the settings button must reach the window's check."""

    def test_the_settings_button_calls_the_window_and_shows_no_box_of_its_own(self):
        window = FakeWindow()
        boxes = []

        took_it = updateflow.open_from_settings(window, fallback=lambda: boxes.append("box"))

        self.assertTrue(took_it)
        self.assertEqual(window.checks, 1)
        self.assertEqual(boxes, [], "the settings button must not report on its own")

    def test_the_box_is_only_for_a_copy_with_no_window_behind_the_settings(self):
        boxes = []

        took_it = updateflow.open_from_settings(object(), fallback=lambda: boxes.append("box"))

        self.assertFalse(took_it)
        self.assertEqual(boxes, ["box"])


def release(tag, assets=None):
    """A fake GitHub reader: a release with a file for every platform."""
    if assets is None:
        assets = [
            {"name": "All-in-One-Assistant-Pro-" + tag.lstrip("v") + "-x64-setup.exe",
             "browser_download_url": "https://example.invalid/setup.exe", "size": 1000},
            {"name": "All-in-One-Assistant-Pro-" + tag.lstrip("v") + "-macos-arm64.dmg",
             "browser_download_url": "https://example.invalid/macos-arm64.dmg", "size": 1000},
            {"name": "All-in-One-Assistant-Pro-" + tag.lstrip("v") + "-macos-universal.dmg",
             "browser_download_url": "https://example.invalid/macos-universal.dmg", "size": 1000},
            {"name": "All-in-One-Assistant-Pro-" + tag.lstrip("v") + "-macos-x64.dmg",
             "browser_download_url": "https://example.invalid/macos-x64.dmg", "size": 1000},
            {"name": "All-in-One-Assistant-Pro-" + tag.lstrip("v") + "-linux-x64.AppImage",
             "browser_download_url": "https://example.invalid/linux-x64.AppImage", "size": 1000},
        ]

    def fetch(url):
        if url == updates.RELEASES_URL:
            return {"tag_name": tag,
                    "html_url": "https://example.invalid/releases/tag/" + tag,
                    "assets": assets}
        raise updates.UpdateError("the network could not be reached")

    return fetch


if __name__ == "__main__":
    unittest.main()


class FailedInstallIsSaidOutLoudTests(unittest.TestCase):
    """A setup that could not finish must not leave him on the old version in silence."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.config_path = os.path.join(self.folder.name, "config.json")

    def tearDown(self):
        self.folder.cleanup()

    def write(self, answered):
        with open(updateflow.result_path(self.config_path), "w", encoding="utf-8") as handle:
            handle.write(answered + "\n")

    def test_nothing_to_say_when_no_setup_ran(self):
        self.assertEqual(updateflow.take_failed_update(self.config_path), "")

    def test_a_successful_install_says_nothing_and_clears_the_note(self):
        self.write("0")
        self.assertEqual(updateflow.take_failed_update(self.config_path), "")
        self.assertFalse(os.path.exists(updateflow.result_path(self.config_path)),
                         "the note is read once")

    def test_a_failed_install_says_so_with_the_code_and_the_version(self):
        self.write("5")
        said = updateflow.take_failed_update(self.config_path)
        self.assertIn("did not finish", said)
        self.assertIn("5", said)
        self.assertIn(updateflow.__version__, said)
        self.assertIn("Nothing was replaced", said)
        self.assertIn("try again", said)
        self.assertFalse(os.path.exists(updateflow.result_path(self.config_path)))

    def test_it_is_said_once(self):
        self.write("2")
        self.assertTrue(updateflow.take_failed_update(self.config_path))
        self.assertEqual(updateflow.take_failed_update(self.config_path), "")


class UpdateScriptResultTests(unittest.TestCase):
    """The command file writes down what the setup answered, before it comes back."""

    def test_the_answer_is_written_before_the_app_comes_back(self):
        with tempfile.TemporaryDirectory() as folder:
            note = os.path.join(folder, "update-result.txt")
            script = updates.write_update_script(
                folder, r"C:\Temp\setup.exe", r"C:\App\App.exe", result_path=note)
            with open(script, "r", encoding="utf-8", newline="") as handle:
                lines = [line for line in handle.read().split("\r\n") if line.strip()]
        wrote = [i for i, line in enumerate(lines) if note in line]
        started = [i for i, line in enumerate(lines) if line.startswith("start \"\" \"C:\\App")]
        self.assertEqual(len(wrote), 1, lines)
        self.assertLess(wrote[0], started[0], "the answer is written before the app returns")

    def test_no_note_when_there_is_nowhere_to_write_it(self):
        with tempfile.TemporaryDirectory() as folder:
            script = updates.write_update_script(folder, r"C:\Temp\setup.exe", r"C:\App\App.exe")
            with open(script, "r", encoding="utf-8") as handle:
                self.assertNotIn("ERRORLEVEL", handle.read())

    def test_the_install_hands_the_note_path_to_the_script(self):
        with tempfile.TemporaryDirectory():
            launched = []

            def downloader(_url, target, _size, progress=None):
                with open(target, "wb") as handle:
                    handle.write(b"MZ" + b"\0" * 10)
                return target

            note = "/tmp/does-not-need-to-exist/update-result.txt"
            with mock.patch.object(updates, "can_install_here", return_value=True), \
                    mock.patch.object(updates, "restart_target",
                                      return_value=r"C:\App\App.exe"):
                updates.apply_update("https://example.invalid/x.exe", "x.exe", 12,
                                     launcher=launched.append, downloader=downloader,
                                     result_path=note)
            with open(launched[0], "r", encoding="utf-8") as handle:
                self.assertIn(note, handle.read())
