"""Tests for understanding ordinary sentences."""
import tempfile
import unittest

from assistant import cli
from assistant import nlu
from assistant.nlu import NEVER, interpret, normalise, parse_duration
from assistant.registry import registry
from tests.helpers import make_context


class DurationTests(unittest.TestCase):
    def test_words_and_digits(self):
        self.assertEqual(parse_duration("ten minutes")[0], 600)
        self.assertEqual(parse_duration("90 seconds")[0], 90)
        self.assertEqual(parse_duration("1 hour")[0], 3600)
        self.assertEqual(parse_duration("two hours")[0], 7200)

    def test_a_bare_number_means_minutes(self):
        self.assertEqual(parse_duration("5")[0], 300)

    def test_half_an_hour_and_a_quarter(self):
        self.assertEqual(parse_duration("half an hour")[0], 1800)
        self.assertEqual(parse_duration("quarter of an hour")[0], 900)
        self.assertEqual(parse_duration("an hour and a half")[0], 5400)

    def test_rubbish_is_not_a_duration(self):
        self.assertEqual(parse_duration("soon")[0], None)
        self.assertEqual(parse_duration("")[0], None)

    def test_a_label_is_kept(self):
        seconds, label = parse_duration("10 minutes tea")
        self.assertEqual(seconds, 600)
        self.assertEqual(label, "tea")


class NormaliseTests(unittest.TestCase):
    def test_politeness_is_dropped(self):
        self.assertEqual(normalise("Please, what is the time?"), "what is the time")
        self.assertEqual(normalise("Can you tell me the battery"), "the battery")


class InterpretTests(unittest.TestCase):
    def check(self, sentence, command, args=()):
        mapping = interpret(sentence, registry)
        self.assertIsNotNone(mapping, sentence)
        self.assertEqual(mapping.command, command, sentence)
        self.assertEqual(tuple(mapping.args), tuple(args), sentence)

    def test_plain_questions(self):
        self.check("what is the time", "time")
        self.check("what's the time", "time")
        self.check("what time is it", "time")
        self.check("what is the battery", "battery")
        self.check("how much battery is left", "battery")
        self.check("how much disk space is free", "disk")
        self.check("what is my ip address", "ip")
        self.check("what version is this", "version")

    def test_commands_in_plain_words(self):
        self.check("check for updates", "update")
        self.check("is there a newer version", "update")
        self.check("what can you do", "help")
        self.check("list my notes", "note", ("list",))
        self.check("list my timers", "timers")

    def test_opening_things(self):
        self.check("open notepad", "app", ("notepad",))
        self.check("launch calculator", "app", ("calculator",))
        self.check("open the downloads folder", "files", ("downloads",))
        self.check("open settings", "menu")

    def test_searching_and_notes(self):
        self.check("search for train times", "search", ("train", "times"))
        self.check("google the weather", "search", ("the", "weather"))
        mapping = interpret("make a note that the exam is on Monday", registry)
        self.assertEqual(mapping.command, "note")
        self.assertEqual(mapping.args[0], "add")

    def test_timers_in_words(self):
        mapping = interpret("set a timer for ten minutes", registry)
        self.assertEqual(mapping.command, "timer")
        self.assertEqual(mapping.args[0], "600s")
        mapping = interpret("remind me in half an hour", registry)
        self.assertEqual(mapping.args[0], "1800s")

    def test_questions_about_timers(self):
        self.check("what is left on my timer", "timers")
        self.check("how much time is left", "timers")
        self.check("what timers are running", "timers")
        self.check("cancel the timer", "canceltimer")

    def test_the_assistants_own_commands(self):
        self.check("say that again", "repeat")
        self.check("again", "repeat")
        self.check("what can i say", "phrases")
        self.check("check everything", "doctor")

    def test_the_date_is_the_time_command(self):
        self.check("what is the date", "time")
        self.check("what's today's date", "time")

    def test_volume_and_voice(self):
        self.check("turn the volume up", "volume", ("up",))
        self.check("louder", "volume", ("up",))
        self.check("turn the voice off", "speak", ("off",))
        self.check("stop talking", "speak", ("off",))

    def test_a_timer_without_a_time_asks_instead_of_guessing(self):
        mapping = interpret("set a timer", registry)
        self.assertEqual(mapping.command, "timer")
        self.assertEqual(mapping.args, ())

    def test_unknown_sentences_are_left_alone(self):
        self.assertIsNone(interpret("make me a sandwich", registry))
        self.assertIsNone(interpret("zzzzz", registry))
        self.assertIsNone(interpret("", registry))

    def test_nothing_dangerous_is_ever_understood(self):
        # A sentence that names a gated command may reach it - "shut down" is
        # what he said - but it is marked explicit, and the command still asks
        # for its own confirmation before anything happens. What must never
        # happen is a vague sentence reaching one by accident.
        for sentence in (
            "delete my files",
            "remove that file",
            "shut down the computer",
            "restart the computer",
            "lock the computer",
            "type hello into the window",
        ):
            mapping = interpret(sentence, registry)
            if mapping is not None:
                command = registry.get(mapping.command)
                if command.danger:
                    self.assertTrue(mapping.explicit, sentence)
                self.assertIn(mapping.command, NEVER, sentence)
        for vague in ("make it go away", "get rid of everything", "turn this off",
                      "close it down", "clean up the folder"):
            mapping = interpret(vague, registry)
            self.assertTrue(mapping is None or mapping.command not in NEVER, vague)

    def test_every_pattern_has_a_compiled_form(self):
        from assistant.nlu import PATTERNS

        for pattern, _handler in PATTERNS:
            self.assertTrue(pattern.pattern)


class RunLineTests(unittest.TestCase):
    def test_a_plain_question_runs_the_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = cli.run_line("what is the time", context)
        self.assertTrue(result.ok, result.text)
        self.assertIn(":", result.text)

    def test_an_unknown_sentence_still_gets_the_suggestion_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = cli.run_line("battry", context)
        self.assertFalse(result.ok)
        self.assertIn("battery", result.text)

    def test_a_destructive_sentence_does_not_run_anything(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = cli.run_line("shut down the computer", context)
        self.assertFalse(result.ok)
        self.assertFalse(result.ok)
        self.assertIn("turned off by default", result.text)

    def test_a_search_keeps_its_capitals_and_drops_for(self):
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch("assistant.winutil.open_target", return_value=(True, "Opening it.")) as opened:
                cli.run_line("search for BBC News", context)
        address = opened.call_args[0][0]
        self.assertIn("BBC+News", address)
        self.assertNotIn("for+", address)

    def test_note_that_keeps_the_words_that_were_typed(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            cli.run_line("note that the exam is on Monday", context)
            saved = context.notes.all()
        self.assertEqual(saved[0]["text"], "the exam is on Monday")

    def test_open_a_program_is_understood_as_a_program(self):
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch(
                "assistant.commands.apps.open_app", return_value=(True, "Opening Notepad.")
            ) as opened:
                result = cli.run_line("open notepad", context)
        opened.assert_called_once_with("notepad")
        self.assertIn("Notepad", result.text)

    def test_a_path_with_spaces_is_kept_whole(self):
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch("assistant.winutil.open_target", return_value=(True, "Opening it.")) as opened:
                cli.run_line('open "C:\\Users\\Me\\My Documents"', context)
        opened.assert_called_once_with("C:\\Users\\Me\\My Documents")

    def test_debug_mode_says_what_it_understood(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            context.debug = True
            cli.run_line("what's the battery", context)
        self.assertTrue(any("Understood as: battery" in line for line in output), output)


class PlainEnglishTests(unittest.TestCase):
    """Sentences a person would actually say, in the words they would use."""

    SENTENCES = [
        ("can you open notepad please", "app", ("notepad",)),
        ("open notepad for me", "app", ("notepad",)),
        ("how much battery do i have left", "battery", ()),
        ("how much battery is left", "battery", ()),
        ("what is the weather", "weather", ()),
        ("what's the weather like today", "weather", ()),
        ("how is the weather in bhubaneswar", "weather", ("bhubaneswar",)),
        ("increase the volume", "volume", ("up",)),
        ("make it louder", "volume", ("up",)),
        ("lower the volume", "volume", ("down",)),
        ("a bit quieter", "volume", ("down",)),
        ("unmute", "volume", ("up",)),
        ("help me", "help", ()),
        ("take a note that the exam is on monday", "note", ("add", "the", "exam", "is", "on", "monday")),
        ("write this down buy milk", "note", ("add", "buy", "milk")),
        # Hindi and Hinglish, as he actually speaks: the verb comes last.
        ("chrome kholo", "app", ("chrome",)),
        ("notepad kholo", "app", ("notepad",)),
        ("mausam batao", "weather", ()),
        ("mausam delhi mein", "weather", ("delhi",)),
        ("timer lagao 10 minute", "timer", ("600s",)),
        ("note likho exam kal hai", "note", ("add", "exam", "kal", "hai")),
        ("volume up karo", "volume", ("up",)),
        ("awaaz tez karo", "volume", ("up",)),
        ("awaaz kam karo", "volume", ("down",)),
    ]

    def test_each_sentence_runs_the_command_it_means(self):
        for line, command, args in self.SENTENCES:
            mapping = nlu.interpret(line, registry)
            self.assertIsNotNone(mapping, line)
            self.assertEqual(mapping.command, command, line)
            self.assertEqual(tuple(mapping.args), args, line)

    def test_a_please_on_the_end_is_not_part_of_an_app_name(self):
        self.assertEqual(nlu.trim_polite("notepad please"), "notepad")
        self.assertEqual(nlu.trim_polite("notepad for me"), "notepad")
        self.assertEqual(nlu.trim_polite("notepad, thanks"), "notepad")
        self.assertEqual(nlu.trim_polite("please"), "")

    def test_a_dangerous_command_is_only_reached_when_it_is_named(self):
        # Named on purpose: reached, marked explicit, and it asks before acting.
        for line, command in (("shut down the computer", "shutdown"),
                              ("restart the computer", "restart"),
                              ("lock the computer", "lock"),
                              ("delete that file", "delete")):
            mapping = nlu.interpret(line, registry)
            self.assertIsNotNone(mapping, line)
            self.assertEqual(mapping.command, command, line)
            self.assertTrue(mapping.explicit, line)
        # Not named: never reached.
        for line in ("make it go away", "get rid of that", "close everything down"):
            mapping = nlu.interpret(line, registry)
            self.assertTrue(mapping is None or mapping.command not in nlu.NEVER, line)


if __name__ == "__main__":
    unittest.main()
