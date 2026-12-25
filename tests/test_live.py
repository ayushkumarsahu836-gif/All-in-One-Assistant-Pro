"""Live listening, with no microphone: the gate, the end of a phrase, and silence.

The microphone is the only part that cannot be proven here, so everything else
is: whether a level is speech, when a phrase has finished, and the rule that
keeps the room invisible when the mode is on.
"""
import unittest

from assistant import live
from assistant.commands import load_all

#: The command list is what "reads as a command" is measured against, so it has
#: to be loaded before any of this is asked.
load_all()


class LevelGateTests(unittest.TestCase):
    def test_a_quiet_room_is_never_speech(self):
        gate = live.LevelGate()
        for level in (0, 2, 5, 3, 6):
            self.assertFalse(gate.feed(level), level)

    def test_a_loud_room_starts_a_phrase(self):
        gate = live.LevelGate()
        self.assertTrue(gate.feed(40))

    def test_a_trailing_word_is_not_cut_off(self):
        # Once a phrase is going, it takes real quiet to stop it, not a level
        # that is merely lower than the one that started it.
        gate = live.LevelGate()
        gate.feed(40)
        self.assertTrue(gate.feed(12), "a quieter moment is still the same phrase")
        self.assertFalse(gate.feed(5), "real quiet stops it")


class EndOfPhraseTests(unittest.TestCase):
    def test_a_short_gap_between_words_does_not_end_the_sentence(self):
        phrase = live.EndOfPhrase()
        self.assertEqual(phrase.feed(True, 0.0), "speech")
        self.assertEqual(phrase.feed(False, 0.3), "speech")
        self.assertEqual(phrase.feed(True, 0.5), "speech")

    def test_silence_for_long_enough_ends_it(self):
        phrase = live.EndOfPhrase()
        phrase.feed(True, 0.0)
        self.assertEqual(phrase.feed(False, 1.0), "speech")
        self.assertEqual(phrase.feed(False, 1.3), "ended")

    def test_nothing_said_is_never_an_end(self):
        phrase = live.EndOfPhrase()
        for moment in (0.0, 5.0, 60.0):
            self.assertEqual(phrase.feed(False, moment), "quiet")

    def test_a_phrase_cannot_run_forever(self):
        phrase = live.EndOfPhrase()
        phrase.feed(True, 0.0)
        self.assertEqual(phrase.feed(True, 20.0), "ended")

    def test_after_an_end_it_starts_clean(self):
        phrase = live.EndOfPhrase()
        phrase.feed(True, 0.0)
        phrase.feed(False, 2.0)
        self.assertEqual(phrase.feed(False, 3.0), "quiet")


class StateTests(unittest.TestCase):
    def make(self):
        return live.LiveListener(clock=lambda: 0.0)

    def test_it_does_nothing_until_it_is_turned_on(self):
        listener = self.make()
        self.assertEqual(listener.state, "off")
        self.assertEqual(listener.tick(80), "")

    def test_on_listening_a_phrase_and_acting(self):
        listener = self.make()
        self.assertEqual(listener.start(), "listening")
        now = 0.0
        for level in (40, 50, 45):
            now += 0.2
            self.assertEqual(listener.tick(level, now), "")
        now += 2.0
        self.assertEqual(listener.tick(0, now), "listen", "the whole sentence is over")
        self.assertEqual(listener.state, "acting")
        self.assertEqual(listener.handle_text("assistant open notepad"), "act")
        listener.finished_acting()
        self.assertEqual(listener.state, "listening")

    def test_while_acting_it_does_not_start_another_phrase(self):
        listener = self.make()
        listener.start()
        listener.tick(40, 0.0)
        self.assertEqual(listener.tick(0, 2.0), "listen")
        self.assertEqual(listener.tick(80, 2.1), "", "no second phrase while acting")

    def test_off_means_off(self):
        listener = self.make()
        listener.start()
        self.assertEqual(listener.stop(), "off")
        self.assertEqual(listener.tick(80, 1.0), "")
        self.assertEqual(listener.state, "off")


class TheRoomStaysInvisibleTests(unittest.TestCase):
    """The rule he asked for: a phrase that is not for the app leaves no trace."""

    ROOM = (
        # Sentences that would parse as commands if the name were not required.
        # This is why the name is required.
        "the door is open",
        "shut the window it is cold",
        "can you pass the salt",
        "shut the window it is cold",
        "what time does the bus come",
        "put the kettle on",
        "did you see the match last night",
        "turn the light off when you go",
        "i am going to the market",
        "",
        "   ",
        "mmm",
    )

    def test_none_of_it_reaches_anything_that_speaks_or_writes(self):
        said, wrote = [], []
        listener = live.LiveListener()
        for phrase in self.ROOM:
            verdict = listener.handle_text(phrase)
            if verdict == "act":
                said.append(phrase)
                wrote.append(phrase)
        self.assertEqual(said, [], "the room must not make the app speak")
        self.assertEqual(wrote, [], "the room must not reach the answers pane")

    def test_a_command_addressed_to_the_app_acts(self):
        listener = live.LiveListener()
        for phrase in ("assistant open notepad", "hey assistant what is the weather",
                       "computer place Baripada", "assistant, set a timer for ten minutes"):
            self.assertEqual(listener.handle_text(phrase), "act", phrase)

    def test_a_command_without_the_name_is_left_alone(self):
        listener = live.LiveListener()
        for phrase in ("open notepad", "what is the weather", "place Baripada"):
            self.assertEqual(listener.handle_text(phrase), "ignore", phrase)

    def test_the_name_in_front_is_taken_off_before_the_command_runs(self):
        listener = live.LiveListener()
        listener.handle_text("assistant open notepad")
        self.assertEqual(listener.last_words, "open notepad")

    def test_the_name_he_gave_it_works_too(self):
        listener = live.LiveListener(name="jarvis")
        self.assertEqual(listener.handle_text("jarvis open notepad"), "act")

    def test_a_phrase_it_cannot_read_at_all_is_ignored_not_refused(self):
        def broken(_text):
            raise RuntimeError("the registry went wrong")

        listener = live.LiveListener(reads=broken)
        self.assertEqual(listener.handle_text("assistant open notepad"), "ignore")


class WakeWordTests(unittest.TestCase):
    def test_the_name_in_front_is_taken_off(self):
        self.assertEqual(live.strip_wake("assistant open notepad"), "open notepad")
        self.assertEqual(live.strip_wake("Assistant, open notepad"), "open notepad")
        self.assertEqual(live.strip_wake("hey assistant open notepad"), "open notepad")

    def test_the_name_alone_is_not_a_command(self):
        self.assertEqual(live.strip_wake("assistant"), "")
        self.assertEqual(live.strip_wake("hey assistant"), "")

    def test_the_name_has_to_be_in_front(self):
        self.assertEqual(live.strip_wake("open notepad assistant"), "")
        self.assertEqual(live.strip_wake("i told the assistant to open notepad"), "")

    def test_his_own_name_for_it_is_added(self):
        self.assertEqual(live.strip_wake("nova open notepad", name="nova"), "open notepad")
        self.assertEqual(live.strip_wake("hey nova open notepad", name="nova"), "open notepad")


if __name__ == "__main__":
    unittest.main()
