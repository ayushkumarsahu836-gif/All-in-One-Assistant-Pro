"""The install command: what it will run, and the yes it needs every time."""
from __future__ import annotations

import pathlib
import tempfile
import unittest

from assistant.commands import install_cmd as install
from assistant.commands import load_all
from assistant import skills
from tests.helpers import make_context, needs_posix

load_all()


def script(folder: pathlib.Path, name: str, body: str) -> pathlib.Path:
    path = folder / name
    path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    return path


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.folder = pathlib.Path(tempfile.mkdtemp())

    def test_a_shell_script_runs_through_the_shell(self):
        path = script(self.folder, "thing.sh", "echo hi\n")
        command, sentence = install.plan(str(path), windows=False)
        self.assertEqual(command, ["/bin/sh", str(path.resolve())])
        self.assertIn("shell", sentence)

    def test_a_debian_package_goes_to_dpkg(self):
        path = self.folder / "thing.deb"
        path.write_bytes(b"not a real package")
        command, _ = install.plan(str(path), windows=False)
        self.assertEqual(command[0], "dpkg")

    def test_a_windows_installer_is_refused_here(self):
        path = self.folder / "setup.exe"
        path.write_bytes(b"MZ")
        with self.assertRaises(install.InstallError) as caught:
            install.plan(str(path), windows=False)
        self.assertIn("not Windows", str(caught.exception))

    def test_a_windows_installer_is_planned_on_windows(self):
        path = self.folder / "setup.exe"
        path.write_bytes(b"MZ")
        command, _ = install.plan(str(path), windows=True)
        self.assertEqual(command, [str(path.resolve())])

    def test_an_msi_goes_through_msiexec(self):
        path = self.folder / "thing.msi"
        path.write_bytes(b"MZ")
        command, _ = install.plan(str(path), windows=True)
        self.assertEqual(command[:2], ["msiexec", "/i"])

    def test_a_disk_image_is_refused_with_the_reason(self):
        path = self.folder / "thing.dmg"
        path.write_bytes(b"x")
        with self.assertRaises(install.InstallError) as caught:
            install.plan(str(path), windows=False)
        self.assertIn("mounted", str(caught.exception))

    def test_an_archive_is_not_an_installer(self):
        path = self.folder / "thing.zip"
        path.write_bytes(b"PK")
        with self.assertRaises(install.InstallError):
            install.plan(str(path), windows=False)

    def test_an_unknown_extension_says_what_it_can_run(self):
        path = self.folder / "thing.xyz"
        path.write_bytes(b"x")
        with self.assertRaises(install.InstallError) as caught:
            install.plan(str(path), windows=False)
        self.assertIn(".exe", str(caught.exception))

    def test_a_missing_file_is_not_guessed_at(self):
        with self.assertRaises(install.InstallError) as caught:
            install.plan(str(self.folder / "not-here.exe"), windows=True)
        self.assertIn("no file", str(caught.exception))

    def test_a_folder_is_not_an_installer(self):
        with self.assertRaises(install.InstallError) as caught:
            install.plan(str(self.folder), windows=False)
        self.assertIn("folder", str(caught.exception))

    def test_an_empty_file_is_refused(self):
        path = self.folder / "empty.sh"
        path.write_bytes(b"")
        with self.assertRaises(install.InstallError) as caught:
            install.plan(str(path), windows=False)
        self.assertIn("empty", str(caught.exception))

    def test_nothing_from_the_skills_staging_folder_runs(self):
        config = self.folder / "config" / "config.json"
        config.parent.mkdir(parents=True)
        staging = skills.staging_dir(config)
        staging.mkdir(parents=True, exist_ok=True)
        staged = staging / "helper.sh"
        staged.write_text("#!/bin/sh\necho hi\n", encoding="utf-8")
        with self.assertRaises(install.InstallError) as caught:
            install.plan(str(staged), windows=False, config_path=config)
        self.assertIn("staging", str(caught.exception))

    def test_the_description_shows_the_line_it_would_run(self):
        path = script(self.folder, "thing.sh", "echo hi\n")
        command, sentence = install.plan(str(path), windows=False)
        text = install.describe(str(path), command, sentence)
        self.assertIn("SHA-256:", text)
        self.assertIn("It will run: /bin/sh " + str(path.resolve()), text)
        self.assertIn("Nothing is undone", text)
        self.assertIn("bytes", text)

    def test_the_size_is_read_in_words(self):
        self.assertEqual(install.human_size(12), "12 bytes")
        self.assertEqual(install.human_size(2048), "2.0 KB")
        self.assertEqual(install.human_size(5 * 1024 * 1024), "5.0 MB")


@needs_posix
class RunningTests(unittest.TestCase):
    def setUp(self):
        self.folder = pathlib.Path(tempfile.mkdtemp())
        self.marker = self.folder / "ran.txt"

    def test_a_typed_install_runs_the_file_once(self):
        path = script(self.folder, "thing.sh", "echo ran > " + str(self.marker) + "\n")
        context, output, _ = make_context(self.folder / "config", answers=["INSTALL"])
        result = install.cmd_install(context, [str(path)])
        self.assertTrue(self.marker.exists())
        self.assertIn("reported success", result.text)
        self.assertIn("It will run:", "\n".join(output))

    def test_a_plain_yes_is_not_enough(self):
        path = script(self.folder, "thing.sh", "echo ran > " + str(self.marker) + "\n")
        context, _, _ = make_context(self.folder / "config", answers=["yes"])
        result = install.cmd_install(context, [str(path)])
        self.assertFalse(self.marker.exists())
        self.assertIn("Nothing was run", result.text)

    def test_no_answer_at_all_runs_nothing(self):
        path = script(self.folder, "thing.sh", "echo ran > " + str(self.marker) + "\n")
        context, _, _ = make_context(self.folder / "config", answers=[])
        result = install.cmd_install(context, [str(path)])
        self.assertFalse(self.marker.exists())
        self.assertIn("Nothing was run", result.text)

    def test_a_failing_installer_reports_its_code_and_output(self):
        path = script(self.folder, "thing.sh", "echo it broke >&2\nexit 4\n")
        context, _, _ = make_context(self.folder / "config", answers=["INSTALL"])
        result = install.cmd_install(context, [str(path)])
        self.assertIn("code 4", result.text)
        self.assertIn("it broke", result.text)

    def test_the_word_install_is_asked_for_every_time(self):
        path = script(self.folder, "thing.sh", "echo ran > " + str(self.marker) + "\n")
        context, _, scripted = make_context(self.folder / "config", answers=["INSTALL", "INSTALL"])
        install.cmd_install(context, [str(path)])
        first = list(scripted.prompts)
        install.cmd_install(context, [str(path)])
        self.assertEqual(len(first), 1)
        self.assertIn("INSTALL", first[0])
        self.assertEqual(len(scripted.prompts), 2)

    def test_no_path_means_a_question_not_a_guess(self):
        context, _, _ = make_context(self.folder / "config", answers=[])
        result = install.cmd_install(context, [])
        self.assertIn("Which installer", result.text)

    def test_nothing_in_the_command_goes_through_a_shell(self):
        source = pathlib.Path(install.__file__).read_text(encoding="utf-8")
        self.assertNotIn("shell=True", source)
        self.assertNotIn("os.system", source)
        self.assertNotIn("eval(", source)


if __name__ == "__main__":
    unittest.main()
