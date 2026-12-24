"""Finding a program that is really installed, and saying so honestly.

The defect this covers: Microsoft Word was installed, and the assistant said it
was not, because it only ever looked on the PATH. Office puts nothing on the
PATH, so an installed Word was reported missing.
"""
import os
import unittest
from unittest import mock

from assistant import winutil
from assistant.commands import apps, load_all
from assistant.cli import dispatch
from tests.helpers import make_context

load_all()

WORD = r"C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE"
SHORTCUT = r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs\Word.lnk"


class FindingTests(unittest.TestCase):
    def test_an_exact_path_that_exists_is_used_as_given(self):
        with mock.patch.object(os.path, "exists", return_value=True):
            self.assertEqual(winutil.find_program("/opt/thing/program"), "/opt/thing/program")

    def test_the_path_is_tried_before_anything_else(self):
        with mock.patch("shutil.which", return_value="/usr/bin/found"), \
             mock.patch.object(winutil, "from_registry", return_value=WORD):
            self.assertEqual(winutil.find_program("found"), "/usr/bin/found")

    def test_the_registry_answers_for_a_program_the_path_does_not_know(self):
        # This is the Word case: nothing on the PATH, an entry in App Paths.
        with mock.patch("shutil.which", return_value=None), \
             mock.patch.object(winutil, "from_registry", return_value=WORD), \
             mock.patch.object(winutil, "from_start_menu", return_value="") as menu:
            self.assertEqual(winutil.find_program("winword"), WORD)
        menu.assert_not_called()

    def test_the_start_menu_shortcut_is_next(self):
        with mock.patch("shutil.which", return_value=None), \
             mock.patch.object(winutil, "from_registry", return_value=""), \
             mock.patch.object(winutil, "from_start_menu", return_value=SHORTCUT):
            self.assertEqual(winutil.find_program("word"), SHORTCUT)

    def test_the_usual_folder_is_last(self):
        with mock.patch("shutil.which", return_value=None), \
             mock.patch.object(winutil, "from_registry", return_value=""), \
             mock.patch.object(winutil, "from_start_menu", return_value=""), \
             mock.patch.object(winutil, "from_usual_folders", return_value=WORD):
            self.assertEqual(winutil.find_program("word"), WORD)

    def test_a_program_that_is_really_absent_is_empty(self):
        with mock.patch("shutil.which", return_value=None), \
             mock.patch.object(winutil, "from_registry", return_value=""), \
             mock.patch.object(winutil, "from_start_menu", return_value=""), \
             mock.patch.object(winutil, "from_usual_folders", return_value=""):
            self.assertEqual(winutil.find_program("nothing-like-this"), "")

    def test_names_are_matched_without_case_or_spaces(self):
        self.assertEqual(winutil._norm("Microsoft Word"), "microsoftword")
        self.assertEqual(winutil._norm("winword.exe"), "winwordexe")

    def test_the_reason_says_where_it_was_found(self):
        with mock.patch("shutil.which", return_value="/usr/bin/found"):
            self.assertEqual(winutil.how_it_was_found("found"), "on the PATH")


class OpeningTests(unittest.TestCase):
    def test_an_installed_word_is_opened_from_where_it_really_is(self):
        with mock.patch("assistant.winutil.is_windows", return_value=True), \
             mock.patch.object(winutil, "find_program", side_effect=lambda n: WORD if "winword" in n.lower() or n.lower() == "word" else ""), \
             mock.patch.object(winutil, "start_process", return_value=(True, "Started")) as started:
            worked, said = apps.open_app("word")
        self.assertTrue(worked, said)
        self.assertIn("Microsoft Word", said)
        self.assertEqual(started.call_args[0][0], [WORD])

    def test_a_program_the_fixed_list_does_not_name_is_still_looked_for(self):
        with mock.patch("assistant.winutil.is_windows", return_value=True), \
             mock.patch.object(winutil, "find_program", side_effect=lambda n: WORD if n.lower() == "winword" else ""), \
             mock.patch.object(winutil, "start_process", return_value=(True, "Started")) as started:
            worked, said = apps.open_app("winword")
        self.assertTrue(worked, said)
        started.assert_called_once_with([WORD])

    def test_a_shortcut_is_opened_the_way_a_person_opens_it(self):
        with mock.patch("assistant.winutil.is_windows", return_value=True), \
             mock.patch.object(winutil, "find_program", side_effect=lambda n: SHORTCUT if n.lower() == "word" else ""), \
             mock.patch("os.startfile", create=True) as clicked:
            worked, said = apps.open_app("word")
        self.assertTrue(worked, said)
        clicked.assert_called_once_with(SHORTCUT)

    def test_the_failure_never_says_the_program_is_not_installed(self):
        with mock.patch("assistant.winutil.is_windows", return_value=True), \
             mock.patch.object(winutil, "find_program", return_value=""):
            worked, said = apps.open_app("word")
        self.assertFalse(worked)
        self.assertNotIn("not installed", said)
        self.assertIn("Microsoft Word", said)
        self.assertIn("PATH", said)
        self.assertIn("Start Menu", said)

    def test_a_missing_program_is_named_in_the_message(self):
        with mock.patch("assistant.winutil.is_windows", return_value=True), \
             mock.patch.object(winutil, "find_program", return_value=""):
            _worked, said = apps.open_app("blender")
        self.assertIn("blender", said)
        self.assertNotIn("not installed", said)

    def test_a_program_that_is_found_but_will_not_start_says_so(self):
        with mock.patch("assistant.winutil.is_windows", return_value=True), \
             mock.patch.object(winutil, "find_program", return_value=WORD), \
             mock.patch.object(winutil, "start_process", return_value=(False, "access is denied")):
            worked, said = apps.open_app("word")
        self.assertFalse(worked)
        self.assertIn("could not start", said.lower())
        self.assertIn("access is denied", said)

    def test_start_process_does_not_claim_a_missing_program_is_not_installed(self):
        with mock.patch("assistant.proc.popen", side_effect=FileNotFoundError()):
            worked, said = winutil.start_process(["winword"])
        self.assertFalse(worked)
        self.assertNotIn("not installed", said)
        self.assertIn("winword", said)


class ListingTests(unittest.TestCase):
    def test_the_list_says_what_is_actually_here(self):
        def found(name):
            return WORD if "winword" in name.lower() or name.lower() == "word" else ""

        with mock.patch("assistant.winutil.is_windows", return_value=True), \
             mock.patch.object(winutil, "find_program", side_effect=found):
            with __import__("tempfile").TemporaryDirectory() as tmp:
                context, _output, _scripted = make_context(tmp)
                result = dispatch("apps", [], context)
        self.assertIn("Found on this machine:", result.text)
        self.assertIn("word", result.text)
        self.assertIn("Not found on this machine:", result.text)

    def test_off_windows_the_list_says_why_it_cannot_check(self):
        # Asked on purpose with Windows switched off, so the test says the same
        # thing on every machine the suite runs on.
        with mock.patch("assistant.winutil.is_windows", return_value=False), \
             __import__("tempfile").TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("apps", [], context)
        self.assertIn("needs Windows", result.text)


if __name__ == "__main__":
    unittest.main()
