"""Build the app on this machine and run what it built, on macOS.

The build workflow runs this suite before it builds anything, and until now
nothing anywhere started the program on a Mac: a green macOS job proved it
compiled, nothing more. This closes that gap without touching the workflow
file. It installs PyInstaller if the runner has not got it yet, builds a
one-file binary exactly the way the workflow builds it, and then runs that
binary with commands that need no window, no microphone and no key.

It is skipped everywhere except macOS, so the other platforms keep their fast
suites. On macOS it is the difference between "it built" and "it ran".
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "All-in-One-Assistant-Pro"


def _version():
    """The version the code says it is."""
    text = (ROOT / "assistant" / "__init__.py").read_text(encoding="utf-8")
    found = re.search(r'__version__\s*=\s*"([^"]+)"', text)
    return found.group(1) if found else ""


def _have(module):
    try:
        __import__(module)
        return True
    except Exception:
        return False


@unittest.skipUnless(sys.platform == "darwin",
                     "this builds and runs the app on macOS itself")
class MacRunTests(unittest.TestCase):
    binary = None
    build = None
    tmp = None

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="aio-mac-run-")
        if not _have("PyInstaller"):
            # The workflow installs this later, after the tests, so the test
            # brings its own rather than depending on the order of steps.
            install = subprocess.run(
                [sys.executable, "-m", "pip", "install", "--upgrade",
                 "--quiet", "pyinstaller", "pyside6-essentials"],
                cwd=str(ROOT), capture_output=True, text=True, timeout=1800)
            if install.returncode != 0:
                raise unittest.SkipTest(
                    "PyInstaller could not be installed here: "
                    + install.stderr[-500:])
        cls.build = subprocess.run(
            [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
             "--onefile", "--collect-submodules", "assistant",
             "--name", NAME,
             "--distpath", str(Path(cls.tmp) / "dist"),
             "--workpath", str(Path(cls.tmp) / "build"),
             "--specpath", cls.tmp,
             "main.py"],
            cwd=str(ROOT), capture_output=True, text=True, timeout=2400)
        cls.binary = Path(cls.tmp) / "dist" / NAME

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _run(self, *args):
        env = dict(os.environ)
        env["QT_QPA_PLATFORM"] = "offscreen"
        env["HOME"] = self.tmp
        env.pop("DISPLAY", None)
        done = subprocess.run([str(self.binary), *args], cwd=str(ROOT),
                              capture_output=True, text=True, timeout=600,
                              env=env)
        # Print what the Mac itself said, so the run log carries the proof and
        # not just a green tick.
        print(f"\n$ {NAME} {' '.join(args)}  (on {sys.platform}, "
              f"exit {done.returncode})")
        print(done.stdout.rstrip() or "(no output)")
        if done.stderr.strip():
            print("stderr:", done.stderr.rstrip())
        return done

    def test_1_the_build_produced_a_binary(self):
        self.assertEqual(self.build.returncode, 0, self.build.stderr[-2000:])
        self.assertTrue(self.binary.exists(),
                        f"no binary at {self.binary}")
        self.assertTrue(os.access(self.binary, os.X_OK),
                        "the binary is not executable")

    def test_2_the_packaged_app_prints_its_version(self):
        done = self._run("--no-speech", "version")
        self.assertEqual(done.returncode, 0,
                         f"exit {done.returncode}; stderr: {done.stderr[-800:]}")
        self.assertIn(_version(), done.stdout,
                      f"expected {_version()} in the output: {done.stdout[:400]}")

    def test_3_the_packaged_app_prints_help(self):
        done = self._run("--no-speech", "help")
        self.assertEqual(done.returncode, 0,
                         f"exit {done.returncode}; stderr: {done.stderr[-800:]}")
        self.assertIn("All-in-One Assistant Pro", done.stdout,
                      done.stdout[:400])

    def test_4_the_packaged_app_lists_its_models(self):
        done = self._run("--no-speech", "models")
        self.assertEqual(done.returncode, 0,
                         f"exit {done.returncode}; stderr: {done.stderr[-800:]}")
        self.assertIn("Generation models", done.stdout, done.stdout[:400])

    def test_5_the_published_macos_download_runs_here(self):
        """Run the file people actually download, not one built here.

        The test above builds its own binary. This one fetches the macOS asset
        published for the version in the code, so what runs is the exact file a
        visitor gets from the release page. It is skipped while that asset does
        not exist yet, which is the normal state before a release is published.
        """
        import urllib.error
        import urllib.request

        version = _version()
        url = ("https://github.com/ayushkumarsahu836-gif/"
               "All-in-One-Assistant-Pro/releases/download/v" + version +
               "/All-in-One-Assistant-Pro-" + version + "-macos-arm64")
        target = Path(self.tmp) / "published-macos-arm64"
        try:
            with urllib.request.urlopen(url, timeout=300) as reply:
                target.write_bytes(reply.read())
        except urllib.error.HTTPError as problem:
            if problem.code == 404:
                raise unittest.SkipTest(
                    f"no published macOS file for {version} yet")
            raise
        except Exception as problem:  # no network on a sandboxed runner
            raise unittest.SkipTest(f"could not fetch the published file: {problem}")
        self.assertGreater(target.stat().st_size, 1024 * 1024,
                           "the published file is too small to be the app")
        os.chmod(target, 0o755)
        env = dict(os.environ)
        env["QT_QPA_PLATFORM"] = "offscreen"
        env["HOME"] = self.tmp
        env.pop("DISPLAY", None)
        done = subprocess.run([str(target), "--no-speech", "help"],
                              cwd=str(ROOT), capture_output=True, text=True,
                              timeout=600, env=env)
        print(f"\n$ published {version} macOS download (on {sys.platform}, "
              f"exit {done.returncode})")
        print(done.stdout.rstrip() or "(no output)")
        if done.stderr.strip():
            print("stderr:", done.stderr.rstrip())
        self.assertEqual(done.returncode, 0,
                         f"exit {done.returncode}; stderr: {done.stderr[-800:]}")
        self.assertIn("All-in-One Assistant Pro", done.stdout, done.stdout[:400])


if __name__ == "__main__":
    unittest.main()
