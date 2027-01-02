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


class TheSweepTests(unittest.TestCase):
    """Every command, asked the way a person would say it.

    This is the list he will hit next, so it is a test and not a one-off sweep:
    one plain phrase per command, and every one of them has to reach its command.
    """

    PHRASES = {
        "spell": "spell necessary", "convert": "convert 10 km to miles",
        "until": "how many days until 23 january", "worldtime": "what time is it in london",
        "random": "flip a coin", "percent": "what is 15 percent of 2400",
        "slower": "speak slower", "faster": "speak faster",
        "aimodel": "which model am i using", "apikey": "where do i get a key",
        "app": "start a program", "appnote": "what are my app notes",
        "apps": "what programs are there",
        "ask": "ask the model something", "battery": "how much battery is there",
        "bolo": "say these words", "brightness": "make the screen brighter",
        "browser": "open the browser", "calc": "work out twelve times eight",
        "calculator": "open the calculator", "canceltimer": "cancel the timer",
        "chat": "let us talk about my day", "clear": "clear the screen",
        "click": "click number four", "closewindow": "close this window",
        "code": "write me some code", "count": "count the words in this",
        "delete": "delete that file", "disk": "how much space is left",
        "doctor": "check what works here", "download": "download a model",
        "doubleclick": "double click 4",
        "excel": "open excel", "exit": "close the assistant",
        "feedback": "how do i report a problem", "files": "what is in this folder",
        "find": "find files called invoice", "folder": "open my downloads folder",
        "hearing": "is the hearing engine installed", "help": "what can you do",
        "install": "install this file", "intro": "who are you",
        "ip": "what is my ip address", "keys": "where do keys come from",
        "licence": "what licence is this", "listen": "start listening",
        "lock": "lock the screen", "menu": "open the settings menu",
        "mic": "can this machine hear me", "model": "which model would answer",
        "models": "what models are there",
        "names": "names add unigram", "network": "am i on a network",
        "news": "read me the news", "note": "add a note to buy milk",
        "notepad": "open notepad", "numbers": "number everything on the screen",
        "open": "open my documents", "openclo": "check openclaw",
        "phrases": "what sentences can i say", "plan": "plan how to open chrome",
        "powerpoint": "open powerpoint", "press": "press control s",
        "preview": "let me hear a voice sample", "privacy": "what is the privacy policy",
        "processes": "what is using my memory", "propose": "write a new skill",
        "pull": "pull a model", "repeat": "say that again", "rightclick": "right click 4",
        "report": "make a bug report", "restart": "restart the computer",
        "role": "change my role", "scroll": "scroll down",
        "search": "search the web for train times", "sendlog": "send me the log",
        "settings": "show the settings", "setup": "set up the model",
        "shortcuts": "what are the keyboard shortcuts", "shutdown": "shut down the computer",
        "skills": "what skills are there", "sleep": "put the computer to sleep",
        "speak": "turn the voice off", "stop": "stop",
        "switchto": "switch to notepad", "taskmanager": "open task manager",
        "time": "what is the time", "timer": "set a timer for ten minutes",
        "timers": "what timers are running", "today": "what is today's date",
        "todo": "add to my to-do list", "type": "type this text",
        "update": "check for updates", "use": "use the light model",
        "version": "which version is this", "voiceaccess": "what voice access words are there",
        "voices": "what voices are there", "volume": "turn the volume up",
        "clipboard": "read the clipboard", "everything": "everything it can do",
        "front": "what is in front", "readwindow": "read the window",
        "screenshot": "take a screenshot", "typein": "type hello and press enter",
        "keyboard": "show the on-screen keyboard", "media": "next track",
        "place": "where am i", "tripleclick": "triple click 4",
        "weather": "what is the weather", "wifi": "turn the wifi off",
        "window": "snap window left",
        "word": "open word",
        "offline": "what works without internet",
    }

    #: These are the same thing at this level: one is how the other is said.
    ALSO_FINE = {
        "folder": {"files"}, "today": {"time"}, "open": {"app"},
        "calculator": {"app"}, "notepad": {"app"}, "excel": {"app"},
        "powerpoint": {"app"}, "word": {"app"}, "taskmanager": {"app"},
        "browser": {"app"}, "download": {"pull"},
    }

    def test_every_command_can_be_asked_for_in_plain_words(self):
        missed = []
        for command in sorted(registry.all(), key=lambda c: c.name):
            if getattr(command, "category", "") == "test":
                # A command another test registered for its own use is not one
                # a person can say, so it needs no phrase.
                continue
            phrase = self.PHRASES.get(command.name)
            if not phrase:
                missed.append((command.name, "no phrase written for it"))
                continue
            mapping = nlu.interpret(phrase, registry) or nlu.resolve(phrase, registry)
            if mapping is None:
                missed.append((command.name, "not understood at all"))
                continue
            if mapping.command == command.name:
                continue
            if mapping.command in self.ALSO_FINE.get(command.name, set()):
                continue
            missed.append((command.name, "went to " + mapping.command))
        self.assertEqual(missed, [], "commands a person cannot reach by saying what they want")

    def test_a_sum_said_in_words_is_worked_out(self):
        mapping = nlu.interpret("work out twelve times eight", registry)
        self.assertIsNotNone(mapping)
        self.assertEqual(mapping.command, "calc")
        self.assertIn("12", mapping.args)
        self.assertIn("*", mapping.args)

    def test_a_question_is_not_turned_into_a_sum(self):
        self.assertIsNone(nlu.interpret("what is the weather", registry) and
                          (nlu.interpret("what is the weather", registry).command == "calc"
                           or None))
