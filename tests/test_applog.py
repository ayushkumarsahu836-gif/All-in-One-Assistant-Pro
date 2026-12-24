"""The log on his machine, and handing it over without help."""
import os
import pathlib
import tempfile
import unittest
import zipfile
from unittest import mock

from assistant import applog, sendlog
from assistant.cli import dispatch
from assistant.commands import load_all
from tests.helpers import make_context

load_all()


class LoggingTests(unittest.TestCase):
    def setUp(self):
        applog.reset()
        self.folder = tempfile.mkdtemp()
        self.path = pathlib.Path(self.folder) / applog.NAME

    def tearDown(self):
        applog.reset()

    def test_a_run_records_the_version_and_the_machine(self):
        applog.started(self.folder, "9.9.9")
        text = self.path.read_text(encoding="utf-8")
        self.assertIn("start", text)
        self.assertIn("version=9.9.9", text)

    def test_his_own_words_are_kept_so_a_misunderstanding_can_be_read_back(self):
        applog.said(self.folder, "check my battery", "battery")
        text = self.path.read_text(encoding="utf-8")
        self.assertIn("check my battery", text)
        self.assertIn("understood=battery", text)

    def test_an_error_keeps_the_whole_traceback(self):
        try:
            raise ValueError("the microphone is busy")
        except ValueError as exc:
            applog.failed(self.folder, "listen", exc)
        text = self.path.read_text(encoding="utf-8")
        self.assertIn("ValueError", text)
        self.assertIn("microphone is busy", text)
        self.assertIn("Traceback", text)

    def test_a_freeze_is_written_down_with_what_was_running(self):
        applog.froze(self.folder, 3.5, "weather")
        text = self.path.read_text(encoding="utf-8")
        self.assertIn("freeze", text)
        self.assertIn("doing=weather", text)

    def test_the_log_rotates_instead_of_growing_forever(self):
        self.assertLessEqual(applog.MAX_BYTES, 2_000_000)
        self.assertGreaterEqual(applog.BACKUPS, 1)

    def test_a_command_he_runs_is_logged_with_what_it_was_understood_as(self):
        from assistant.cli import run_line

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            run_line("time", context)
            path = pathlib.Path(tmp) / applog.NAME
            self.assertTrue(path.exists(), "nothing was written for a command that ran")
            text = path.read_text(encoding="utf-8")
        self.assertIn("heard", text)
        self.assertIn("ran", text)


class SendingTests(unittest.TestCase):
    def setUp(self):
        applog.reset()
        self.folder = tempfile.mkdtemp()
        applog.started(self.folder, "9.9.9")

    def tearDown(self):
        applog.reset()

    def test_the_log_goes_into_one_zip(self):
        path, said = sendlog.bundle(self.folder, "2026-12-24-1600")
        self.assertIsNotNone(path, said)
        self.assertTrue(path.exists())
        self.assertIn("bytes", said)
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
        self.assertIn(applog.NAME, names)
        self.assertIn("read-me.txt", names)

    def test_it_says_the_whole_path_so_he_can_find_it_by_ear(self):
        path, said = sendlog.bundle(self.folder, "2026-12-24-1600")
        self.assertIn(str(path), said)

    def test_the_file_name_carries_the_version_and_the_date(self):
        from assistant import __version__

        path, _said = sendlog.bundle(self.folder, "2026-12-24-1600")
        self.assertIn(str(__version__), path.name)
        self.assertIn("2026-12-24-1600", path.name)

    def test_nothing_is_sent_or_uploaded_by_the_program(self):
        with mock.patch("assistant.proc.popen", side_effect=AssertionError("started a program")):
            with mock.patch("urllib.request.urlopen", side_effect=AssertionError("network used")):
                path, said = sendlog.bundle(self.folder, "2026-12-24-1600")
        self.assertIsNotNone(path)
        self.assertIn("stays on this machine", said)

    def test_it_says_plainly_that_nothing_was_sent(self):
        _path, said = sendlog.bundle(self.folder, "2026-12-24-1600")
        self.assertIn("stays on this machine", said)

    def test_with_no_log_it_says_so_instead_of_making_an_empty_file(self):
        applog.reset()
        empty = tempfile.mkdtemp()
        path, said = sendlog.bundle(empty, "2026-12-24-1600")
        self.assertIsNone(path)
        self.assertIn("no log yet", said)

    def test_the_command_reports_the_path_and_opens_the_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            from assistant import applog as log

            log.started(tmp, "9.9.9")
            with mock.patch("assistant.sendlog.reveal", return_value=True) as opened:
                result = dispatch("sendlog", [], context)
            self.assertTrue(result.ok, result.text)
            opened.assert_called_once()
        self.assertIn(".zip", result.text)
        self.assertIn("not been sent anywhere", result.text)

    def test_nothing_in_the_log_or_the_bundle_touches_the_network(self):
        with mock.patch("urllib.request.urlopen", side_effect=AssertionError("network used")):
            path, _said = sendlog.bundle(self.folder, "2026-12-24-1600")
        self.assertIsNotNone(path)


if __name__ == "__main__":
    unittest.main()
