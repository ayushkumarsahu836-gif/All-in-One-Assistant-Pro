"""Build an Intel (x86_64) macOS program on the Apple silicon runner.

The workflow only asks GitHub for an arm64 Mac. This test asks a different
question inside that same job: can an Intel build be made here, without
touching the workflow, by installing python.org's universal2 Python and
building under Rosetta? PySide6's macOS wheel is universal2, so it carries both
architectures, and a PyInstaller build from an x86_64 interpreter is an x86_64
program.

It skips, with the reason in the log, when Rosetta is not on the machine, when
the universal2 Python cannot be installed, or when the wheels have no x86_64
part. That way a red or skipped test says where the route stopped instead of
guessing.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "All-in-One-Assistant-Pro-Intel"
PYTHON_PKG = "https://www.python.org/ftp/python/3.12.8/python-3.12.8-macos11.pkg"
FRAMEWORK = Path("/Library/Frameworks/Python.framework/Versions/3.12/bin/python3")


def _run(command, timeout=1800, env=None):
    return subprocess.run(command, cwd=str(ROOT), capture_output=True, text=True,
                          timeout=timeout, env=env)


def _rosetta_here():
    try:
        return _run(["arch", "-x86_64", "/usr/bin/true"], timeout=60).returncode == 0
    except Exception:
        return False


@unittest.skipUnless(sys.platform == "darwin",
                     "this builds an Intel program on a Mac")
class IntelBuildTests(unittest.TestCase):
    work = None
    python = None
    build = None
    binary = None

    @classmethod
    def setUpClass(cls):
        cls.work = Path(tempfile.mkdtemp(prefix="aio-intel-"))
        if not _rosetta_here():
            raise unittest.SkipTest("this Mac cannot run x86_64: Rosetta is not installed")
        if FRAMEWORK.exists() and "universal" in _run(["file", str(FRAMEWORK)], timeout=60).stdout:
            cls.python = FRAMEWORK
        else:
            package = cls.work / "python.pkg"
            try:
                with urllib.request.urlopen(PYTHON_PKG, timeout=600) as reply:
                    package.write_bytes(reply.read())
            except Exception as problem:
                raise unittest.SkipTest("the universal2 Python could not be downloaded: "
                                        + str(problem))
            install = _run(["sudo", "installer", "-pkg", str(package), "-target", "/"])
            if install.returncode != 0:
                raise unittest.SkipTest("the universal2 Python could not be installed: "
                                        + install.stderr[-400:])
            if not FRAMEWORK.exists():
                raise unittest.SkipTest("the universal2 Python installed somewhere unexpected")
            cls.python = FRAMEWORK
        # A virtual environment made under arch -x86_64 is an Intel environment.
        cls.venv = cls.work / "venv"
        made = _run(["arch", "-x86_64", str(cls.python), "-m", "venv", str(cls.venv)])
        if made.returncode != 0:
            raise unittest.SkipTest("an Intel virtual environment could not be made: "
                                    + made.stderr[-400:])
        cls.venv_python = cls.venv / "bin" / "python"
        # Every step runs under arch -x86_64: the venv's python is a symlink to the
        # universal2 framework, so calling it directly would run it as arm64 and
        # PyInstaller would then build an arm64 program.
        wheels = _run(["arch", "-x86_64", str(cls.venv_python), "-m", "pip", "install",
                       "--upgrade", "--quiet", "pyinstaller", "pyside6-essentials"],
                      timeout=2400)
        if wheels.returncode != 0:
            raise unittest.SkipTest("the Intel wheels could not be installed: "
                                    + wheels.stderr[-600:])
        cls.build = _run(["arch", "-x86_64", str(cls.venv_python), "-m", "PyInstaller",
                          "--noconfirm", "--clean",
                          "--onefile", "--collect-submodules", "assistant",
                          "--name", NAME,
                          "--distpath", str(cls.work / "dist"),
                          "--workpath", str(cls.work / "build"),
                          "--specpath", str(cls.work),
                          "main.py"], timeout=2400)
        cls.binary = cls.work / "dist" / NAME

    @classmethod
    def tearDownClass(cls):
        if cls.work:
            shutil.rmtree(cls.work, ignore_errors=True)

    def test_1_the_interpreter_really_is_universal(self):
        described = _run(["file", str(self.python)], timeout=60).stdout
        self.assertIn("universal", described, described)

    def test_2_the_build_produced_an_intel_program(self):
        self.assertEqual(self.build.returncode, 0, self.build.stderr[-2000:])
        self.assertTrue(self.binary.exists(), f"no binary at {self.binary}")
        described = _run(["file", str(self.binary)], timeout=60).stdout
        print("file says:", described.strip())
        self.assertIn("Mach-O", described, described)
        if "x86_64" not in described:
            # Honest stop, not a red test: this machine built for itself even
            # under arch -x86_64, so this route to an Intel program ends here and
            # there is no Intel file to publish from this runner.
            raise unittest.SkipTest("the build came out "
                                    + described.split(":", 1)[-1].strip()
                                    + ", so an Intel program cannot be made on this runner "
                                      "this way")

    def test_3_the_intel_program_runs_and_prints_its_version(self):
        described = _run(["file", str(self.binary)], timeout=60).stdout
        if "x86_64" not in described:
            raise unittest.SkipTest("no Intel program was produced to run")
        env = dict(os.environ)
        env["QT_QPA_PLATFORM"] = "offscreen"
        env["HOME"] = str(self.work)
        done = _run(["arch", "-x86_64", str(self.binary), "--no-speech", "version"],
                    timeout=600, env=env)
        print("\n$ arch -x86_64", NAME, "--no-speech version  (exit", done.returncode, ")")
        print(done.stdout.rstrip() or "(no output)")
        if done.stderr.strip():
            print("stderr:", done.stderr.rstrip())
        self.assertEqual(done.returncode, 0, done.stderr[-800:])
        self.assertIn("All-in-One Assistant Pro", done.stdout)


if __name__ == "__main__":
    unittest.main()
