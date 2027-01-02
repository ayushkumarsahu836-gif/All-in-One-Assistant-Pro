"""Tests for the command loop and the one-command mode."""
import contextlib
import io
import tempfile
import datetime
import unittest
from pathlib import Path

from assistant import cli
from tests.helpers import make_context


class RunLineTests(unittest.TestCase):
    def test_blank_line_does_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            result = cli.run_line("   ", context)
        self.assertEqual(result.text, "")
        self.assertEqual(output, [])

    def test_unknown_command_explains_itself(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = cli.run_line("battry", context)
        self.assertFalse(result.ok)
        self.assertIn("battery", result.text)

    def test_unknown_command_without_a_near_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = cli.run_line("zzzzz", context)
        self.assertFalse(result.ok)
        self.assertIn("Type help", result.text)

    def test_unbalanced_quote_is_explained(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = cli.run_line('note add "oops', context)
        self.assertFalse(result.ok)
        self.assertIn("quotation", result.text)

    def test_exit_asks_to_leave(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = cli.run_line("exit", context)
        self.assertTrue(result.exit_requested)

    def test_a_crashing_command_is_caught_and_explained(self):
        from assistant.registry import registry

        @registry.command("boom", "Always fails.", "boom", category="test")
        def handler(context, args):
            raise RuntimeError("everything is on fire")

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = cli.run_line("boom", context)
        self.assertFalse(result.ok)
        self.assertIn("everything is on fire", result.text)
        self.assertIn("Nothing else was changed", result.text)

    def test_command_without_a_return_value_says_done(self):
        from assistant.registry import registry

        @registry.command("silent", "Returns nothing.", "silent", category="test")
        def handler(context, args):
            return None

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = cli.run_line("silent", context)
        self.assertTrue(result.ok)
        self.assertEqual(result.text, "Done.")


class LoopTests(unittest.TestCase):
    def test_loop_greets_answers_and_stops_on_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["time", "exit"])
            code = cli.run_loop(context)
        self.assertEqual(code, 0)
        self.assertEqual(output[0], cli.GREETING)
        self.assertTrue(any(str(datetime.date.today().year) in line or "2027" in line for line in output))

    def test_loop_stops_at_end_of_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["time"])
            code = cli.run_loop(context)
        self.assertEqual(code, 0)

    def test_loop_speaks_the_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["version", "exit"])
            cli.run_loop(context)
        self.assertTrue(any("All-in-One Assistant Pro" in line for line in context.speaker.backend.spoken))


class OneCommandModeTests(unittest.TestCase):
    def test_help_runs_and_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = cli.main(["--no-speech", "--config", str(Path(tmp) / "config.json"), "help"])
        self.assertEqual(code, 0)
        self.assertIn("battery", buffer.getvalue())

    def test_unknown_command_exits_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = cli.main(["--no-speech", "--config", str(Path(tmp) / "config.json"), "nonsense"])
        self.assertEqual(code, 1)

    def test_version_flag(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            with self.assertRaises(SystemExit) as caught:
                cli.main(["--version"])
        self.assertEqual(caught.exception.code, 0)
        self.assertIn("All-in-One Assistant Pro", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()


class InterruptTests(unittest.TestCase):
    """Control C must never trap someone inside the assistant."""

    class Interrupter:
        def __init__(self):
            self.calls = 0

        def __call__(self, prompt=""):
            self.calls += 1
            if self.calls == 1:
                raise KeyboardInterrupt
            if self.calls == 2:
                return "exit"
            raise EOFError

    class AlwaysInterrupts:
        def __call__(self, prompt=""):
            raise KeyboardInterrupt

    def test_one_interrupt_explains_how_to_leave(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            context.input_func = self.Interrupter()
            code = cli.run_loop(context)
        self.assertEqual(code, 0)
        self.assertTrue(any("To leave" in line for line in output))
        self.assertTrue(any("Goodbye" in line for line in output))

    def test_two_interrupts_close_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            context.input_func = self.AlwaysInterrupts()
            code = cli.run_loop(context)
        self.assertEqual(code, 0)
        self.assertIn("Goodbye.", output)
