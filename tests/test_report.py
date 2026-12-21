"""Tests for the problem report."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from assistant import __version__
from assistant.cli import dispatch, run_line
from assistant.commands import report_cmd
from tests.helpers import make_context


class ReportTests(unittest.TestCase):
    def test_it_names_the_version_and_the_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("report", [], context)
        self.assertTrue(result.ok, result.text)
        self.assertIn(__version__, result.text)
        self.assertIn("/issues", result.text)

    def test_it_includes_what_was_typed_and_heard(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            run_line("calc 2 + 2", context)
            result = run_line("report", context)
        self.assertIn("What I typed: calc 2 + 2", result.text)
        self.assertIn("What I heard: 2 + 2 = 4", result.text)

    def test_the_home_folder_is_shortened(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch.object(report_cmd.Path, "home", return_value=Path(tmp)):
                result = dispatch("report", [], context)
        self.assertIn("%USERPROFILE%", result.text)
        self.assertNotIn(str(tmp) + "/config.json", result.text)

    def test_it_says_when_the_error_log_is_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("report", [], context)
        self.assertIn("error log is empty", result.text)

    def test_it_includes_the_last_lines_of_the_error_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            log = Path(context.config.path).parent / "errors.log"
            log.parent.mkdir(parents=True, exist_ok=True)
            log.write_text("2026-12-21T10:00:00  boom\nRuntimeError: everything is on fire\n")
            result = dispatch("report", [], context)
        self.assertIn("everything is on fire", result.text)

    def test_it_saves_a_copy_beside_the_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("report", [], context)
            saved = Path(context.config.path).parent / "problem-report.txt"
            self.assertTrue(saved.exists())
            self.assertIn("problem report", saved.read_text(encoding="utf-8"))
        self.assertIn("problem-report.txt", result.text)

    def test_it_says_which_checks_are_not_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("report", [], context)
        self.assertIn("Checks worth knowing", result.text)

    def test_a_very_long_answer_is_shortened(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.last_answer = None
            run_line("count " + "word " * 200, context)
            result = run_line("report", context)
        self.assertIn("...", result.text)

    def test_it_never_contains_the_network_address(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("report", [], context)
        self.assertNotIn("address is", result.text)

    def test_the_spoken_part_is_short(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("report", [], context)
        self.assertLess(len(result.spoken), 200)


if __name__ == "__main__":
    unittest.main()
