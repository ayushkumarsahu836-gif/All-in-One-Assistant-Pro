"""The streaming ear, with no microphone and no model files.

The real model is 28 MB and is downloaded once; nothing here needs it. What is
tested is the wiring: that sound is handed over as it arrives, that the model's
own bookkeeping never reaches a person, and that a machine without the package
or without the model hears exactly as it did before.
"""
import unittest
from unittest import mock

from assistant import hearing, streaming

#: The recording path needs numpy, which travels with the hearing engine. On a
#: machine where it is not installed yet, there is nothing to test: the app
#: reports that the hearing engine is missing, and these tests say so too.
try:
    import numpy as _numpy  # noqa: F401
    HAVE_NUMPY = True
except Exception:
    HAVE_NUMPY = False


class _Stream:
    """What the recogniser hands back for one sentence: somewhere to put sound."""

    def __init__(self):
        self.samples = 0

    def accept_waveform(self, _rate, array):
        self.samples += len(array)


class FakeRecognizer:
    """Stands in for sherpa-onnx: it answers with whatever it was told to."""

    def __init__(self, answer="नमस्ते", endpoint=False):
        self.answer = answer
        self.endpoint = endpoint
        self.fed = 0
        self.reset_called = 0

    def create_stream(self):
        return _Stream()

    def is_ready(self, _stream):
        return False

    def decode_stream(self, _stream):
        pass

    def get_result(self, _stream):
        return self.answer

    def is_endpoint(self, _stream):
        return self.endpoint

    def reset(self, _stream):
        self.reset_called += 1


class CleaningTests(unittest.TestCase):
    def test_the_language_tag_is_not_words_he_said(self):
        self.assertEqual(streaming.clean("<hi> नमस्ते <sos/eos>"), "नमस्ते")

    def test_the_half_stripped_tag_the_engine_actually_returns(self):
        self.assertEqual(streaming.clean("hi>"), "")

    def test_ordinary_words_are_left_alone(self):
        self.assertEqual(streaming.clean("ओपन नोटपैड"), "ओपन नोटपैड")


@unittest.skipUnless(HAVE_NUMPY, "numpy comes with the hearing engine")
class StreamerTests(unittest.TestCase):
    def test_sound_is_handed_over_and_the_words_come_back(self):
        streamer = streaming.Streamer(FakeRecognizer("नमस्ते"))
        self.assertEqual(streamer.feed([0, 1000, -1000]), "नमस्ते")
        self.assertEqual(streamer.text(), "नमस्ते")

    def test_the_model_is_told_the_end_of_the_sentence(self):
        self.assertTrue(streaming.Streamer(FakeRecognizer(endpoint=True)).ended())

    def test_a_recogniser_that_fails_mid_sentence_does_not_lose_the_phrase(self):
        recognizer = FakeRecognizer("नमस्ते")
        streamer = streaming.Streamer(recognizer)

        def explode(*_args):
            raise RuntimeError("the model went wrong")

        recognizer.decode_stream = explode
        recognizer.is_ready = lambda _stream: True
        self.assertEqual(streamer.feed([0, 0]), "")


class AvailabilityTests(unittest.TestCase):
    def test_nothing_is_promised_when_the_package_is_not_there(self):
        with mock.patch.object(streaming, "available", return_value=(False, "no package")):
            self.assertIsNone(streaming.open_streamer(_Config()))

    def test_nothing_is_promised_when_the_model_is_not_downloaded(self):
        with mock.patch.object(streaming, "available", return_value=(True, "")), \
                mock.patch.object(streaming, "installed", return_value=False):
            self.assertIsNone(streaming.open_streamer(_Config()))

    def test_a_model_that_will_not_load_means_hearing_as_it_was(self):
        with mock.patch.object(streaming, "available", return_value=(True, "")), \
                mock.patch.object(streaming, "installed", return_value=True), \
                mock.patch.object(streaming, "build", side_effect=RuntimeError("bad model")):
            self.assertIsNone(streaming.open_streamer(_Config()))


@unittest.skipUnless(HAVE_NUMPY, "numpy comes with the hearing engine")
class RecordingTests(unittest.TestCase):
    """The phrase itself: fed as it arrives, and ended by the recogniser."""

    RATE = 16000

    def blocks(self, script):
        import numpy

        block = int(self.RATE * 0.1)
        for seconds, level in script:
            peak = int(level / 100.0 * 32768)
            for _ in range(max(1, int(round(seconds / 0.1)))):
                yield numpy.full(block, peak, dtype="int16")

    class CountingStream:
        def __init__(self, endpoint_after=None):
            self.blocks = 0
            self.endpoint_after = endpoint_after
            self.text_value = "नोटपैड खोलो"

        def feed(self, _array):
            self.blocks += 1
            return self.text_value if self.blocks > 3 else ""

        def ended(self):
            return self.endpoint_after is not None and self.blocks >= self.endpoint_after

        def text(self):
            return self.text_value

    def test_every_block_he_says_reaches_the_recogniser(self):
        stream = self.CountingStream()
        hearing.record_phrase(rate=self.RATE, blocks=self.blocks([(0.5, 2), (1.0, 60), (1.0, 2)]),
                              stream=stream)
        self.assertGreater(stream.blocks, 0, "the recogniser was given his sound")

    def test_the_words_so_far_are_handed_back_while_he_speaks(self):
        seen = []
        stream = self.CountingStream()
        hearing.record_phrase(rate=self.RATE, blocks=self.blocks([(0.5, 2), (1.0, 60), (1.0, 2)]),
                              stream=stream, on_partial=seen.append)
        self.assertTrue(seen, "a partial reading was handed back")
        self.assertEqual(seen[-1], "नोटपैड खोलो")

    def test_the_recogniser_hearing_the_end_ends_the_phrase_early(self):
        stream = self.CountingStream(endpoint_after=8)
        wav, _level, error = hearing.record_phrase(
            rate=self.RATE, blocks=self.blocks([(0.5, 2), (0.5, 60), (3.0, 2)]),
            stream=stream)
        self.assertEqual(error, "")
        self.assertTrue(wav, "the phrase was still recorded")
        self.assertLessEqual(stream.blocks, 12,
                             "it stopped when the recogniser said the sentence ended, "
                             "before the level rule's own silence had passed")

    def test_without_a_recogniser_nothing_changes(self):
        wav, _level, error = hearing.record_phrase(
            rate=self.RATE, blocks=self.blocks([(0.5, 2), (1.0, 60), (1.0, 2)]))
        self.assertEqual(error, "")
        self.assertTrue(wav)


class _Config:
    path = "/tmp/assistant-streaming-test/config.json"

    def get(self, name, default=None):
        return default


if __name__ == "__main__":
    unittest.main()


class BuiltOnceTests(unittest.TestCase):
    """Reading the recogniser from disk is the slow part, so it happens once."""

    class FakeStreamer:
        def __init__(self, recognizer, rate=16000):
            self.recognizer = recognizer

    def open_twice(self):
        from unittest import mock
        from assistant import streaming
        built = []

        def fake_build(folder, threads=2):
            built.append((str(folder), threads))
            return object()

        streaming._RECOGNISERS.clear()
        with mock.patch.object(streaming, "available", return_value=(True, "")), mock.patch.object(streaming, "installed", return_value=True), mock.patch.object(streaming, "build", side_effect=fake_build), mock.patch.object(streaming, "Streamer", self.FakeStreamer):
            first = streaming.open_streamer(object())
            second = streaming.open_streamer(object())
        return built, first, second

    def test_every_phrase_uses_the_same_recogniser(self):
        from assistant import streaming
        built, first, second = self.open_twice()
        self.assertEqual(len(built), 1, "the recogniser was read from disk twice")
        self.assertIsNotNone(first)
        self.assertIsNotNone(second)
        self.assertIs(first.recognizer, second.recognizer)
        streaming._RECOGNISERS.clear()

    def test_prewarm_reads_it_in_and_says_so(self):
        from unittest import mock
        from assistant import streaming
        streaming._RECOGNISERS.clear()
        with mock.patch.object(streaming, "available", return_value=(True, "")), mock.patch.object(streaming, "installed", return_value=True), mock.patch.object(streaming, "build", return_value=object()), mock.patch.object(streaming, "Streamer", self.FakeStreamer):
            self.assertTrue(streaming.prewarm(object()))
        streaming._RECOGNISERS.clear()

    def test_a_machine_without_the_ear_warms_nothing_and_does_not_fail(self):
        from unittest import mock
        from assistant import streaming
        with mock.patch.object(streaming, "available", return_value=(False, "no")):
            self.assertFalse(streaming.prewarm(object()))
