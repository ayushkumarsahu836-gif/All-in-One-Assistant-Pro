"""No child process may ever open a window on Windows, and none may use a shell."""
import pathlib
import sys
import unittest
from unittest import mock

from assistant import proc

ROOT = pathlib.Path(__file__).resolve().parent.parent


class HiddenWindowTests(unittest.TestCase):
    def test_the_windows_flags_are_set_when_windows_is_simulated(self):
        class FakeStartupInfo:
            def __init__(self):
                self.dwFlags = 0
                self.wShowWindow = 1

        with mock.patch.object(proc.sys, "platform", "win32"), \
             mock.patch.object(proc.subprocess, "STARTUPINFO", FakeStartupInfo, create=True), \
             mock.patch.object(proc.subprocess, "STARTF_USESHOWWINDOW", 1, create=True), \
             mock.patch.object(proc.subprocess, "SW_HIDE", 0, create=True), \
             mock.patch.object(proc.subprocess, "CREATE_NO_WINDOW", 0x08000000, create=True), \
             mock.patch.object(proc.subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200, create=True):
            kwargs = proc.hidden_window_kwargs()
        self.assertTrue(kwargs["creationflags"] & 0x08000000)
        self.assertTrue(kwargs["startupinfo"].dwFlags & 1)
        self.assertEqual(kwargs["startupinfo"].wShowWindow, 0)

    @unittest.skipIf(sys.platform.startswith("win"), "on Windows the flags are the point")
    def test_nothing_is_passed_off_windows(self):
        self.assertEqual(proc.hidden_window_kwargs(), {})

    def test_powershell_is_asked_for_no_window_and_no_profile(self):
        seen = {}

        def fake_run(command, **kwargs):
            seen["command"] = command
            seen["kwargs"] = kwargs
            return mock.Mock(returncode=0, stdout="", stderr="")

        with mock.patch.object(proc, "_powershell_path", return_value="powershell"), \
             mock.patch.object(proc, "run", side_effect=fake_run):
            proc.powershell("Get-Date", timeout=5, capture_output=True, text=True)
        self.assertIn("-WindowStyle", seen["command"])
        self.assertIn("Hidden", seen["command"])
        self.assertIn("-NonInteractive", seen["command"])


class NoStraySubprocessTests(unittest.TestCase):
    """The rule has to hold everywhere, so this reads the source, not one call."""

    def test_no_module_calls_subprocess_directly(self):
        offenders = []
        for path in sorted((ROOT / "assistant").rglob("*.py")):
            if path.name == "proc.py":
                continue
            text = path.read_text(encoding="utf-8")
            for number, line in enumerate(text.splitlines(), start=1):
                stripped = line.strip()
                if stripped.startswith("#"):
                    continue
                if "subprocess.run(" in line or "subprocess.Popen(" in line \
                        or "subprocess.call(" in line or "os.system(" in line \
                        or "shell=True" in line:
                    offenders.append(str(path.relative_to(ROOT)) + ":" + str(number))
        self.assertEqual(offenders, [], "these start a process outside assistant/proc.py: "
                         + ", ".join(offenders))
