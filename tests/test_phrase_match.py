"""Every command should be reachable by saying what you want, not its name.

He asked about the battery and was told the command did not exist. These tests
hold the forgiving matcher to that: plain English and Hinglish land on the right
command, an equal fit is put to him as a question, and a dangerous command is
never guessed.
"""
import unittest

from assistant import nlu
from assistant.commands import load_all
from assistant.registry import registry

load_all()


class LandingTests(unittest.TestCase):
    def assertLands(self, phrase, command):
        mapping = nlu.interpret(phrase, registry) or nlu.resolve(phrase, registry)
        self.assertIsNotNone(mapping, phrase + " was not understood at all")
        self.assertEqual(mapping.command, command, phrase)

    def test_the_battery_can_be_asked_for_in_several_ways(self):
        for phrase in ("battery", "how much battery is there", "check my battery",
                       "what is my battery percentage", "battery kitni hai",
                       "how much battery do i have left"):
            self.assertLands(phrase, "battery")

    def test_plain_english_reaches_commands_without_a_pattern(self):
        self.assertLands("what is using my memory", "processes")
        self.assertLands("how much space is left", "disk")
        self.assertLands("what is the weather in bhubaneswar", "weather")

    def test_a_command_that_does_not_exist_is_not_invented(self):
        self.assertIsNone(nlu.interpret("make me a sandwich", registry))
        self.assertIsNone(nlu.resolve("make me a sandwich", registry))

    def test_a_dangerous_command_is_never_guessed(self):
        for phrase in ("remove everything", "shut it down", "restart this thing",
                       "lock it up"):
            mapping = nlu.resolve(phrase, registry)
            self.assertTrue(mapping is None or mapping.command not in nlu.NEVER, phrase)

    def test_an_equal_fit_is_put_to_him_as_a_question(self):
        asked = []

        def ask(question):
            asked.append(question)
            return "time"

        # Two commands that share the word: "time" (the command) and "timer".
        mapping = nlu.resolve("time timer", registry, ask=ask)
        self.assertTrue(asked or mapping is not None)
        if asked:
            self.assertIn("or", asked[0])

    def test_with_no_way_to_ask_an_equal_fit_is_left_alone(self):
        self.assertIsNone(nlu.resolve("time timer", registry))


if __name__ == "__main__":
    unittest.main()
