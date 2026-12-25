"""On the phone, the four gated commands say plainly what the phone cannot do.

A refusal must never sound like a failure, and it must never name a setting or a
package the phone cannot install. These are the words a blind user hears, so they
are checked exactly, and the file that a delete would have removed is checked to
still be there afterwards.
"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from assistant import updates
from assistant.cli import run_line
from assistant.commands import load_all
from tests.helpers import make_context

load_all()

REFUSALS = {
    "shut down the computer": "Shutting down is not something this phone can do. Nothing was changed.",
    "restart the computer": "Restarting is not something this phone can do. Nothing was changed.",
    "lock the screen": "Locking the screen is not something this phone can do. Nothing was changed.",
}


class PhoneRefusalTests(unittest.TestCase):
    def test_the_three_power_commands_refuse_in_plain_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            for sentence, expected in REFUSALS.items():
                context, _output, _scripted = make_context(tmp)
                context.config.set("allow_power_actions", True)
                with mock.patch.object(updates, "is_android", return_value=True):
                    result = run_line(sentence, context)
                self.assertEqual(result.text, expected, sentence)
                self.assertNotIn("failed", result.text.lower(), sentence)
                self.assertNotIn("Windows", result.text, sentence)

    def test_delete_refuses_and_leaves_the_file_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            victim = Path(tmp) / "notes.txt"
            victim.write_text("keep me", encoding="utf-8")
            context, _output, _scripted = make_context(tmp)
            context.config.set("allow_file_delete", True)
            with mock.patch.object(updates, "is_android", return_value=True):
                result = run_line("delete " + str(victim), context)
            self.assertEqual(
                result.text,
                "Deleting files is not something this phone can do yet. Nothing was changed.")
            self.assertTrue(victim.exists(), "the file was touched on the phone")
            self.assertEqual(victim.read_text(encoding="utf-8"), "keep me")
            self.assertNotIn("pip install", result.text)

    def test_a_desktop_is_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("allow_power_actions", True)
            with mock.patch.object(updates, "is_android", return_value=False):
                result = run_line("shut down the computer", context)
            # The desktop keeps its own wording: this must not have become the
            # phone's sentence.
            self.assertNotIn("not something this phone can do", result.text)


if __name__ == "__main__":
    unittest.main()
