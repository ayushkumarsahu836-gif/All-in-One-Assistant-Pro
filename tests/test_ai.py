"""Tests for the local AI layer, against a real HTTP server on this machine.

The server below is a stand-in for Ollama. It speaks the same two addresses,
so these tests exercise the real request, the real JSON and the real failure
paths. They do not prove anything about a real model's answers, and they say
nothing about Ollama on Windows.
"""
import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from assistant import ai
from assistant.cli import dispatch
from assistant.commands import ai_cmd
from tests.helpers import make_context


class FakeOllama(BaseHTTPRequestHandler):
    models = ["llama3.2"]
    reply = "This is the answer from the model."
    status = 200
    body = None
    seen = []

    def log_message(self, *args):  # keep the test output clean
        return

    def _send(self, payload, status=200):
        raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        FakeOllama.seen.append(("GET", self.path))
        if self.path != "/api/tags":
            self._send({"error": "not found"}, 404)
            return
        self._send({"models": [{"name": name} for name in FakeOllama.models]})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        payload = json.loads(self.rfile.read(length) or b"{}")
        FakeOllama.seen.append(("POST", self.path, payload))
        if self.path != "/api/generate":
            self._send({"error": "not found"}, 404)
            return
        if FakeOllama.status != 200:
            self._send({"error": "the model fell over"}, FakeOllama.status)
            return
        if FakeOllama.body is not None:
            self._send(FakeOllama.body)
            return
        self._send({"response": FakeOllama.reply, "done": True})


class ServerTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeOllama)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.endpoint = "http://127.0.0.1:" + str(cls.server.server_address[1])

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        FakeOllama.models = ["llama3.2"]
        FakeOllama.reply = "This is the answer from the model."
        FakeOllama.status = 200
        FakeOllama.body = None
        FakeOllama.seen = []


class ClientTests(ServerTestCase):
    def test_the_model_list_is_read(self):
        self.assertEqual(ai.models(self.endpoint), ["llama3.2"])

    def test_a_question_is_sent_and_the_answer_comes_back(self):
        answer = ai.ask("what is two plus two", "llama3.2", self.endpoint)
        self.assertEqual(answer, "This is the answer from the model.")
        sent = [entry for entry in FakeOllama.seen if entry[0] == "POST"][0][2]
        self.assertEqual(sent["model"], "llama3.2")
        self.assertEqual(sent["prompt"], "what is two plus two")
        self.assertFalse(sent["stream"])

    def test_an_empty_question_is_refused(self):
        with self.assertRaises(ai.AIError):
            ai.ask("   ", "llama3.2", self.endpoint)

    def test_no_model_is_refused(self):
        with self.assertRaises(ai.AIError):
            ai.ask("hello", "", self.endpoint)

    def test_a_server_that_is_not_there_is_a_plain_message(self):
        with self.assertRaises(ai.AIError) as caught:
            ai.models("http://127.0.0.1:9")
        self.assertIn("nothing answered", str(caught.exception))

    def test_a_server_error_is_reported_with_its_code(self):
        FakeOllama.status = 500
        with self.assertRaises(ai.AIError) as caught:
            ai.ask("hello", "llama3.2", self.endpoint)
        self.assertIn("500", str(caught.exception))

    def test_an_answer_that_is_not_json_is_reported(self):
        FakeOllama.body = b"this is not json"
        with self.assertRaises(ai.AIError) as caught:
            ai.ask("hello", "llama3.2", self.endpoint)
        self.assertIn("could not be read", str(caught.exception))

    def test_an_empty_answer_is_never_passed_off_as_one(self):
        FakeOllama.body = {"response": "   "}
        with self.assertRaises(ai.AIError) as caught:
            ai.ask("hello", "llama3.2", self.endpoint)
        self.assertIn("nothing", str(caught.exception))

    def test_the_endpoint_default_and_trailing_slash(self):
        self.assertEqual(ai.endpoint_of(""), ai.DEFAULT_ENDPOINT)
        self.assertEqual(ai.endpoint_of("http://localhost:11434/"), "http://localhost:11434")


class AskCommandTests(ServerTestCase):
    def context(self, tmp, **kwargs):
        context, output, scripted = make_context(tmp, **kwargs)
        context.config.set("ai_endpoint", self.endpoint)
        return context, output

    def test_the_answer_is_spoken(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output = self.context(tmp)
            context.config.set("ai_model", "llama3.2")
            result = dispatch("ask", ["what", "is", "two", "plus", "two"], context)
        self.assertTrue(result.ok, result.text)
        self.assertEqual(result.text, "This is the answer from the model.")

    def test_one_model_is_chosen_and_remembered(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output = self.context(tmp)
            result = dispatch("ask", ["hello"], context)
            self.assertEqual(context.config.get("ai_model"), "llama3.2")
        self.assertTrue(result.ok, result.text)

    def test_several_models_ask_which_one(self):
        FakeOllama.models = ["llama3.2", "qwen2.5"]
        with tempfile.TemporaryDirectory() as tmp:
            context, _output = self.context(tmp)
            result = dispatch("ask", ["hello"], context)
        self.assertFalse(result.ok)
        self.assertIn("Several models", result.text)
        self.assertIn("qwen2.5", result.text)

    def test_no_server_says_how_to_start_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output = self.context(tmp)
            context.config.set("ai_endpoint", "http://127.0.0.1:9")
            result = dispatch("ask", ["hello"], context)
        self.assertFalse(result.ok)
        self.assertIn("No local AI model is set up", result.text)
        self.assertIn("ollama.com", result.text)

    def test_an_empty_question_asks_for_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output = self.context(tmp)
            result = dispatch("ask", [], context)
        self.assertFalse(result.ok)
        self.assertIn("What should I ask", result.text)

    def test_a_failing_model_never_invents_an_answer(self):
        FakeOllama.status = 500
        with tempfile.TemporaryDirectory() as tmp:
            context, _output = self.context(tmp)
            context.config.set("ai_model", "llama3.2")
            result = dispatch("ask", ["hello"], context)
        self.assertFalse(result.ok)
        self.assertIn("could not answer", result.text)
        self.assertIn("Nothing was invented", result.text)

    def test_the_models_command_lists_what_is_there(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output = self.context(tmp)
            result = dispatch("models", [], context)
        self.assertTrue(result.ok, result.text)
        self.assertIn("llama3.2", result.text)

    def test_the_models_command_with_no_server_is_plain(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output = self.context(tmp)
            context.config.set("ai_endpoint", "http://127.0.0.1:9")
            result = dispatch("models", [], context)
        self.assertFalse(result.ok)
        self.assertIn("No local AI model is set up", result.text)


if __name__ == "__main__":
    unittest.main()
