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
        self.assertEqual(listener.state, "awake",
                         "live listening keeps the door open after an answer")

    def test_one_turn_mode_shuts_the_door_after_the_answer(self):
        listener = live.LiveListener(clock=lambda: 0.0, keep_listening=False)
        listener.start()
        listener.handle_text("assistant")
        listener.handle_text("open notepad")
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
    """The rule he asked for: a sentence that is not a command leaves no trace.

    He changed one part of this on 29 December: a command no longer needs the
    name in front of it. "explorer kholo" opens it and "Jarvis, explorer kholo"
    opens it, because a name before every command was the thing he said not to
    do. What still holds is the rest of it: chatter, a television and two people
    talking are not commands, and they leave nothing at all - no sound, no line
    on the screen, no refusal.
    """

    ROOM = (
        # Sentences from a room that no command reads as.
        "the door is open",
        "can you pass the salt",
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

    def test_a_command_needs_no_name_in_front_of_it(self):
        # His words, on the reel: "explorer kholo" has to open it, and so does
        # "Jarvis, explorer kholo". The name is not a gate in front of a command.
        for phrase in ("explorer kholo", "open file explorer", "open notepad",
                       "Jarvis, explorer kholo", "jarvis open notepad"):
            listener = live.LiveListener(name="jarvis")
            listener.start()
            self.assertEqual(listener.handle_text(phrase), "act", phrase)
            self.assertNotIn("jarvis", listener.last_words.lower(),
                             "the name is not part of the command")

    def test_a_question_without_the_name_is_not_answered(self):
        # The one thing the room must not cause is an answer said out loud, so a
        # question still needs the door. A command does not.
        listener = live.LiveListener()
        listener.start()
        for phrase in ("write me a poem about the sea", "why is the sky blue"):
            self.assertEqual(listener.handle_text(phrase), "ignore", phrase)

    def test_a_command_on_its_own_shuts_the_door_behind_it(self):
        # A command acts without the name, and the door shuts again afterwards:
        # the room does not become a conversation just because one sentence in
        # it happened to be a command.
        listener = live.LiveListener()
        listener.start()
        self.assertEqual(listener.handle_text("open notepad"), "act")
        listener.finished_acting()
        self.assertEqual(listener.state, "waiting")
        self.assertEqual(listener.handle_text("why is the sky blue"), "ignore")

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
        self.assertEqual(listener.handle_text("write me a poem about the sea"), "ignore")

    def test_the_name_on_its_own_makes_no_sound(self):
        listener = live.LiveListener()
        listener.start()
        self.assertEqual(listener.handle_text("assistant"), "wake")
        self.assertEqual(listener.state, "awake")
        self.assertEqual(listener.last_words, "")

    def test_a_command_without_the_name_acts(self):
        listener = live.LiveListener()
        listener.start()
        for phrase in ("open notepad", "what is the weather", "place Baripada"):
            listener = live.LiveListener()
            listener.start()
            self.assertEqual(listener.handle_text(phrase), "act", phrase)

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


class ConversationTests(unittest.TestCase):
    """A phrase that is not a command is a question, and it is answered.

    Before this, both kinds of phrase were handed to the command table, which has
    nothing to say about a question: he asked something, the door shut, and he
    heard silence. That silence is the fault he described as live listening not
    working.
    """

    def make(self, phrases, answer=None):
        heard = [Heard(phrase) for phrase in phrases]
        acted, answered = [], []
        listener = live.LiveListener()
        listener.start()
        session = live.LiveSession(
            listener, hear=lambda: heard.pop(0) if heard else Heard(),
            act=lambda words: acted.append(words),
            answer=(lambda words: answered.append(words)) if answer is None else answer)
        return session, acted, answered, listener

    def test_a_question_after_the_name_is_answered_and_not_run(self):
        session, acted, answered, _listener = self.make(
            ["assistant", "what is the capital of France"])
        self.assertEqual(session.step(), "acted")
        self.assertEqual(answered, ["what is the capital of France"])
        self.assertEqual(acted, [], "a question is not handed to the command table")

    def test_a_command_is_run_and_never_sent_to_the_model(self):
        session, acted, answered, _listener = self.make(["assistant", "open notepad"])
        self.assertEqual(session.step(), "acted")
        self.assertEqual(acted, ["open notepad"])
        self.assertEqual(answered, [])

    def test_the_conversation_goes_on_without_the_name(self):
        session, acted, answered, listener = self.make(
            ["assistant", "who wrote the Ramcharitmanas", "open notepad",
             "and what is the second one"])
        session.step()
        self.assertEqual(listener.state, "awake", "the door stays open")
        session.step()
        session.step()
        self.assertEqual(answered, ["who wrote the Ramcharitmanas",
                                    "and what is the second one"])
        self.assertEqual(acted, ["open notepad"])

    def test_a_question_leaves_the_door_open_for_the_next_turn(self):
        session, _acted, answered, listener = self.make(["assistant", "why is the sky blue"])
        session.step()
        self.assertEqual(answered, ["why is the sky blue"])
        self.assertEqual(listener.state, "awake")

    def test_without_an_answer_every_phrase_still_goes_to_act(self):
        # Nothing that was there before is taken away: a caller that passes no
        # answer callback behaves exactly as it did.
        heard = [Heard("assistant"), Heard("why is the sky blue")]
        acted = []
        listener = live.LiveListener()
        listener.start()
        session = live.LiveSession(listener, hear=lambda: heard.pop(0),
                                   act=lambda words: acted.append(words))
        session.step()
        self.assertEqual(acted, ["why is the sky blue"])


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

    def test_the_name_then_a_command_acts_and_it_keeps_listening(self):
        session, said, listener = self.make(["assistant", "open notepad"])
        self.assertEqual(session.step(), "acted")
        self.assertEqual(said, ["open notepad"])
        self.assertEqual(listener.state, "awake",
                         "live listening stays open for the next thing he says")

    def test_the_room_between_commands_does_nothing_at_all(self):
        session, said, listener = self.make(["the door is open", "can you pass the salt"])
        self.assertEqual(session.step(), "ignored")
        self.assertEqual(session.step(), "ignored")
        self.assertEqual(said, [])
        self.assertEqual(listener.state, "waiting")

    def test_the_name_with_nothing_after_it_stays_open_in_silence(self):
        session, said, listener = self.make(["assistant", ""])
        self.assertEqual(session.step(), "ignored")
        self.assertEqual(said, [], "nothing at all is said about the quiet")
        self.assertEqual(listener.state, "awake",
                         "the door stays open, and closes by itself after a while")

    def test_a_question_after_the_name_is_answered_like_a_typed_line(self):
        session, said, listener = self.make(["assistant", "write me a poem about the sea"])
        self.assertEqual(session.step(), "acted")
        self.assertEqual(said, ["write me a poem about the sea"])

    def test_a_name_with_a_command_in_one_breath_acts_on_the_command(self):
        # "Jarvis, open notepad" is one breath, and it is his sentence: the name
        # opens the door and the command is what it opens it for.
        session, said, listener = self.make(["jarvis, open notepad"], name="jarvis")
        self.assertEqual(session.step(), "acted")
        self.assertEqual(said, ["open notepad"])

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


class LiveTurnTests(unittest.TestCase):
    """How it works now: the name opens it, it answers when he stops, it stays."""

    def make(self, phrases, keep=True):
        heard = [Heard(phrase) for phrase in phrases]
        said = []
        spoken = []
        listener = live.LiveListener(keep_listening=keep)
        listener.start()
        session = live.LiveSession(
            listener, hear=lambda: heard.pop(0) if heard else Heard(),
            act=lambda words: said.append(words),
            say=lambda line: spoken.append(line),
            cue=live.LISTENING_CUE,
            is_stop=lambda text: " ".join(text.lower().split()) == "stop")
        return session, listener, said, spoken

    def test_the_name_then_two_things_without_saying_it_again(self):
        session, listener, said, _spoken = self.make(
            ["assistant", "open notepad", "what is the weather"])
        self.assertEqual(session.step(), "acted")
        self.assertEqual(listener.state, "awake", "the door stays open after an answer")
        self.assertEqual(session.step(), "acted")
        self.assertEqual(said, ["open notepad", "what is the weather"])

    def test_the_word_is_said_each_time_the_microphone_opens_again(self):
        session, _listener, _said, spoken = self.make(["assistant", "open notepad"])
        session.step()
        self.assertEqual(spoken, [], "the wake line is the only thing said first")
        session.reopen()
        self.assertEqual(spoken, [live.LISTENING_CUE])

    def test_nothing_is_said_when_the_door_has_shut(self):
        session, _listener, _said, spoken = self.make(["assistant", "open notepad"], keep=False)
        session.step()
        session.reopen()
        self.assertEqual(spoken, [])

    def test_stop_ends_the_turn_and_the_mode_waits_for_the_name(self):
        session, listener, said, _spoken = self.make(
            ["assistant", "open notepad", "stop", "the door is open"])
        self.assertEqual(session.step(), "acted")
        self.assertEqual(session.step(), "stopped_turn")
        self.assertEqual(listener.state, "waiting", "stop ends the turn, not the mode")
        self.assertEqual(session.step(), "ignored", "the room is invisible again")
        self.assertEqual(said, ["open notepad"])

    def test_the_door_closes_by_itself_after_a_while_of_quiet(self):
        clock = {"t": 0.0}
        listener = live.LiveListener(clock=lambda: clock["t"], awake_seconds=25.0,
                                     keep_listening=True)
        listener.start()
        self.assertEqual(listener.handle_text("assistant"), "wake")
        listener.finished_acting()
        self.assertEqual(listener.state, "awake")
        clock["t"] = 30.0
        listener.tick(0)
        self.assertEqual(listener.state, "waiting")

    def test_one_turn_shuts_the_door_when_it_is_told_to(self):
        _session, listener, _said, _spoken = self.make(["assistant", "open notepad"], keep=False)
        listener.start()
        listener.handle_text("assistant")
        listener.finished_acting()
        self.assertEqual(listener.state, "waiting")


class TheReadingThatStopsChangingTests(unittest.TestCase):
    """Acting on a reading that has settled, instead of on a fixed gap of silence."""

    def clock(self, times):
        state = {"i": 0}

        def now():
            moment = times[min(state["i"], len(times) - 1)]
            state["i"] += 1
            return moment

        return now

    def test_a_reading_that_keeps_changing_never_fires(self):
        # He is still talking: every reading is a different one.
        phrase = live.EarlyPhrase(clock=self.clock([0.0, 0.2, 0.4, 0.6]))
        self.assertFalse(phrase.feed("open"))
        self.assertFalse(phrase.feed("open file"))
        self.assertFalse(phrase.feed("open file explorer"))
        self.assertFalse(phrase.ready())

    def test_a_reading_that_has_settled_fires_once_it_is_a_command(self):
        phrase = live.EarlyPhrase(clock=self.clock([0.0, 0.0, 0.7]))
        self.assertFalse(phrase.feed("open file explorer"))
        self.assertFalse(phrase.feed("open file explorer"), "not yet, it has only just settled")
        self.assertTrue(phrase.feed("open file explorer"), "settled, and it is a command")
        self.assertEqual(phrase.text, "open file explorer")

    def test_a_settled_reading_that_is_not_a_command_keeps_listening(self):
        # A question, or the room: it settles, and it is still not something to
        # stop for. The phrase goes on and the normal rule ends it.
        phrase = live.EarlyPhrase(clock=self.clock([0.0, 0.0, 2.0, 3.0]))
        phrase.feed("write me a poem about the sea")
        phrase.feed("write me a poem about the sea")
        self.assertFalse(phrase.feed("write me a poem about the sea"))
        self.assertFalse(phrase.ready())

    def test_going_to_sleep_fires_at_once(self):
        # The one phrase that ends itself: it is short, it is fixed, and the reel
        # shows it recognised the moment it is said.
        phrase = live.EarlyPhrase(clock=self.clock([0.0]))
        self.assertTrue(phrase.feed("go to sleep"))
        self.assertEqual(phrase.text, "go to sleep")

    def test_the_name_is_not_part_of_what_settles(self):
        phrase = live.EarlyPhrase(clock=self.clock([0.0, 0.0, 0.7]))
        phrase.feed("jarvis open notepad")
        phrase.feed("jarvis open notepad")
        self.assertTrue(phrase.feed("jarvis open notepad"))


class TheSleepPhraseTests(unittest.TestCase):
    """Going to sleep is recognised in the words he actually says."""

    def test_the_ways_he_might_say_it(self):
        for phrase in ("go to sleep", "standby", "sleep mode", "go to standby",
                       "so jao", "so jaao", "band ho jao"):
            self.assertTrue(live.listening.is_sleep(phrase), phrase)

    def test_sleep_on_its_own_still_means_the_computer(self):
        # "sleep" is the command that sends the computer to sleep, and the
        # assistant must not steal a word that already means something here.
        self.assertFalse(live.listening.is_sleep("sleep"))
        self.assertFalse(live.listening.is_sleep("sleep the computer"))

    def test_it_works_in_devanagari_too(self):
        self.assertTrue(live.listening.is_sleep("\u0938\u094b \u091c\u093e\u0913"))

    def test_the_room_does_not_put_it_to_sleep(self):
        for phrase in ("the sleep mode on the phone", "i am going to sleep now please stop",
                       "sleeping bag", ""):
            self.assertFalse(live.listening.is_sleep(phrase), phrase)


class StandbyTests(unittest.TestCase):
    """Asleep: the room is the room, and the name brings it back."""

    def make(self, phrases):
        heard = [Heard(phrase) for phrase in phrases]
        slept, spoken, acted = [], [], []
        listener = live.LiveListener()
        listener.start()
        session = live.LiveSession(
            listener, hear=lambda: heard.pop(0) if heard else Heard(),
            act=lambda words: acted.append(words), say=lambda line: spoken.append(line),
            sleep=lambda: slept.append(True), woke=lambda: None)
        return session, listener, slept, spoken, acted

    def test_the_sleep_phrase_puts_it_away_with_nothing_in_front_of_it(self):
        session, listener, slept, _spoken, acted = self.make(["go to sleep"])
        self.assertEqual(session.step(), "slept")
        self.assertEqual(slept, [True], "the interface goes away first")
        self.assertEqual(listener.state, "standby")
        self.assertEqual(acted, [], "nothing is run on the way out")

    def test_while_it_is_asleep_a_command_does_nothing(self):
        session, listener, _slept, spoken, acted = self.make(["go to sleep", "open notepad"])
        session.step()
        self.assertEqual(session.step(), "ignored")
        self.assertEqual(acted, [])
        self.assertEqual(spoken, [], "a room with a command in it is still a room")

    def test_the_name_brings_it_back(self):
        session, listener, _slept, _spoken, acted = self.make(
            ["go to sleep", "assistant", "open notepad"])
        session.step()
        # The name is the door: the turn it opens is the sentence after it.
        self.assertEqual(session.step(), "acted")
        self.assertEqual(listener.state, "awake")
        self.assertEqual(acted, ["open notepad"])

    def test_saying_wake_up_also_brings_it_back(self):
        session, listener, _slept, _spoken, _acted = self.make(["go to sleep", "wake up", ""])
        session.step()
        session.step()
        self.assertEqual(listener.state, "awake", "wake up is the name, in plain words")


if __name__ == "__main__":
    unittest.main()


class PlainCommandSoonerTests(unittest.TestCase):
    """A reading that is plainly a command is acted on sooner, and never cut off."""

    def phrase(self, clock, reads=lambda said: True):
        return live.EarlyPhrase(seconds=0.55, plain_seconds=0.35,
                                reads=reads, clock=lambda: clock[0])

    def test_a_plain_command_is_acted_on_before_the_full_wait(self):
        clock = [0.0]
        early = self.phrase(clock)
        self.assertFalse(early.feed("open downloads"))
        clock[0] = 0.36
        self.assertTrue(early.feed("open downloads"))
        self.assertEqual(early.text, "open downloads")

    def test_a_reading_that_trails_off_on_a_joining_word_waits(self):
        clock = [0.0]
        early = self.phrase(clock)
        self.assertFalse(early.feed("search for"))
        clock[0] = 0.36
        self.assertFalse(early.feed("search for"), "it may still be growing")
        clock[0] = 0.60
        self.assertTrue(early.feed("search for"))

    def test_something_that_is_not_a_command_never_ends_the_phrase(self):
        clock = [0.0]
        early = self.phrase(clock, reads=lambda said: False)
        self.assertFalse(early.feed("the door is open"))
        clock[0] = 2.0
        self.assertFalse(early.feed("the door is open"))
        self.assertFalse(early.fired)

    def test_the_plain_window_is_shorter_than_the_patient_one(self):
        self.assertLess(live.PLAIN_SECONDS, live.STABLE_SECONDS)
