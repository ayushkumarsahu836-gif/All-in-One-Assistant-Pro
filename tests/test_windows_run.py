"""Run the app itself, for real, on the machine the tests are running on.

The build workflow runs this suite before it builds anything, so on the Windows
runner the packaged exe does not exist yet. What this does is run the app on
that machine anyway: the built exe when one is there, and otherwise the same
entry point with the same interpreter, which is the same code the exe carries.
It is skipped everywhere except Windows, so the other platforms keep their own
fast suites.
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

#: Where a built exe may be found, in the order worth trying.
CANDIDATES = (
    ROOT / "dist" / "All-in-One-Assistant-Pro.exe",
    ROOT / "All-in-One-Assistant-Pro.exe",
)


def _runner():
    """What to run: the built exe when it is there, else the entry point."""
    for path in CANDIDATES:
        if path.exists():
            return [str(path)]
    return [sys.executable, str(ROOT / "main.py")]


@unittest.skipUnless(os.name == "nt", "this runs the app on Windows itself")
class WindowsRunTests(unittest.TestCase):
    def test_the_app_starts_and_prints_help(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ)
            env["APPDATA"] = tmp
            done = subprocess.run(_runner() + ["--no-speech", "help"],
                                  cwd=str(ROOT), capture_output=True, text=True,
                                  timeout=180, env=env)
        self.assertEqual(done.returncode, 0, done.stderr[-800:])
        self.assertIn("All-in-One Assistant Pro", done.stdout)

    def test_the_app_lists_its_models(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ)
            env["APPDATA"] = tmp
            done = subprocess.run(_runner() + ["--no-speech", "models"],
                                  cwd=str(ROOT), capture_output=True, text=True,
                                  timeout=180, env=env)
        self.assertEqual(done.returncode, 0, done.stderr[-800:])
        self.assertIn("Generation models", done.stdout)


if __name__ == "__main__":
    unittest.main()
