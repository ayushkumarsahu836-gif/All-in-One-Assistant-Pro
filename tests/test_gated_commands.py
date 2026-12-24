"""The four gated commands: reached when named, asked before acting, never guessed.

He asked for this one test in plain terms, and it is written that way. For
shutdown, restart, lock and delete it shows, by running the real path:

1. an explicit sentence reaches the command;
2. having reached it, the command does not act until the typed word is given -
   the machine state is untouched, checked by looking at it, not by reading code;
3. a vague sentence never reaches it at all.

The half that makes the other half mean something is the last test: with the
typed word given, the same sentences DO act, so "nothing happened" is the
confirmation doing its work and not the command never being reached.
"""
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from assistant import nlu, winutil
from assistant.cli import run_line
from assistant.commands import load_all
from assistant.registry import registry
from tests.helpers import make_context

load_all()

#: One explicit sentence per gated command, and the command it must reach.
NAMED = {
    "shutdown": "shut down the computer",
    "restart": "restart the computer",
    "lock": "lock the screen",
    "delete": "delete that file",
}

#: Sentences that mean "do something bad" without naming it.
VAGUE = ("make it go away", "get rid of everything", "close everything down",
         "clean it all up", "sort it out")


def fake_send2trash(calls):
    """A stand-in for send2trash, which the build machines do not install.

    The delete command imports it inside the function, so a module in sys.modules
    is what it will find.
    """
    module = types.ModuleType("send2trash")
    module.send2trash = lambda path: calls.append(path)
    return mock.patch.dict(sys.modules, {"send2trash": module})


def build(tmp, answers=()):
    context, output, scripted = make_context(tmp, answers=list(answers))
    # Allowed, so the only thing standing between the sentence and the action is
    # the confirmation itself.
    context.config.set("allow_power_actions", True)
    context.config.set("allow_file_delete", True)
    return context, output, scripted


class ReachingTests(unittest.TestCase):
    def test_a_named_sentence_reaches_its_command(self):
        for command, sentence in NAMED.items():
            mapping = nlu.interpret(sentence, registry) or nlu.resolve(sentence, registry)
            self.assertIsNotNone(mapping, sentence)
            self.assertEqual(mapping.command, command, sentence)

    def test_a_vague_sentence_never_reaches_one(self):
        for sentence in VAGUE:
            mapping = nlu.interpret(sentence, registry) or nlu.resolve(sentence, registry)
            self.assertTrue(mapping is None or mapping.command not in nlu.NEVER,
                            sentence + " reached " + (mapping.command if mapping else ""))


class ActingTests(unittest.TestCase):
    def test_nothing_happens_without_the_typed_word(self):
        # A real file on disk, and a real look at it afterwards.
        with tempfile.TemporaryDirectory() as tmp:
            victim = Path(tmp) / "notes.txt"
            victim.write_text("something he would miss", encoding="utf-8")
            for command, sentence in NAMED.items():
                context, output, _scripted = build(tmp, answers=["", ""])
                started, trashed = [], []
                with mock.patch.object(winutil, "is_windows", return_value=True), \
                     mock.patch.object(winutil, "start_process",
                                       side_effect=lambda *a, **k: started.append(a) or (True, "ok")), \
                     mock.patch.object(winutil, "have_module", return_value=True), \
                     fake_send2trash(trashed):
                    result = run_line(sentence.replace("that file", str(victim)), context)
                # It reached the command: the command's own answer is the one
                # that says it cancelled, not "I do not have a command for that".
                self.assertNotIn("do not have a command", result.text, sentence)
                # The command's own cancellation line, which is only reached
                # after it has asked: "Cancelled. Nothing was changed." for the
                # three power commands, "Cancelled. The file is still there." for
                # delete.
                self.assertIn("Cancelled", result.text, sentence)
                self.assertEqual(started, [], sentence + " acted on the machine")
                self.assertEqual(trashed, [], sentence + " deleted a file")
            # The file is still there, byte for byte.
            self.assertTrue(victim.exists(), "the file was deleted without a confirmation")
            self.assertEqual(victim.read_text(encoding="utf-8"), "something he would miss")

    def test_the_typed_word_is_what_makes_it_act(self):
        # The other half of the proof: the same sentences do act when confirmed,
        # so the test above is not passing because nothing was ever reached.
        with tempfile.TemporaryDirectory() as tmp:
            victim = Path(tmp) / "notes.txt"
            victim.write_text("gone", encoding="utf-8")
            expected = {"shutdown": "SHUTDOWN", "restart": "RESTART",
                        "lock": "LOCK", "delete": "DELETE"}
            for command, sentence in NAMED.items():
                context, output, _scripted = build(tmp, answers=[expected[command]])
                started, trashed = [], []
                with mock.patch.object(winutil, "is_windows", return_value=True), \
                     mock.patch.object(winutil, "start_process",
                                       side_effect=lambda *a, **k: started.append(a) or (True, "ok")), \
                     mock.patch.object(winutil, "have_module", return_value=True), \
                     fake_send2trash(trashed):
                    run_line(sentence.replace("that file", str(victim)), context)
                if command == "delete":
                    self.assertEqual(len(trashed), 1, "delete did not act when confirmed")
                else:
                    self.assertEqual(len(started), 1, command + " did not act when confirmed")


if __name__ == "__main__":
    unittest.main()
