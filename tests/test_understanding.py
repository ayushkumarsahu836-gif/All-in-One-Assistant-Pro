"""A sentence no phrase matched is put to the model, and three rules hold it safe.

The phrase matcher is English with a little Hindi. Every other language is a model
question, so when nothing matches, the chosen model is asked which command was
meant. What is checked here is what makes that acceptable rather than dangerous:

* it may only name a command that exists, and an invented name is thrown away;
* the line it names runs through the same parsing and validation as a typed one;
* a command that asks before it acts still asks, so a guessed sentence can reach
  the question and never get past it;
* a sentence the phrases already understand never costs a model call at all.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

BRIDGE_DIR = Path(__file__).resolve().parent.parent / "android" / "app" / "src" / "main" / "python"
if str(BRIDGE_DIR) not in sys.path:
    sys.path.insert(0, str(BRIDGE_DIR))

import androidbridge  # noqa: E402  (after the path is set)
from assistant import understanding  # noqa: E402
from assistant.commands import load_all  # noqa: E402
from assistant.registry import registry  # noqa: E402

load_all()

#: A sentence no phrase pattern and no word match understands.
UNMATCHED = "please tell me what hour it is now"


class ReadingTests(unittest.TestCase):
    def test_a_plain_answer_is_read(self):
        self.assertEqual(understanding.read_choice('{"command": "time", "arguments": []}', ["time"]),
                         ("time", []))

    def test_a_fenced_answer_is_read(self):
        answer = 'Here it is:\n```json\n{"command": "weather", "arguments": ["tomorrow"]}\n```'
        self.assertEqual(understanding.read_choice(answer, ["time", "weather"]),
                         ("weather", ["tomorrow"]))

    def test_an_invented_command_is_thrown_away(self):
        self.assertIsNone(understanding.read_choice('{"command": "launch_missiles"}', ["time"]))

    def test_an_empty_choice_is_thrown_away(self):
        self.assertIsNone(understanding.read_choice('{"command": ""}', ["time"]))

    def test_nonsense_is_thrown_away(self):
        for answer in ("", "I think he wants the time", "{not json}", "[1, 2, 3]"):
            self.assertIsNone(understanding.read_choice(answer, ["time"]), answer)

    def test_one_argument_is_accepted_as_a_string(self):
        self.assertEqual(understanding.read_choice('{"command": "open", "arguments": "notepad"}',
                                                   ["open"]),
                         ("open", ["notepad"]))

    def test_the_prompt_offers_the_command_list_and_the_sentence(self):
        prompt = understanding.prompt_for("kitna samay hai", registry)
        self.assertIn("time:", prompt)
        self.assertIn("kitna samay hai", prompt)
        self.assertIn("Never invent a command name", prompt)


class BridgeFallbackTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="phone-understand-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.before = dict(os.environ)
        self.addCleanup(self.restore)
        androidbridge.start(self.tmp)

    def restore(self):
        for key in ("HOME", "XDG_CONFIG_HOME", "APPDATA", "ALLINONE_PLATFORM"):
            if key in self.before:
                os.environ[key] = self.before[key]
            else:
                os.environ.pop(key, None)

    def test_an_unmatched_sentence_reaches_the_command_and_says_which(self):
        with mock.patch("assistant.ai.ask", return_value='{"command": "time", "arguments": []}'):
            answer = json.loads(androidbridge.run(UNMATCHED))
        self.assertTrue(answer["ok"], answer["text"])
        self.assertIn("I understood that as time.", answer["text"])
        self.assertIn("I understood that as time.", answer["spoken"])

    def test_an_invented_command_leaves_the_ordinary_answer(self):
        with mock.patch("assistant.ai.ask", return_value='{"command": "launch_missiles"}'):
            answer = json.loads(androidbridge.run(UNMATCHED))
        self.assertFalse(answer["ok"])
        self.assertIn("do not have a command for that", answer["text"])
        self.assertNotIn("I understood that as", answer["text"])

    def test_no_model_reachable_leaves_the_ordinary_answer(self):
        with mock.patch("assistant.ai.ask", side_effect=RuntimeError("no key")):
            answer = json.loads(androidbridge.run(UNMATCHED))
        self.assertFalse(answer["ok"])
        self.assertIn("do not have a command for that", answer["text"])

    def test_a_guessed_delete_cannot_delete_anything(self):
        victim = Path(self.tmp) / "notes.txt"
        victim.write_text("keep me", encoding="utf-8")
        answer_text = json.dumps({"command": "delete", "arguments": [str(victim)]})
        config = androidbridge._state["context"].config
        config.set("allow_file_delete", True)
        with mock.patch("assistant.ai.ask", return_value=answer_text):
            answer = json.loads(androidbridge.run(UNMATCHED))
        # It reached the command, and stopped at the typed confirmation the phone
        # cannot answer: nothing was deleted.
        self.assertIn("I understood that as delete.", answer["text"])
        self.assertIn("Nothing was changed", answer["text"])
        self.assertTrue(victim.exists(), "a guessed sentence deleted a file")
        self.assertEqual(victim.read_text(encoding="utf-8"), "keep me")

    def test_a_sentence_the_phrases_know_costs_no_model_call(self):
        with mock.patch("assistant.ai.ask", side_effect=AssertionError("the model was asked")):
            answer = json.loads(androidbridge.run("time"))
        self.assertTrue(answer["ok"], answer["text"])
        self.assertNotIn("I understood that as", answer["text"])


if __name__ == "__main__":
    unittest.main()
