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
            with mock.patch.object(applog, "folder_for", return_value=pathlib.Path(tmp)):
                run_line("time", context)
            path = pathlib.Path(tmp) / applog.NAME
            self.assertTrue(path.exists(), "nothing was written for a command that ran")
            text = path.read_text(encoding="utf-8")
        self.assertIn("heard", text)
        self.assertIn("ran", text)


class ContinuousRecordingTests(unittest.TestCase):
    """The log is written as things happen, so a kill cannot lose the last line."""

    def test_only_he_can_read_the_log_and_its_folder(self):
        import stat

        with tempfile.TemporaryDirectory() as home:
            with mock.patch.dict(os.environ, {"HOME": home, "USERPROFILE": home}):
                folder = applog.folder_for()
                applog.started(folder, "9.9.9")
                if os.name != "nt":
                    folder_mode = stat.S_IMODE(os.stat(folder).st_mode)
                    file_mode = stat.S_IMODE(os.stat(applog.log_path(folder)).st_mode)
                    self.assertEqual(folder_mode, 0o700)
                    self.assertEqual(file_mode, 0o600)

    def test_the_log_folder_is_plainly_named_and_made_at_first_use(self):
        with tempfile.TemporaryDirectory() as home:
            with mock.patch.dict(os.environ, {"HOME": home, "USERPROFILE": home}):
                folder = applog.folder_for()
                self.assertTrue(folder.is_dir(), "the log folder was not made")
                self.assertEqual(folder.name, "All-in-One-Assistant-Logs")
                self.assertEqual(folder.parent, pathlib.Path(home))

    def test_a_process_killed_outright_leaves_its_last_lines_on_disk(self):
        # The real test of "written as it happens": a failure is provoked, then
        # the process is killed with no chance to tidy up, and the file on disk
        # must already hold the failure.
        import subprocess
        import sys

        with tempfile.TemporaryDirectory() as home:
            script = (
                "import os, sys\n"
                "sys.path.insert(0, " + repr(str(pathlib.Path(__file__).resolve().parent.parent)) + ")\n"
                "from assistant import applog\n"
                "folder = applog.folder_for()\n"
                "applog.started(folder, '6.6.22')\n"
                "applog.said(folder, 'check my battery', 'battery')\n"
                "try:\n"
                "    raise RuntimeError('the microphone is busy')\n"
                "except RuntimeError as exc:\n"
                "    applog.failed(folder, 'listen', exc)\n"
                "os._exit(9)\n"
            )
            environment = dict(os.environ)
            environment["HOME"] = home
            environment["USERPROFILE"] = home
            finished = subprocess.run([sys.executable, "-c", script], env=environment,
                                      capture_output=True, text=True, timeout=60)
            self.assertEqual(finished.returncode, 9, finished.stderr)
            log_file = pathlib.Path(home) / "All-in-One-Assistant-Logs" / applog.NAME
            self.assertTrue(log_file.exists(), "no log on disk after the process was killed")
            text = log_file.read_text(encoding="utf-8")
            self.assertIn("start", text)
            self.assertIn("check my battery", text)
            self.assertIn("microphone is busy", text)
            self.assertIn("Traceback", text)

    def test_sendlog_only_collects_what_is_already_there(self):
        # Pressing the button must not be what starts the recording: with an
        # empty folder it says there is no log rather than making one.
        applog.reset()
        with tempfile.TemporaryDirectory() as home:
            with mock.patch.dict(os.environ, {"HOME": home, "USERPROFILE": home}):
                folder = applog.folder_for()
                path, said = sendlog.bundle(folder, "2026-12-24-1700")
        self.assertIsNone(path)
        self.assertIn("no log yet", said)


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
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as home:
            context, output, _scripted = make_context(tmp)
            from assistant import applog as log

            with mock.patch.dict(os.environ, {"HOME": home, "USERPROFILE": home}):
                folder = log.folder_for()
                log.started(folder, "9.9.9")
                with mock.patch("assistant.sendlog.reveal", return_value=True) as opened:
                    result = dispatch("sendlog", [], context)
                self.assertTrue(result.ok, result.text)
                opened.assert_called_once()
                # The zip is in the log folder it names, not beside the settings.
                zips = [p for p in folder.iterdir() if p.suffix == ".zip"]
                self.assertTrue(zips, "the zip is not in the log folder: "
                                      + ", ".join(p.name for p in folder.iterdir()))
                self.assertIn(str(zips[0]), result.text)
                self.assertEqual(list(pathlib.Path(tmp).glob("*.zip")), [],
                                 "the zip was written beside the settings")
        self.assertIn("not been sent anywhere", result.text)

    def test_sendlog_finds_a_log_that_is_really_there(self):
        # The bug this covers: sendlog was given the settings folder, so it said
        # "there is no log yet" while a log sat in the log folder on disk.
        applog.reset()
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as home:
            with mock.patch.dict(os.environ, {"HOME": home, "USERPROFILE": home}):
                folder = applog.folder_for()
                applog.started(folder, "9.9.9")
                context, _output, _scripted = make_context(tmp)
                with mock.patch("assistant.sendlog.reveal", return_value=False):
                    result = dispatch("sendlog", [], context)
        self.assertTrue(result.ok, result.text)
        self.assertNotIn("no log yet", result.text)

    def test_nothing_in_the_log_or_the_bundle_touches_the_network(self):
        with mock.patch("urllib.request.urlopen", side_effect=AssertionError("network used")):
            path, _said = sendlog.bundle(self.folder, "2026-12-24-1600")
        self.assertIsNotNone(path)


if __name__ == "__main__":
    unittest.main()


class WhereTheZipLandsTests(unittest.TestCase):
    """The zip must land where the log is, not where the settings are."""

    def test_the_zip_goes_in_the_log_folder_and_not_the_settings_folder(self):
        applog.reset()
        with tempfile.TemporaryDirectory() as settings, tempfile.TemporaryDirectory() as home:
            with mock.patch.dict(os.environ, {"HOME": home, "USERPROFILE": home}):
                folder = applog.folder_for()
                applog.started(folder, "6.6.23")
                context, _output, _scripted = make_context(settings)
                with mock.patch("assistant.sendlog.reveal", return_value=False):
                    result = dispatch("sendlog", [], context)
                self.assertTrue(result.ok, result.text)
                self.assertEqual([p for p in pathlib.Path(settings).glob("*.zip")], [])
                made = [p for p in folder.glob("*.zip")]
                self.assertEqual(len(made), 1, result.text)
                self.assertIn(str(made[0]), result.text)
                if os.name != "nt":
                    import stat

                    self.assertEqual(stat.S_IMODE(os.stat(made[0]).st_mode), 0o600)


class PhoneStartTests(unittest.TestCase):
    """The phone makes the folder and writes the start line at launch."""

    @unittest.skipUnless(os.path.exists(os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "android", "app", "src", "main", "python",
        "androidbridge.py")), "no phone bridge in this tree")
    def test_the_bridge_calls_the_log_at_start_up(self):
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        text = open(os.path.join(here, "android", "app", "src", "main", "python",
                                 "androidbridge.py"), encoding="utf-8").read()
        self.assertIn("applog.started", text)
        self.assertIn("applog.folder_for", text)
        self.assertIn("0o700", text)
