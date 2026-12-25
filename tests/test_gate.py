"""The safety gate: what is refused, what asks, and what is left alone.

Adapted from Freefall's gate, so the cases here are the ones that matter in
this program: the text the type command would type, the installer command, a
click on something whose own name says Delete or Send, and a key that closes a
window.
"""
import tempfile
import unittest
from unittest import mock

from assistant import gate, uia
from assistant.cli import run_line
from assistant.commands import load_all
from tests.helpers import make_context

load_all()


class RefusedTextTests(unittest.TestCase):
    def test_commands_that_destroy_something_are_refused(self):
        for text in ("del old.txt", "rd /s /q C:\\Users\\Me", "format d:",
                     "diskpart", "bcdedit /set", "cipher /w:C", "shutdown /s",
                     "reg delete HKCU\\Software\\Thing", "sc delete Spooler",
                     "vssadmin delete shadows /all", "wevtutil cl System",
                     "netsh advfirewall set allprofiles state off",
                     "powershell -enc SQBFAFgA", "iex (New-Object Net.WebClient)",
                     "Remove-Item -Recurse C:\\Users", "rm -rf /home/me"):
            self.assertTrue(gate.dangerous(text), text)

    def test_starting_this_assistant_again_is_refused(self):
        for text in ("main.py", "python main.py", "run.bat", "aio.exe"):
            self.assertTrue(gate.dangerous(text), text)

    def test_ordinary_words_are_left_alone(self):
        for text in ("please remember to delete the old file",
                     "the delete key is on the right of the keyboard",
                     "format the paragraph in bold",
                     "shipping is free this week",
                     "reform the budget",
                     "I will remove the note later"):
            self.assertEqual(gate.dangerous(text), "", text)

    def test_a_command_after_a_shell_is_still_a_command(self):
        self.assertTrue(gate.dangerous('cmd /c "del old.txt"'))
        self.assertTrue(gate.dangerous("echo hi && rd /s /q C:\\Temp"))


class VerdictTests(unittest.TestCase):
    def test_typing_dangerous_text_is_refused(self):
        verdict = gate.check("type", ["del", "old.txt"])
        self.assertEqual(verdict.decision, "deny")
        self.assertIn("deletes files", verdict.why)

    def test_typing_ordinary_text_is_left_to_the_command(self):
        self.assertEqual(gate.check("type", ["hello", "there"]).decision, "allow")

    def test_an_installer_line_that_destroys_something_is_refused(self):
        self.assertEqual(gate.check("install", ["setup.exe", "&&", "format", "d:"]).decision,
                         "deny")

    def test_a_click_on_delete_asks_for_the_word(self):
        verdict = gate.check("click", ["Delete"])
        self.assertEqual(verdict.decision, "ask")
        self.assertEqual(verdict.word, "DELETE")
        self.assertIn("deletes something", verdict.question)

    def test_a_click_on_send_pay_and_sign_in_each_ask(self):
        for name, word in (("Send", "SEND"), ("Buy now", "PAY"), ("Sign in", "SIGN IN"),
                           ("Submit", "SEND"), ("bhejo", "SEND"), ("hatao", "DELETE")):
            verdict = gate.check("click", [name])
            self.assertEqual(verdict.decision, "ask", name)
            self.assertEqual(verdict.word, word, name)

    def test_an_ordinary_click_is_left_to_its_own_question(self):
        for name in ("Save", "Cancel", "Next", "Search", "Settings", "Close"):
            self.assertEqual(gate.check("click", [name]).decision, "allow", name)

    def test_a_click_by_number_is_checked_against_the_name_he_heard(self):
        with mock.patch.object(uia, "name_of", return_value="Delete"):
            self.assertEqual(gate.check("click", ["4"]).decision, "ask")
        with mock.patch.object(uia, "name_of", return_value="Save"):
            self.assertEqual(gate.check("click", ["4"]).decision, "allow")
        with mock.patch.object(uia, "name_of", return_value=""):
            self.assertEqual(gate.check("click", ["4"]).decision, "allow")

    def test_a_combination_that_closes_a_window_asks(self):
        for keys in (["alt", "f4"], ["control", "w"], ["shift", "delete"], ["alt+f4"]):
            self.assertEqual(gate.check("press", keys).decision, "ask", keys)

    def test_an_ordinary_combination_does_not_ask(self):
        for keys in (["control", "s"], ["alt", "tab"], ["f5"]):
            self.assertEqual(gate.check("press", keys).decision, "allow", keys)

    def test_text_with_a_line_break_is_noticed(self):
        self.assertTrue(gate.has_line_break("first line\nsecond line"))
        self.assertTrue(gate.has_line_break("a\r\nb"))
        self.assertFalse(gate.has_line_break("one plain line"))


class InTheCommandLoopTests(unittest.TestCase):
    """Through dispatch, which is the one place every command passes."""

    def test_clicking_delete_asks_for_the_word_and_a_yes_is_not_enough(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, scripted = make_context(tmp, answers=["yes"])
            result = run_line("click Delete", context)
            self.assertFalse(result.ok)
            self.assertIn("Cancelled", result.text)
            self.assertEqual(len(scripted.prompts), 1)
            self.assertIn("DELETE", scripted.prompts[0])

    def test_the_gate_asks_once_and_the_click_command_stays_quiet(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, scripted = make_context(tmp, answers=["DELETE"])
            with mock.patch("assistant.commands.voiceaccess_cmd._needs_windows",
                            return_value=None), \
                    mock.patch("assistant.uia.click_name", return_value="Clicked Delete."):
                result = run_line("click Delete", context)
            # One prompt only: the gate's. The click command saw the flag.
            self.assertEqual(len(scripted.prompts), 1)
            self.assertTrue(result.ok, result.text)
            self.assertIn("Clicked Delete", result.text)

    def test_typing_dangerous_text_never_reaches_the_keyboard(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["yes"])
            context.config.set("allow_typing", True)
            with mock.patch("assistant.winutil.have_module", return_value=True):
                result = run_line("type del old.txt", context)
            self.assertFalse(result.ok)
            self.assertIn("did not run", result.text)

    def test_an_ordinary_command_is_untouched_by_the_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, scripted = make_context(tmp)
            result = run_line("time", context)
            self.assertTrue(result.ok, result.text)
            self.assertEqual(scripted.prompts, [])


if __name__ == "__main__":
    unittest.main()
