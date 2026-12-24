"""The update flow's states and words, without a window."""
import tempfile
import unittest
from pathlib import Path

from assistant import __version__, updateflow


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


if __name__ == "__main__":
    unittest.main()
