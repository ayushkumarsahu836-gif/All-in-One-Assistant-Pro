"""Tests for the AI layer, against a fake provider on this machine.

The server below answers the OpenAI-compatible addresses that GitHub Models and
any other gateway use, and the Ollama addresses too. These tests exercise the
real request, the real headers, the real JSON and the real failure paths. No
real model was called, and nothing here says anything about GitHub Models or
Ollama on a real machine.
"""
import json
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from assistant import ai
from assistant.cli import dispatch
from tests.helpers import make_context


class FakeProvider(BaseHTTPRequestHandler):
    reply = "This is the answer from the model."
    status = 200
    body = None
    delay = 0.0
    models = ["llama3.2"]
    seen = []

    def log_message(self, *args):
        return

    def _send(self, payload, status=200):
        raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        try:
            self.wfile.write(raw)
        except BrokenPipeError:
            pass

    def _record(self, payload=None):
        FakeProvider.seen.append(
            {
                "method": self.command,
                "path": self.path,
                "auth": self.headers.get("Authorization", ""),
                "payload": payload,
            }
        )

    def do_GET(self):
        self._record()
        if self.path == "/api/tags":
            self._send({"models": [{"name": name} for name in FakeProvider.models]})
            return
        self._send({"error": "not found"}, 404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        payload = json.loads(self.rfile.read(length) or b"{}")
        self._record(payload)
        if FakeProvider.delay:
            time.sleep(FakeProvider.delay)
        if FakeProvider.status != 200:
            self._send({"error": "no"}, FakeProvider.status)
            return
        if FakeProvider.body is not None:
            self._send(FakeProvider.body)
            return
        if self.path.endswith("/chat/completions"):
            self._send({"choices": [{"message": {"role": "assistant", "content": FakeProvider.reply}}]})
            return
        if self.path == "/api/chat":
            self._send({"message": {"role": "assistant", "content": FakeProvider.reply}})
            return
        if self.path == "/api/pull":
            self._send({"status": "success"})
            return
        if self.path == "/api/generate":
            self._send({"response": FakeProvider.reply})
            return
        self._send({"error": "not found"}, 404)


class ServerTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeProvider)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:" + str(cls.server.server_address[1])

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        FakeProvider.reply = "This is the answer from the model."
        FakeProvider.status = 200
        FakeProvider.body = None
        FakeProvider.delay = 0.0
        FakeProvider.models = ["llama3.2"]
        FakeProvider.seen = []

    def remote(self, tmp, **kwargs):
        """A context set up like a remote provider, pointing at the fake server."""
        context, output, scripted = make_context(tmp, **kwargs)
        context.config.set("ai_provider", "openai")
        context.config.set("ai_base_url", self.base + "/v1")
        context.config.set("ai_key", "test-key-123")
        context.config.set("ai_model", "test-model")
        return context, output, scripted

    def local(self, tmp, **kwargs):
        context, output, scripted = make_context(tmp, **kwargs)
        context.config.set("ai_provider", "ollama")
        context.config.set("ai_base_url", self.base)
        context.config.set("ai_model", "llama3.2")
        return context, output, scripted


class ClientTests(ServerTestCase):
    def test_a_remote_answer_comes_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            answer = ai.ask("what is two plus two", context.config)
        self.assertEqual(answer, FakeProvider.reply)

    def test_the_key_is_sent_as_a_bearer_token(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            ai.ask("hello", context.config)
        sent = FakeProvider.seen[-1]
        self.assertEqual(sent["path"], "/v1/chat/completions")
        self.assertEqual(sent["auth"], "Bearer test-key-123")
        self.assertEqual(sent["payload"]["model"], "test-model")

    def test_a_refused_key_says_so(self):
        FakeProvider.status = 401
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            with self.assertRaises(ai.AIError) as caught:
                ai.ask("hello", context.config)
        self.assertIn("refused the key", str(caught.exception))

    def test_a_missing_model_or_address_says_so(self):
        FakeProvider.status = 404
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            with self.assertRaises(ai.AIError) as caught:
                ai.ask("hello", context.config)
        self.assertIn("no such model or address", str(caught.exception))

    def test_a_server_that_never_answers_gives_up(self):
        FakeProvider.delay = 0.6
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            started = time.monotonic()
            with self.assertRaises(ai.AIError):
                ai.ask("hello", context.config, timeout=0.2)
            self.assertLess(time.monotonic() - started, 5.0)

    def test_an_answer_that_is_not_json_is_reported(self):
        FakeProvider.body = b"this is not json"
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            with self.assertRaises(ai.AIError) as caught:
                ai.ask("hello", context.config)
        self.assertIn("could not be read", str(caught.exception))

    def test_an_empty_answer_is_never_passed_off_as_one(self):
        FakeProvider.body = {"choices": [{"message": {"content": "   "}}]}
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            with self.assertRaises(ai.AIError) as caught:
                ai.ask("hello", context.config)
        self.assertIn("nothing", str(caught.exception))

    def test_no_key_is_refused_before_any_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            context.config.set("ai_key", "")
            before = len(FakeProvider.seen)
            with self.assertRaises(ai.AIError) as caught:
                ai.ask("hello", context.config)
            self.assertEqual(len(FakeProvider.seen), before)
        self.assertIn("no key", str(caught.exception))

    def test_no_model_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            context.config.set("ai_model", "")
            with self.assertRaises(ai.AIError):
                ai.ask("hello", context.config)

    def test_an_empty_question_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            with self.assertRaises(ai.AIError):
                ai.ask("   ", context.config)

    def test_the_local_provider_uses_its_own_addresses(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.local(tmp)
            answer = ai.ask("hello", context.config)
        self.assertEqual(answer, FakeProvider.reply)
        self.assertEqual(FakeProvider.seen[-1]["path"], "/api/generate")
        self.assertEqual(FakeProvider.seen[-1]["auth"], "")


class SettingsTests(unittest.TestCase):
    def test_github_is_the_default_and_has_a_fixed_address(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            self.assertEqual(ai.provider_of(context.config), "github")
            self.assertEqual(ai.base_url_of(context.config), ai.GITHUB_BASE)

    def test_a_key_is_never_shown_whole(self):
        self.assertEqual(ai.mask(""), "not set")
        self.assertEqual(ai.mask("abc"), "set, hidden")
        masked = ai.mask("ghp_abcdefghijklmnop")
        self.assertNotIn("abcdefghij", masked)
        self.assertIn("hidden", masked)

    def test_openrouter_has_its_own_address(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("ai_provider", "openrouter")
            self.assertEqual(ai.base_url_of(context.config), ai.OPENROUTER_BASE)
            self.assertEqual(ai.base_url_of(context.config), "https://openrouter.ai/api/v1")

    def test_gemini_has_its_openai_compatible_address(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("ai_provider", "gemini")
            self.assertEqual(ai.base_url_of(context.config), ai.GEMINI_BASE)
            self.assertIn("generativelanguage.googleapis.com", ai.base_url_of(context.config))

    def test_every_provider_has_a_setup_line_and_an_example_model(self):
        for name in ai.PROVIDERS:
            self.assertIn(name, ai.SETUP)
            self.assertIn(name, ai.EXAMPLES)
        self.assertIn("openrouter.ai/keys", ai.SETUP["openrouter"])
        self.assertIn("aistudio.google.com/apikey", ai.SETUP["gemini"])

    def test_the_named_models_are_listed_by_name(self):
        text = " ".join(ai.PROVIDERS.values()) + " ".join(ai.SETUP.values()) + " ".join(ai.NAMED_MODELS.values())
        for name in ("OpenRouter", "Gemini", "Llama", "Gemma", "Meta"):
            self.assertIn(name, text)

    def test_github_is_still_the_default_after_adding_providers(self):
        self.assertEqual(ai.DEFAULT_PROVIDER, "github")
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            self.assertEqual(ai.provider_of(context.config), "github")

    def test_an_unknown_provider_falls_back_to_github(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("ai_provider", "something-else")
            self.assertEqual(ai.provider_of(context.config), "github")


class NewProviderTests(ServerTestCase):
    """The same request, sent to a fake server standing in for the new providers."""

    def at(self, tmp, provider, key, model):
        context, output, scripted = make_context(tmp)
        context.config.set("ai_provider", provider)
        context.config.set("ai_base_url", self.base + "/v1")
        context.config.set("ai_key", key)
        context.config.set("ai_model", model)
        return context, output, scripted

    def test_openrouter_gets_the_key_and_the_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.at(
                tmp, "openrouter", "sk-or-secret", "meta-llama/llama-3.1-70b-instruct")
            answer = ai.ask("hello there", context.config)
        self.assertEqual(answer, FakeProvider.reply)
        self.assertEqual(FakeProvider.seen[-1]["auth"], "Bearer sk-or-secret")
        self.assertEqual(FakeProvider.seen[-1]["payload"]["model"], "meta-llama/llama-3.1-70b-instruct")

    def test_gemini_gets_the_key_the_same_way(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.at(
                tmp, "gemini", "AIza-secret", "gemini-2.0-flash")
            answer = ai.ask("hello there", context.config)
        self.assertEqual(answer, FakeProvider.reply)
        self.assertEqual(FakeProvider.seen[-1]["auth"], "Bearer AIza-secret")

    def test_a_bad_key_at_a_new_provider_is_a_plain_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.at(tmp, "openrouter", "wrong", "x")
            FakeProvider.status = 401
            try:
                with self.assertRaises(ai.AIError) as caught:
                    ai.ask("hello", context.config)
            finally:
                FakeProvider.status = 200
        self.assertIn("refused the key", str(caught.exception))

    def test_the_key_is_still_masked_in_the_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = self.at(
                tmp, "gemini", "AIza-very-secret-value", "gemini-2.0-flash")
            result = dispatch("aimodel", [], context)
        self.assertIn("gemini", result.text)
        self.assertIn("hidden", result.text)
        self.assertNotIn("very-secret", result.text)


class AskCommandTests(ServerTestCase):
    def test_the_answer_is_given(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            result = dispatch("ask", ["what", "is", "two", "plus", "two"], context)
        self.assertTrue(result.ok, result.text)
        self.assertEqual(result.text, FakeProvider.reply)

    def test_no_model_says_what_to_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            context.config.set("ai_model", "")
            result = dispatch("ask", ["hello"], context)
        self.assertFalse(result.ok)
        self.assertIn("No AI model is set up", result.text)
        self.assertIn("settings set ai_model", result.text)

    def test_a_refused_key_is_a_plain_message(self):
        FakeProvider.status = 401
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            result = dispatch("ask", ["hello"], context)
        self.assertFalse(result.ok)
        self.assertIn("could not answer", result.text)
        self.assertIn("Nothing was invented", result.text)

    def test_an_empty_question_asks_for_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            result = dispatch("ask", [], context)
        self.assertFalse(result.ok)
        self.assertIn("What should I ask", result.text)


class ChatCommandTests(ServerTestCase):
    def test_a_turn_is_answered_and_remembered(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            first = dispatch("chat", ["hello", "there"], context)
            second = dispatch("chat", ["again"], context)
            saved = (Path(context.config.path).parent / "chat.json").read_text(encoding="utf-8")
        self.assertTrue(first.ok, first.text)
        self.assertEqual(second.text, FakeProvider.reply)
        self.assertIn("hello there", saved)

    def test_the_history_goes_with_the_next_question(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            dispatch("chat", ["first"], context)
            dispatch("chat", ["second"], context)
        sent = [entry for entry in FakeProvider.seen if entry["path"].endswith("/chat/completions")]
        self.assertEqual(len(sent), 2)
        self.assertEqual(len(sent[1]["payload"]["messages"]), 3)

    def test_clearing_starts_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            dispatch("chat", ["first"], context)
            cleared = dispatch("chat", ["clear"], context)
            again = dispatch("chat", [], context)
        self.assertIn("cleared", cleared.text)
        self.assertIn("no conversation yet", again.text)

    def test_no_model_is_a_plain_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            context.config.set("ai_model", "")
            result = dispatch("chat", ["hello"], context)
        self.assertFalse(result.ok)
        self.assertIn("No AI model is set up", result.text)


class StatusTests(ServerTestCase):
    def test_the_status_masks_the_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            result = dispatch("aimodel", [], context)
        self.assertTrue(result.ok)
        self.assertIn("openai", result.text)
        self.assertIn("test-model", result.text)
        self.assertNotIn("test-key-123", result.text)

    def test_the_status_for_the_local_provider_lists_models(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.local(tmp)
            result = dispatch("aimodel", [], context)
        self.assertIn("llama3.2", result.text)

    def test_models_explains_itself_for_a_remote_provider(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            result = dispatch("models", [], context)
        self.assertTrue(result.ok)
        self.assertIn("keeps its own list of models", result.text)

    def test_models_lists_the_local_ones(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.local(tmp)
            result = dispatch("models", [], context)
        self.assertTrue(result.ok)
        self.assertIn("llama3.2", result.text)


class PullTests(ServerTestCase):
    def test_a_remote_provider_refuses_to_download_anything(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            result = dispatch("pull", ["llama3.2"], context)
        self.assertFalse(result.ok)
        self.assertIn("not downloaded onto this computer", result.text)
        self.assertFalse([entry for entry in FakeProvider.seen if entry["path"] == "/api/pull"])

    def test_the_local_provider_asks_first_and_can_be_cancelled(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, scripted = self.local(tmp, answers=["no"])
            result = dispatch("pull", ["llama3.2"], context)
        self.assertTrue(result.ok)
        self.assertIn("Cancelled", result.text)
        self.assertTrue(any("gigabytes" in prompt for prompt in scripted.prompts))
        self.assertFalse([entry for entry in FakeProvider.seen if entry["path"] == "/api/pull"])

    def test_a_confirmed_local_pull_downloads_and_chooses_the_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.local(tmp, answers=["yes"])
            context.config.set("ai_model", "")
            result = dispatch("pull", ["llama3.2"], context)
            self.assertEqual(context.config.get("ai_model"), "llama3.2")
        self.assertTrue(result.ok, result.text)
        self.assertIn("ready", result.text)


if __name__ == "__main__":
    unittest.main()
