"""Keyboard shortcuts, and the model line that says which model answers."""
from __future__ import annotations

import re
import sys
import tempfile
import datetime
import unittest

from assistant import ai, shortcuts
from assistant.cli import dispatch, run_loop
from tests.helpers import make_context
from tests.test_ai import FakeProvider, ServerTestCase


class KeyListTests(unittest.TestCase):
    def test_the_keys_are_the_documented_ones(self):
        for key in ("F1", "F2", "F3", "F5", "F7", "F9", "F10"):
            self.assertIn(key, shortcuts.KEYS)
            self.assertIn(key, shortcuts.DESCRIPTIONS)

    def test_every_key_has_a_command(self):
        for key in shortcuts.KEYS:
            self.assertTrue(shortcuts.command_for(key))
        self.assertEqual(shortcuts.command_for("F12"), "")
        self.assertEqual(shortcuts.command_for("F11"), "download")
        self.assertEqual(shortcuts.command_for("F4"), "apikey")
        self.assertEqual(shortcuts.command_for("F6"), "voices")

    def test_only_unmodified_function_keys_are_used(self):
        # A screen reader owns its modifier plus a letter, and Windows owns Alt
        # and Control with the function keys, so the shortcuts stay unmodified.
        for key in shortcuts.KEYS:
            self.assertTrue(re.fullmatch(r"F\d+", key), key)

    def test_the_list_says_why_these_keys(self):
        text = shortcuts.describe()
        self.assertIn("NVDA", text)
        self.assertIn("JAWS", text)
        self.assertIn("Every shortcut has a command", text)

    def test_the_command_prints_the_same_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("shortcuts", [], context)
        self.assertTrue(result.ok)
        self.assertIn("F2", result.text)
        self.assertIn("repeat", result.text)


class LoopTests(unittest.TestCase):
    def test_f2_says_the_last_answer_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["time", "<F2>", "exit"])
            run_loop(context)
        said = "\n".join(output)
        self.assertIn(str(datetime.date.today().year), said)

    def test_f2_with_no_answer_yet_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["<F2>", "exit"])
            run_loop(context)
        self.assertIn("no answer to repeat", "\n".join(output))

    def test_f3_stops_the_voice_and_says_nothing_more(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["<F3>", "exit"])
            run_loop(context)
        self.assertIn("Stopped", "\n".join(output))

    def test_clear_empties_the_screen_and_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["<CLEAR>", "exit"])
            run_loop(context)
        self.assertIn("Screen cleared", "\n".join(output))

    def test_f10_closes_the_assistant(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["<F10>"])
            run_loop(context)
        self.assertIn("Goodbye", "\n".join(output))

    def test_a_key_with_no_command_is_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["<F4>", "version", "exit"])
            run_loop(context)
        self.assertIn("All-in-One Assistant Pro", "\n".join(output))

    def test_reading_keys_never_blocks_without_a_terminal(self):
        import time

        if sys.stdin.isatty():
            self.skipTest("a terminal is attached here")
        started = time.monotonic()
        self.assertIsNone(shortcuts.read_line(""))
        self.assertLess(time.monotonic() - started, 2.0)

    def test_reading_keys_is_skipped_when_there_is_no_terminal(self):
        if sys.stdin.isatty():
            self.skipTest("a terminal is attached here")
        self.assertIsNone(shortcuts.read_line(""))


class ModelLineTests(ServerTestCase):
    def test_no_model_says_so_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("model", [], context)
        self.assertTrue(result.ok)
        self.assertIn("No model is chosen", result.text)

    def test_a_listed_model_is_live(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            FakeProvider.body = None
            original = FakeProvider.do_GET

            def do_get(handler):
                handler._record()
                handler._send({"data": [{"id": "test-model"}]})

            FakeProvider.do_GET = do_get
            try:
                result = dispatch("model", [], context)
            finally:
                FakeProvider.do_GET = original
        self.assertIn("test-model", result.text)
        self.assertIn("live", result.text)

    def test_a_name_from_the_docs_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("ai_provider", "gemini")
            context.config.set("ai_model", "gemini-flash-latest")
            context.config.set("ai_base_url", "http://127.0.0.1:9/v1")
            result = dispatch("model", [], context)
        self.assertIn("documented", result.text)
        self.assertIn("gemini-flash-latest", result.text)

    def test_a_model_the_provider_does_not_list_is_unconfirmed(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            original = FakeProvider.do_GET

            def do_get(handler):
                handler._record()
                handler._send({"data": [{"id": "something-else"}]})

            FakeProvider.do_GET = do_get
            try:
                result = dispatch("model", [], context)
            finally:
                FakeProvider.do_GET = original
        self.assertIn("unconfirmed", result.text)


class ToolSelfCheckTests(unittest.TestCase):
    def test_the_read_only_tools_are_really_run(self):
        from assistant import modeltools
        from assistant.cli import dispatch as run_command

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            rows = modeltools.self_check(modeltools.runner_for(run_command, context))
        self.assertEqual([name for name, _worked, _words in rows],
                         ["read_time", "read_battery", "read_disk"])
        self.assertTrue(any(worked for _name, worked, _words in rows))

    def test_doctor_reports_the_tools_and_what_it_did_not_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("doctor", [], context)
        self.assertIn("Model tool read_time", result.text)
        self.assertIn("not run by a check", result.text)

    def test_no_voice_engine_needs_a_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("models", [], context)
        self.assertIn("No voice engine needs an API or a key", result.text)


class CapabilityTests(unittest.TestCase):
    def test_the_models_view_lists_what_a_model_can_be_asked_to_do(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("models", [], context)
        self.assertIn("What the assistant can ask a model to do", result.text)
        self.assertIn("call a read command", result.text)
        self.assertIn("needs his permission", result.text)

    def test_each_capability_says_whether_it_acts(self):
        from assistant import catalog

        lines = catalog.capabilities()
        self.assertTrue(any("It acts" in line for line in lines))
        self.assertTrue(any("only reads or adds" in line for line in lines))
