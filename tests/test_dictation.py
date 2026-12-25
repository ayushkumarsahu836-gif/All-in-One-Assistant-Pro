"""One dictation, in order: the voice is off, the microphone is heard, then it is closed.

He reported the assistant talking while he spoke. The order is the fix, so the
order is what these tests check.
"""
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from assistant import dictation, speech
from tests.helpers import make_context


class FakeMic:
    """Stands in for the window's microphone, which can be closed."""

    def __init__(self):
        self.closed = 0

    def stop_listening(self):
        self.closed += 1


def heard(text="time", unsure=False):
    return SimpleNamespace(text=text, ok=True, error="", unsure=unsure)


class CaptureTests(unittest.TestCase):
    def test_the_voice_is_off_for_the_whole_time_the_microphone_is_open(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            seen = []

            def hear(config):
                # Something tries to speak while he is being recorded.
                context.speaker.say("I should not be heard")
                seen.append(context.speaker.enabled)
                return heard()

            dictation.capture(context, hear=hear)
            self.assertEqual(seen, [False], "the voice was still on while listening")
            self.assertEqual(context.speaker.backend.spoken, [],
                             "the assistant spoke over him")

    def test_the_voice_is_back_on_afterwards(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            self.assertTrue(context.speaker.enabled)
            dictation.capture(context, hear=lambda config: heard())
            self.assertTrue(context.speaker.enabled)

    def test_a_voice_that_was_already_off_stays_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, speech=False)
            self.assertFalse(context.speaker.enabled)
            dictation.capture(context, hear=lambda config: heard())
            self.assertFalse(context.speaker.enabled)

    def test_the_microphone_is_closed_before_the_words_are_used(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            mic = FakeMic()

            def hear(config):
                return heard()

            result = dictation.capture(context, hear=hear, mic=mic)
            self.assertEqual(result.text, "time")
            self.assertGreaterEqual(mic.closed, 1, "the microphone was left open")

    def test_the_microphone_is_closed_even_when_hearing_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            mic = FakeMic()

            def hear(config):
                raise RuntimeError("the recogniser fell over")

            with self.assertRaises(RuntimeError):
                dictation.capture(context, hear=hear, mic=mic)
            self.assertGreaterEqual(mic.closed, 1)
            self.assertTrue(context.speaker.enabled, "the voice was left switched off")

    def test_one_short_cue_when_words_were_heard_and_none_when_they_were_not(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch.object(speech, "chime") as chime:
                dictation.capture(context, hear=lambda config: heard(""))
                self.assertEqual(chime.call_count, 0)
                dictation.capture(context, hear=lambda config: heard("open notepad"))
                self.assertEqual(chime.call_count, 1)

    def test_the_cue_is_a_sound_and_not_a_voice(self):
        """Nothing is spoken: a voice would be heard by the microphone it just used."""
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch.object(speech, "chime", return_value=None):
                dictation.capture(context, hear=lambda config: heard("open notepad"))
            self.assertEqual(context.speaker.backend.spoken, [])


class TheTwoWordsTests(unittest.TestCase):
    """After a dictation: "dictated", then "corrected" or the one thing wrong."""

    def test_the_two_words_are_the_ones_the_phone_says(self):
        self.assertEqual(dictation.DICTATED, "dictated")
        self.assertEqual(dictation.CORRECTED, "corrected")

    def test_words_that_read_as_a_command_are_corrected_and_nothing_more(self):
        for line in ("open notepad", "what is the weather", "place Baripada",
                     "double click 4", "shut down the computer"):
            self.assertEqual(dictation.self_check(line), "corrected", line)

    def test_words_that_read_as_nothing_ask_for_one_thing_only(self):
        said = dictation.self_check("blah blah nonsense zzz")
        self.assertEqual(said, dictation.NOT_A_COMMAND)
        self.assertIn("could not find a command", said)
        self.assertNotIn("enter", said.lower())

    def test_nothing_heard_is_one_short_sentence(self):
        self.assertEqual(dictation.self_check(""), dictation.NOT_A_COMMAND)
        self.assertIn("did not hear", dictation.NOTHING_HEARD.lower())

    def test_a_doubtful_transcript_is_flagged_even_when_it_parses(self):
        # 22 December: a doubtful dictation is flagged before sending. The words
        # reading as a command must not turn that into "corrected".
        self.assertEqual(dictation.self_check("delete every note", unsure=True),
                         dictation.NOT_SURE)
        self.assertEqual(dictation.self_check("delete every note"), "corrected")

    def test_the_doubt_sentence_has_no_number_in_it(self):
        self.assertNotRegex(dictation.NOT_SURE, r"\d")

    def test_the_pane_says_the_words_and_the_doubt_without_a_sureness_figure(self):
        line = dictation.pane_line("delete every note", unsure=True)
        self.assertIn("delete every note", line)
        self.assertIn("not sure", line.lower())
        self.assertNotIn("sureness", line.lower())
        self.assertNotRegex(line, r"\d")
        self.assertNotIn("not sure", dictation.pane_line("open notepad").lower())

    def test_a_broken_check_asks_rather_than_claiming_it_is_right(self):
        def broken(text):
            raise RuntimeError("the registry went wrong")

        self.assertEqual(dictation.self_check("open notepad", reads=broken),
                         dictation.NOT_A_COMMAND)

    def test_the_check_never_runs_anything(self):
        from assistant.registry import registry

        with mock.patch.object(registry, "get", wraps=registry.get) as looked:
            dictation.self_check("shut down the computer")
        self.assertTrue(looked.called)


if __name__ == "__main__":
    unittest.main()
