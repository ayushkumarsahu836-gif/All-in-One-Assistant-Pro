"""Tests for repeating the last answer, and for the sentence list."""
import datetime
import tempfile
import unittest

from assistant import cli
from assistant.cli import dispatch
from assistant.nlu import examples
from tests.helpers import make_context


#: The clock command answers with today's date, so the year in its answer is
#: whatever year it is. Written down as a number, this suite would go red on the
#: first of January and stay red, which is how a real failure gets missed.
THIS_YEAR = str(datetime.date.today().year)


class RepeatTests(unittest.TestCase):
    def test_nothing_to_repeat_yet(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("repeat", [], context)
        self.assertFalse(result.ok)
        self.assertIn("nothing to repeat", result.text.lower())

    def test_it_says_the_last_answer_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["time", "repeat", "exit"])
            cli.run_loop(context)
        answers = [line for line in output if ":" in line and THIS_YEAR in line]
        self.assertGreaterEqual(len(answers), 2, output)

    def test_repeating_does_not_replace_the_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["time", "repeat", "repeat", "exit"])
            cli.run_loop(context)
        answers = [line for line in output if THIS_YEAR in line]
        self.assertEqual(len(answers), 3, output)

    def test_repeat_after_an_error_repeats_the_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["zzzz", "repeat", "exit"])
            cli.run_loop(context)
        errors = [line for line in output if 'I heard "zzzz"' in line]
        self.assertEqual(len(errors), 2, output)

    def test_a_sentence_can_ask_for_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            cli.run_line("time", context)
            result = cli.run_line("say that again", context)
        self.assertTrue(result.ok, result.text)
        self.assertIn(THIS_YEAR, result.text)


class PhrasesTests(unittest.TestCase):
    def test_it_lists_sentences_with_the_command_they_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("phrases", [], context)
        self.assertTrue(result.ok)
        self.assertIn("what is the time", result.text)
        self.assertIn("runs: time", result.text)

    def test_every_sentence_in_the_list_is_understood(self):
        from assistant.nlu import interpret
        from assistant.registry import registry

        for sentence, _effect in examples():
            mapping = interpret(sentence, registry)
            self.assertIsNotNone(mapping, sentence)

    def test_the_spoken_part_is_short(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("phrases", [], context)
        self.assertLess(len(result.spoken), 200)


if __name__ == "__main__":
    unittest.main()
