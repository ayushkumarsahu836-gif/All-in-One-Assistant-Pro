"""Chatterbox as one more voice engine: local weights, and the hosted route.

Three things are checked here as much as the code:

* it is in the ordinary engine list, chosen like any other, and never chosen
  automatically, because of the size and the CPU cost;
* a missing package, a missing key or a refused key comes back as words, not
  as a crash;
* a reply longer than the hosted service accepts is split, never dropped.
"""
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from assistant import catalog, speech
from assistant.config import Config
from assistant.speech import (
    ChatterboxApiBackend,
    ChatterboxBackend,
    chatterbox_language_code,
    chatterbox_language_name,
    chunks_for_api,
)


class FakeResponse:
    def __init__(self, body: bytes):
        self._body = body

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeService:
    """Stands in for fal: a JSON answer, then the sound file it points at."""

    def __init__(self, audio: bytes = b"RIFF....WAVEfmt "):
        self.audio = audio
        self.requests = []

    def __call__(self, request, timeout=90):
        if isinstance(request, str):
            self.requests.append(("fetch", request))
            return FakeResponse(self.audio)
        payload = json.loads(request.data.decode("utf-8"))
        self.requests.append(("post", payload, request.headers.get("Authorization")))
        return FakeResponse(json.dumps({"audio": {"url": "https://example.test/sound.wav"}}).encode())

    @property
    def posts(self):
        return [item for item in self.requests if item[0] == "post"]


class EngineListTests(unittest.TestCase):
    def test_both_routes_are_in_the_engine_list(self):
        self.assertIn("chatterbox", speech.BACKENDS)
        self.assertIn("chatterbox-api", speech.BACKENDS)

    def test_neither_is_picked_automatically(self):
        def only_chatterbox(name, *args, **kwargs):
            if name in ("chatterbox", "chatterbox-api"):
                backend = speech.Backend()
                backend.name = name
                backend.available = True
                return backend
            return None

        with mock.patch("assistant.speech._build_backend", side_effect=only_chatterbox):
            automatic = speech.detect_backend()
            chosen = speech.detect_backend(preferred="chatterbox")
            chosen_api = speech.detect_backend(preferred="chatterbox-api")
        self.assertEqual(automatic.name, "none")
        self.assertEqual(chosen.name, "chatterbox")
        self.assertEqual(chosen_api.name, "chatterbox-api")

    def test_the_settings_screen_lists_both_with_a_reason(self):
        with mock.patch("assistant.winutil.have_module", return_value=False):
            rows = speech.describe_backends()
        names = [row[0] for row in rows]
        self.assertIn("chatterbox", names)
        self.assertIn("chatterbox-api", names)
        reasons = {row[0]: row[2] for row in rows}
        self.assertIn("chatterbox-tts", reasons["chatterbox"])
        self.assertIn("chatterbox_api_key", reasons["chatterbox-api"])

    def test_the_catalog_has_a_row_for_each(self):
        for name in ("chatterbox", "chatterbox-api"):
            self.assertIn(name, catalog.SPEECH_LINES)
            self.assertIn(name, catalog.DEPENDENCIES)
            self.assertIn(name, catalog.LANGUAGES)

    def test_the_default_settings_choose_nothing_new(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Config.load(str(Path(tmp) / "config.json"))
        self.assertEqual(config.get("speech_backend"), "")
        self.assertEqual(config.get("chatterbox_language"), "en")
        self.assertEqual(config.get("chatterbox_t3"), "")
        self.assertEqual(config.get("chatterbox_api_key"), "")
        self.assertNotIn("conversation_voice", config.keys())

    def test_a_speaker_chosen_by_name_carries_the_language(self):
        with mock.patch("assistant.winutil.have_module", return_value=True):
            speaker = speech.Speaker(preferred="chatterbox", chatterbox_language="hi")
        self.assertEqual(speaker.backend.name, "chatterbox")
        self.assertEqual(speaker.backend.language, "hi")


class LanguageTests(unittest.TestCase):
    def test_hindi_from_several_spellings(self):
        for spelling in ("hi", "HI", "hi-IN", "Hindi", "hindi"):
            self.assertEqual(chatterbox_language_code(spelling), "hi", spelling)

    def test_a_language_it_does_not_speak_is_refused(self):
        for spelling in ("klingon", "xx", "xx-YY", "zz-ZZ"):
            self.assertEqual(chatterbox_language_code(spelling), "", spelling)

    def test_empty_means_nothing_chosen(self):
        self.assertEqual(chatterbox_language_code(""), "")
        self.assertEqual(chatterbox_language_name(""), "english")

    def test_the_hosted_service_wants_the_name(self):
        self.assertEqual(chatterbox_language_name("hi"), "hindi")
        self.assertEqual(chatterbox_language_name("Hindi"), "hindi")
        self.assertEqual(chatterbox_language_name("en"), "english")

    def test_all_twenty_three_languages_are_there(self):
        self.assertEqual(len(speech.CHATTERBOX_LANGUAGES), 23)


class ChunkTests(unittest.TestCase):
    def test_short_text_is_one_piece(self):
        self.assertEqual(chunks_for_api("Hello there."), ["Hello there."])

    def test_no_piece_is_over_the_limit(self):
        text = "This is a sentence that goes on for a while. " * 20
        pieces = chunks_for_api(text)
        self.assertGreater(len(pieces), 1)
        for piece in pieces:
            self.assertLessEqual(len(piece), speech.CHATTERBOX_API_CHUNK)

    def test_a_single_long_word_is_cut_not_dropped(self):
        pieces = chunks_for_api("a" * 700)
        self.assertEqual(sum(len(piece) for piece in pieces), 700)
        self.assertTrue(all(len(piece) <= 300 for piece in pieces))

    def test_hindi_sentences_split_on_the_danda(self):
        text = "नमस्ते। आज मौसम बहुत अच्छा है। कृपया मुझे समय बताइए।"
        pieces = chunks_for_api(text)
        self.assertTrue(pieces)
        self.assertIn("नमस्ते।", pieces[0])

    def test_empty_text_is_no_pieces(self):
        self.assertEqual(chunks_for_api("   "), [])


class LocalBackendTests(unittest.TestCase):
    def test_without_the_package_it_says_what_to_install(self):
        with mock.patch("assistant.winutil.have_module", return_value=False):
            backend = ChatterboxBackend()
        self.assertFalse(backend.available)
        self.assertIn("chatterbox-tts", backend.problem)
        self.assertIn("3.2 GB", backend.problem)

    def test_the_default_language_is_english(self):
        with mock.patch("assistant.winutil.have_module", return_value=False):
            backend = ChatterboxBackend()
        self.assertEqual(backend.language, "en")

    def test_a_chosen_language_is_kept(self):
        with mock.patch("assistant.winutil.have_module", return_value=False):
            backend = ChatterboxBackend(language="hindi")
        self.assertEqual(backend.language, "hi")

    def test_an_unknown_language_falls_back_to_english(self):
        with mock.patch("assistant.winutil.have_module", return_value=False):
            backend = ChatterboxBackend(language="klingon")
        self.assertEqual(backend.language, "en")

    def test_it_is_built_from_the_settings(self):
        with mock.patch("assistant.winutil.have_module", return_value=False):
            backend = speech._build_backend("chatterbox", 0, 100, "", "", "",
                                            chatterbox_model="/tmp/weights",
                                            chatterbox_language="hi",
                                            chatterbox_t3="v2")
        self.assertEqual(backend.model, "/tmp/weights")
        self.assertEqual(backend.language, "hi")
        self.assertEqual(backend.t3, "v2")


class MemoryGuardTests(unittest.TestCase):
    def test_a_small_machine_is_refused_in_words(self):
        with mock.patch("assistant.winutil.have_module", return_value=True), \
                mock.patch("assistant.catalog.machine_memory_gb", return_value=2.0):
            backend = ChatterboxBackend()
            with self.assertRaises(RuntimeError) as caught:
                backend._load()
        self.assertIn("GB of memory", str(caught.exception))
        self.assertIn("chatterbox-api", str(caught.exception))

    def test_a_large_machine_is_not_refused_for_memory(self):
        with mock.patch("assistant.winutil.have_module", return_value=True), \
                mock.patch("assistant.catalog.machine_memory_gb", return_value=8.0):
            backend = ChatterboxBackend()
            with self.assertRaises(RuntimeError) as caught:
                backend._load()
        self.assertNotIn("GB of memory", str(caught.exception))


class HostedBackendTests(unittest.TestCase):
    def test_without_a_key_it_says_where_one_comes_from(self):
        backend = ChatterboxApiBackend()
        self.assertFalse(backend.available)
        self.assertIn("chatterbox_api_key", backend.problem)
        self.assertIn("fal.ai", backend.problem)

    def test_it_asks_for_hindi_and_plays_what_comes_back(self):
        service = FakeService()
        played = []
        with mock.patch("assistant.speech.play_wav", lambda path, volume=100: played.append(path)):
            backend = ChatterboxApiBackend(key="k", language="hi", opener=service)
            self.assertTrue(backend.available)
            backend.speak("नमस्ते, आप कैसे हैं?")
        self.assertEqual(len(played), 1)
        self.assertEqual(len(service.posts), 1)
        _kind, payload, auth = service.posts[0]
        self.assertEqual(payload["voice"], "hindi")
        self.assertEqual(payload["text"], "नमस्ते, आप कैसे हैं?")
        self.assertEqual(auth, "Key k")
        self.assertEqual(service.requests[-1][0], "fetch")

    def test_a_long_reply_goes_in_pieces(self):
        service = FakeService()
        with mock.patch("assistant.speech.play_wav", lambda path, volume=100: None):
            backend = ChatterboxApiBackend(key="k", opener=service)
            backend.speak("word " * 200)
        self.assertGreaterEqual(len(service.posts), 3)
        for _kind, payload, _auth in service.posts:
            self.assertLessEqual(len(payload["text"]), speech.CHATTERBOX_API_CHUNK)

    def test_a_refused_key_is_plain_words(self):
        def refuse(request, timeout=90):
            raise urllib.error.HTTPError("https://fal.run", 401, "Unauthorized", {}, None)

        backend = ChatterboxApiBackend(key="bad", opener=refuse)
        with self.assertRaises(RuntimeError) as caught:
            backend.speak("hello")
        self.assertIn("refused the key", str(caught.exception))

    def test_no_network_is_plain_words(self):
        def broken(request, timeout=90):
            raise urllib.error.URLError("no route to host")

        backend = ChatterboxApiBackend(key="k", opener=broken)
        with self.assertRaises(RuntimeError) as caught:
            backend.speak("hello")
        self.assertIn("nothing answered", str(caught.exception))

    def test_an_answer_without_audio_is_plain_words(self):
        def empty(request, timeout=90):
            return FakeResponse(json.dumps({"audio": {}}).encode())

        backend = ChatterboxApiBackend(key="k", opener=empty)
        with self.assertRaises(RuntimeError) as caught:
            backend.speak("hello")
        self.assertIn("without a sound file", str(caught.exception))

    def test_the_key_is_masked_in_the_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            from assistant.commands import load_all
            from assistant.cli import build_context, dispatch

            load_all()
            config = Config.load(str(Path(tmp) / "config.json"))
            config.set("chatterbox_api_key", "fal-secret-value")
            context = build_context(config, out=lambda text: None)
            result = dispatch("settings", [], context)
        self.assertIn("set, hidden", result.text)
        self.assertNotIn("fal-secret-value", result.text)


if __name__ == "__main__":
    unittest.main()
