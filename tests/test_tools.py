"""Tests for counting, arithmetic, folders, processes, the network and the to-do list."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from assistant.cli import dispatch
from assistant.commands import tools_cmd
from assistant.commands.tools_cmd import CalcError, find_folder, work_out
from tests.helpers import make_context


class CountTests(unittest.TestCase):
    def test_words_and_characters(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("count", ["one", "two", "three"], context)
        self.assertTrue(result.ok)
        self.assertIn("3 words", result.text)
        self.assertIn("13 characters", result.text)
        self.assertIn("11 without spaces", result.text)

    def test_one_word_is_not_one_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("count", ["hello"], context)
        self.assertIn("1 word,", result.text)

    def test_nothing_to_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("count", [], context)
        self.assertFalse(result.ok)
        self.assertIn("What should I count", result.text)


class CalcTests(unittest.TestCase):
    def test_the_order_of_operations(self):
        self.assertEqual(work_out("2 + 3 * 4"), 14)
        self.assertEqual(work_out("(2 + 3) * 4"), 20)

    def test_division_and_remainder(self):
        self.assertEqual(work_out("10 / 4"), 2.5)
        self.assertEqual(work_out("10 % 3"), 1)

    def test_powers_and_negatives(self):
        self.assertEqual(work_out("2 ** 10"), 1024)
        self.assertEqual(work_out("-5 + 2"), -3)
        self.assertEqual(work_out("-(3 + 4)"), -7)

    def test_dividing_by_zero_is_refused(self):
        with self.assertRaises(CalcError):
            work_out("1 / 0")
        with self.assertRaises(CalcError):
            work_out("1 % 0")

    def test_letters_are_refused(self):
        with self.assertRaises(CalcError) as caught:
            work_out("import os")
        self.assertIn("only numbers", str(caught.exception))

    def test_an_unclosed_bracket_is_refused(self):
        with self.assertRaises(CalcError):
            work_out("(2 + 3")

    def test_nothing_is_refused(self):
        with self.assertRaises(CalcError):
            work_out("   ")

    def test_a_huge_power_is_refused(self):
        with self.assertRaises(CalcError):
            work_out("2 ** 1000")

    def test_the_command_answers_with_the_sum(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("calc", ["12", "*", "8", "+", "3"], context)
        self.assertTrue(result.ok)
        self.assertEqual(result.text, "12 * 8 + 3 = 99")

    def test_the_command_says_why_it_could_not(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("calc", ["1", "/", "0"], context)
        self.assertFalse(result.ok)
        self.assertIn("divides by zero", result.text)

    def test_a_whole_number_has_no_decimal_point(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("calc", ["7", "*", "6"], context)
        self.assertIn("= 42", result.text)


class FolderTests(unittest.TestCase):
    """The home folder is replaced, so these tests look nowhere real."""

    def home_at(self, tmp):
        return mock.patch.object(tools_cmd.Path, "home", return_value=Path(tmp))

    def test_the_common_folder_names_are_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / "Downloads").mkdir()
            (home / "Documents").mkdir()
            with self.home_at(tmp):
                self.assertEqual(find_folder("downloads"), home / "Downloads")
                self.assertEqual(find_folder("Documents"), home / "Documents")
                self.assertIsNone(find_folder("nothing here"))

    def test_the_home_folder_itself(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.home_at(tmp):
                self.assertEqual(find_folder("home"), Path(tmp))

    def test_a_missing_folder_lists_what_is_there(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "Downloads").mkdir()
            with self.home_at(tmp):
                context, _output, _scripted = make_context(tmp)
                result = dispatch("folder", ["nothing"], context)
        self.assertFalse(result.ok)
        self.assertIn("There is no folder called nothing", result.text)
        self.assertIn("Downloads", result.text)

    def test_asking_with_no_name_says_what_to_do(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("folder", [], context)
        self.assertFalse(result.ok)
        self.assertIn("Which folder", result.text)


class ProcessTests(unittest.TestCase):
    def test_it_lists_something(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("processes", [], context)
        self.assertTrue(result.ok, result.text)
        self.assertIn("megabytes", result.text)
        self.assertIn("nothing is closed", result.text)

    def test_a_failure_is_a_plain_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch("assistant.commands.tools_cmd.busiest_processes", return_value=([], "ps: not found")):
                result = dispatch("processes", [], context)
        self.assertFalse(result.ok)
        self.assertIn("could not be read", result.text)


class NetworkTests(unittest.TestCase):
    def test_it_answers_with_the_address(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch("assistant.commands.tools_cmd.wifi_state", return_value="Home Wi-Fi"):
                result = dispatch("network", [], context)
        self.assertTrue(result.ok)
        self.assertIn("Wi-Fi is connected to Home Wi-Fi", result.text)

    def test_no_wifi_is_not_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch("assistant.commands.tools_cmd.wifi_state", return_value=""):
                result = dispatch("network", [], context)
        self.assertTrue(result.ok)
        self.assertIn("No Wi-Fi network is connected", result.text)

    def test_a_wifi_name_that_cannot_be_read_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch("assistant.commands.tools_cmd.wifi_state", return_value=None):
                result = dispatch("network", [], context)
        self.assertTrue(result.ok)
        self.assertIn("could not be read", result.text)


class TodayTests(unittest.TestCase):
    def test_it_reads_the_day_and_the_date(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("today", [], context)
        self.assertTrue(result.ok)
        self.assertIn("Today is", result.text)
        self.assertIn("day", result.text)


class TodoTests(unittest.TestCase):
    def test_add_list_and_done(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            added = dispatch("todo", ["add", "pay", "the", "bill"], context)
            self.assertTrue(added.ok, added.text)
            listed = dispatch("todo", ["list"], context)
            self.assertIn("pay the bill", listed.text)
            done = dispatch("todo", ["done", "1"], context)
            self.assertTrue(done.ok, done.text)
            self.assertIn("Done: pay the bill", done.text)
            empty = dispatch("todo", ["list"], context)
        self.assertIn("empty", empty.text)

    def test_an_empty_list_is_not_a_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("todo", [], context)
        self.assertTrue(result.ok)
        self.assertIn("empty", result.text)

    def test_adding_nothing_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("todo", ["add"], context)
        self.assertFalse(result.ok)
        self.assertIn("What should be on the list", result.text)

    def test_done_needs_a_number_that_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("todo", ["done", "3"], context)
        self.assertFalse(result.ok)
        self.assertIn("nothing with that number", result.text)

    def test_clear_asks_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, scripted = make_context(tmp, answers=["no"])
            dispatch("todo", ["add", "one thing"], context)
            result = dispatch("todo", ["clear"], context)
            self.assertIn("Cancelled", result.text)
            self.assertEqual(len(context.todos.all()), 1)

    def test_the_list_is_a_separate_file_from_the_notes(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            dispatch("todo", ["add", "a task"], context)
            dispatch("note", ["add", "a note"], context)
            self.assertEqual(len(context.todos.all()), 1)
            self.assertEqual(len(context.notes.all()), 1)
            self.assertNotEqual(context.todos.path, context.notes.path)


if __name__ == "__main__":
    unittest.main()
