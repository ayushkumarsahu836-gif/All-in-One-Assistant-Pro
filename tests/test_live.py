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

    def test_waiting_for_the_name_then_one_sentence_then_acting(self):
        listener = self.make()
        self.assertEqual(listener.start(), "waiting")
        now = 0.0
        for level in (40, 50, 45):
            now += 0.2
            self.assertEqual(listener.tick(level, now), "")
        now += 2.0
        self.assertEqual(listener.tick(0, now), "listen", "the whole sentence is over")
        self.assertEqual(listener.state, "acting")
        self.assertEqual(listener.handle_text("assistant"), "wake")
        self.assertEqual(listener.state, "awake")
        self.assertEqual(listener.handle_text("open notepad"), "act")
        listener.finished_acting()
        self.assertEqual(listener.state, "waiting")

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
        listener.start()
        for phrase in self.ROOM:
            verdict = listener.handle_text(phrase)
            if verdict == "act":
                said.append(phrase)
                wrote.append(phrase)
        self.assertEqual(said, [], "the room must not make the app speak")
        self.assertEqual(wrote, [], "the room must not reach the answers pane")

    def test_after_the_name_a_command_acts_and_anything_else_is_answered(self):
        # "The commands are the computer-related things; the rest the assistant
        # can just do." A sentence that is not a command goes to the model, the
        # same as a typed line that no command matched.
        listener = live.LiveListener()
        listener.start()
        listener.handle_text("assistant")
        self.assertEqual(listener.handle_text("open notepad"), "act")
        listener.finished_acting()
        listener.handle_text("assistant")
        self.assertEqual(listener.handle_text("what is the weather"), "act")
        listener.finished_acting()
        listener.handle_text("assistant")
        self.assertEqual(listener.handle_text("write me a poem about the sea"), "ask")

    def test_before_the_name_it_does_nothing_at_all(self):
        listener = live.LiveListener()
        self.assertEqual(listener.handle_text("assistant"), "ignore", "it is off")
        listener.start()
        self.assertEqual(listener.handle_text("open notepad"), "ignore")

    def test_the_name_on_its_own_makes_no_sound(self):
        listener = live.LiveListener()
        listener.start()
        self.assertEqual(listener.handle_text("assistant"), "wake")
        self.assertEqual(listener.state, "awake")
        self.assertEqual(listener.last_words, "")

    def test_a_command_without_the_name_is_the_room(self):
        listener = live.LiveListener()
        listener.start()
        for phrase in ("open notepad", "what is the weather", "place Baripada"):
            self.assertEqual(listener.handle_text(phrase), "ignore", phrase)

    def test_the_name_he_gave_it_works_too(self):
        listener = live.LiveListener(name="jarvis")
        listener.start()
        self.assertEqual(listener.handle_text("jarvis"), "wake")
        self.assertEqual(listener.handle_text("open notepad"), "act")

    def test_the_window_closes_by_itself_when_he_says_nothing(self):
        listener = live.LiveListener(clock=lambda: 100.0, awake_seconds=10.0)
        listener.start()
        listener.handle_text("assistant")
        self.assertEqual(listener.state, "awake")
        listener.tick(0, 111.0)
        self.assertEqual(listener.state, "waiting", "the name was not followed by anything")

    def test_a_phrase_it_cannot_read_at_all_is_ignored_not_refused(self):
        def broken(_text):
            raise RuntimeError("the registry went wrong")

        listener = live.LiveListener(reads=broken)
        listener.start()
        listener.handle_text("assistant")
        self.assertEqual(listener.handle_text("open notepad"), "ask",
                         "a sentence it cannot read is still his, so it is answered")


class WakeWordTests(unittest.TestCase):
    def test_the_name_on_its_own_is_the_wake(self):
        for phrase in ("assistant", "Assistant.", "computer", "hey assistant", "ok computer"):
            self.assertTrue(live.is_wake(phrase), phrase)

    def test_a_sentence_that_starts_with_the_name_is_not_the_wake(self):
        # The name is the door, not a prefix: "assistant open notepad" said in
        # one breath is not how he wants to speak, and it is not the wake either.
        self.assertFalse(live.is_wake("assistant open notepad"))
        self.assertFalse(live.is_wake("computer what is the weather"))

    def test_his_own_name_for_it_is_a_wake(self):
        self.assertTrue(live.is_wake("nova", name="nova"))
        self.assertTrue(live.is_wake("hey nova", name="nova"))
        self.assertFalse(live.is_wake("nova open notepad", name="nova"))


class Heard:
    """What the microphone hands back: one phrase, or nothing."""

    def __init__(self, text="", ok=None, level=40):
        self.text = text
        self.ok = bool(text) if ok is None else ok
        self.level = level


class LiveSessionTests(unittest.TestCase):
    """The mode with ears, where the ears are a list of phrases."""

    def make(self, phrases, acts=None, name=""):
        heard = [Heard(phrase) for phrase in phrases]
        said = acts if acts is not None else []
        listener = live.LiveListener(name=name)
        listener.start()
        session = live.LiveSession(listener, hear=lambda: heard.pop(0) if heard else Heard(),
                                   act=lambda words: said.append(words))
        return session, said, listener

    def test_the_name_then_a_command_acts_and_the_door_shuts(self):
        session, said, listener = self.make(["assistant", "open notepad"])
        self.assertEqual(session.step(), "acted")
        self.assertEqual(said, ["open notepad"])
        self.assertEqual(listener.state, "waiting", "the name is needed again next time")

    def test_the_room_between_commands_does_nothing_at_all(self):
        session, said, listener = self.make(["the door is open", "can you pass the salt"])
        self.assertEqual(session.step(), "ignored")
        self.assertEqual(session.step(), "ignored")
        self.assertEqual(said, [])
        self.assertEqual(listener.state, "waiting")

    def test_the_name_with_nothing_after_it_closes_the_door_silently(self):
        session, said, listener = self.make(["assistant", ""])
        self.assertEqual(session.step(), "ignored")
        self.assertEqual(said, [])
        self.assertEqual(listener.state, "waiting")

    def test_a_question_after_the_name_is_answered_like_a_typed_line(self):
        session, said, listener = self.make(["assistant", "write me a poem about the sea"])
        self.assertEqual(session.step(), "acted")
        self.assertEqual(said, ["write me a poem about the sea"])

    def test_a_name_with_a_command_in_one_breath_is_not_the_door(self):
        # He said not to put the name in front of every command, so one breath
        # is not the door, and it is not acted on either.
        session, said, listener = self.make(["assistant open notepad"])
        self.assertEqual(session.step(), "ignored")
        self.assertEqual(said, [])

    def test_stopping_mid_turn_acts_on_nothing(self):
        session, said, listener = self.make(["assistant", "open notepad"])
        session.stop = lambda: True
        self.assertEqual(session.step(), "stopped")
        self.assertEqual(said, [])

    def test_a_turn_that_acts_never_says_what_it_heard(self):
        spoken = []
        heard = [Heard("assistant"), Heard("open notepad")]
        listener = live.LiveListener()
        listener.start()
        session = live.LiveSession(listener, hear=lambda: heard.pop(0),
                                   act=lambda words: None, say=lambda line: spoken.append(line))
        session.step()
        self.assertEqual(spoken, [], "nothing is said between commands")


class WakeLineTests(unittest.TestCase):
    """The line it says when the door opens, and the microphone waiting for it."""

    def make(self, wake_line="All-in-One Assistant Pro. Active. What is your command, sir?"):
        spoken = []
        waited = []
        heard = [Heard("assistant"), Heard("open notepad")]
        listener = live.LiveListener()
        listener.start()
        session = live.LiveSession(listener, hear=lambda: heard.pop(0),
                                   act=lambda words: None,
                                   say=lambda line: spoken.append(line),
                                   wake_line=wake_line,
                                   after_say=lambda: waited.append("waited"))
        return session, spoken, waited

    def test_the_line_is_said_once_the_door_opens(self):
        session, spoken, waited = self.make()
        session.step()
        self.assertEqual(len(spoken), 1)
        self.assertIn("Active. What is your command", spoken[0])

    def test_the_microphone_waits_for_the_line_to_finish(self):
        session, spoken, waited = self.make()
        session.step()
        self.assertEqual(waited, ["waited"], "the microphone must not open while it talks")

    def test_silent_means_no_line_and_no_wait(self):
        session, spoken, waited = self.make(wake_line="")
        session.step()
        self.assertEqual(spoken, [])
        self.assertEqual(waited, [])

    def test_the_line_is_not_said_for_a_command_that_is_not_addressed(self):
        session, spoken, waited = self.make()
        heard = [Heard("the door is open")]
        session.hear = lambda: heard.pop(0)
        session.step()
        self.assertEqual(spoken, [])


class LongTurnTests(unittest.TestCase):
    """The reel's flow: keep listening, he stops it, it answers."""

    def make(self, phrases, stopped=None):
        heard = [Heard(phrase) for phrase in phrases]
        said = []
        stop = {"now": False}
        if stopped is not None:
            stop["now"] = stopped
        turn = live.LongTurn(hear=lambda: heard.pop(0) if heard else Heard(),
                             act=lambda words: said.append(words),
                             stop=lambda: stop["now"],
                             is_stop=lambda text: text.strip().lower() in ("stop", "that is it"))
        return turn, said, stop

    def test_a_pause_in_the_middle_does_not_end_the_turn(self):
        turn, said, stop = self.make(["open", "notepad and", "type hello", "stop"])
        self.assertEqual(turn.run(), "acted")
        self.assertEqual(said, ["open notepad and type hello"])

    def test_the_stop_control_ends_the_turn_and_it_answers(self):
        turn, said, stop = self.make(["what is the weather"])
        stop["now"] = False
        turn.hear = lambda: Heard("what is the weather")
        # The control is pressed after the first phrase.
        calls = {"n": 0}

        def hear():
            calls["n"] += 1
            if calls["n"] == 1:
                return Heard("what is the weather")
            # The stop control is pressed while the microphone is open.
            stop["now"] = True
            return Heard("")

        turn.hear = hear
        self.assertEqual(turn.run(), "acted")
        self.assertEqual(said, ["what is the weather"])

    def test_nothing_said_answers_nothing(self):
        turn, said, stop = self.make(["stop"])
        self.assertEqual(turn.run(), "empty")
        self.assertEqual(said, [])

    def test_a_turn_cannot_run_forever(self):
        now = {"t": 0.0}

        def clock():
            now["t"] += 10.0
            return now["t"]

        turn = live.LongTurn(hear=lambda: Heard("and another thing"),
                             act=lambda words: None, clock=clock, longest_seconds=60.0)
        self.assertEqual(turn.run(), "acted")


class LongTurnCueTests(unittest.TestCase):
    """The one word at the start: how a man who cannot see it knows it is listening."""

    def make(self, phrases, on=True):
        heard = [Heard(phrase) for phrase in phrases]
        events = []

        def hear():
            events.append("hear")
            return heard.pop(0) if heard else Heard()

        turn = live.LongTurn(
            hear=hear,
            act=lambda words: events.append("act:" + words),
            stop=lambda: False,
            cue=live.long_cue({"long_dictation": on}),
            say=lambda words: events.append("say:" + words),
            after_say=lambda: events.append("voice off"),
        )
        return turn, events

    def test_the_word_listening_is_said_once_before_the_microphone_opens(self):
        turn, events = self.make(["open notepad", "stop"])
        turn.run()
        self.assertEqual(events.count("say:Listening."), 1, events)
        self.assertEqual(events[0], "say:Listening.")
        self.assertEqual(events[1], "voice off")
        self.assertEqual(events[2], "hear")

    def test_the_microphone_opens_only_after_the_word_has_finished(self):
        turn, events = self.make(["what is the weather", "stop"])
        turn.run()
        first_hear = events.index("hear")
        self.assertLess(events.index("say:Listening."), events.index("voice off"))
        self.assertLess(events.index("voice off"), first_hear,
                        "the microphone must not open while the word is still being said")
        self.assertEqual(events[-1], "act:what is the weather")

    def test_no_word_when_long_dictation_is_off(self):
        self.assertEqual(live.long_cue({}), "")
        turn, events = self.make(["open notepad", "stop"], on=False)
        turn.run()
        self.assertEqual([event for event in events if event.startswith("say:")], [])
        self.assertEqual(events[0], "voice off")


if __name__ == "__main__":
    unittest.main()
