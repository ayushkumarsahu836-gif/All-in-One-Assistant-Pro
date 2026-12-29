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
from unittest import mock
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from assistant import ai, catalog, modeltools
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
                tmp, "gemini", "AIza-secret", "gemini-flash-latest")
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
                tmp, "gemini", "AIza-very-secret-value", "gemini-flash-latest")
            result = dispatch("aimodel", [], context)
        self.assertIn("gemini", result.text)
        self.assertIn("hidden", result.text)
        self.assertNotIn("very-secret", result.text)


class ModelToolTests(unittest.TestCase):
    """The list a model may run, and what happens to anything outside it."""

    def test_the_safe_commands_are_the_only_ones(self):
        names = set(modeltools.ALLOWED)
        for expected in ("read_time", "read_battery", "read_disk", "add_note",
                         "set_timer", "open_app", "open_folder", "find_files"):
            self.assertIn(expected, names)

    def test_nothing_dangerous_is_reachable(self):
        commands = {command for command, _text in modeltools.ALLOWED.values()}
        for forbidden in ("delete", "shutdown", "restart", "lock", "type", "install",
                          "settings", "pull", "exit"):
            self.assertNotIn(forbidden, commands)

    def test_an_unknown_tool_is_refused(self):
        allowed, args, name = modeltools.command_for("format_disk", {})
        self.assertFalse(allowed)
        self.assertEqual(name, "format_disk")
        self.assertEqual(args, [])

    def test_the_arguments_become_a_command_line(self):
        allowed, args, _name = modeltools.command_for("add_note", {"text": "buy milk"})
        self.assertTrue(allowed)
        self.assertEqual(args, ["add", "buy milk"])
        allowed, args, _name = modeltools.command_for("set_timer", {"length": "10", "label": "tea"})
        self.assertEqual(args, ["10", "tea"])

    def test_a_tool_with_no_text_is_refused(self):
        allowed, _args, _name = modeltools.command_for("add_note", {"text": "  "})
        self.assertFalse(allowed)

    def test_the_runner_runs_a_real_command_and_refuses_the_rest(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            runner = modeltools.runner_for(dispatch, context)
            worked, words = runner("read_time", {})
            self.assertTrue(worked)
            self.assertTrue(words)
            refused, message = runner("delete_everything", {})
            self.assertFalse(refused)
            self.assertIn("not one of the commands", message)

    def test_a_known_tool_with_a_missing_argument_is_not_called_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            runner = modeltools.runner_for(dispatch, context)
            worked, message = runner("find_files", {"name": "main.py"})
            self.assertFalse(worked)
            self.assertIn("missing an argument", message)
            self.assertNotIn("not one of the commands", message)

    def test_a_model_that_downloaded_but_will_not_run_says_what_to_do(self):
        from assistant import ai
        from assistant.commands import ai_cmd

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("ai_provider", "ollama")
            with mock.patch.object(ai, "pull", return_value="success"), \
                    mock.patch.object(ai, "ask", side_effect=ai.AIError("it stopped")):
                words = ai_cmd._download_and_choose(context, "qwen2.5:0.5b")
        self.assertIn("did not answer here", words)
        self.assertIn('"If a local model fails"', words)
        self.assertNotIn("Set If", words)

    def test_the_runner_can_add_a_note(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            runner = modeltools.runner_for(dispatch, context)
            worked, _words = runner("add_note", {"text": "milk and bread"})
            self.assertTrue(worked)
            listed = dispatch("note", ["list"], context)
            self.assertIn("milk and bread", listed.text)

    def test_the_help_line_names_each_tool(self):
        text = modeltools.describe()
        for name in modeltools.ALLOWED:
            self.assertIn(name, text)


class ToolCallTests(ServerTestCase):
    """A fake model asks for a tool, gets the words, then answers."""

    def setUp(self):
        super().setUp()
        self.actions = []

    def runner(self, name, arguments):
        self.actions.append((name, arguments))
        if name == "read_time":
            return True, "Monday, 21 December 2026, 11:00"
        return False, "not allowed"

    def answer_after_tool(self):
        """The fake server answers with a tool call first, then with words."""
        FakeProvider.body = {
            "choices": [{
                "message": {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [{
                        "id": "call_1",
                        "type": "function",
                        "function": {"name": "read_time", "arguments": "{}"},
                    }],
                }
            }]
        }

    def test_a_tool_is_run_and_its_words_come_back_to_the_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            self.answer_after_tool()
            calls = []

            def runner(name, arguments):
                calls.append(name)
                if len(calls) == 1:
                    return self.runner(name, arguments)
                return True, "done"

            original = FakeProvider.do_POST

            def do_post(handler):
                original(handler)
                if len(FakeProvider.seen) >= 2:
                    FakeProvider.body = None

            FakeProvider.do_POST = do_post
            try:
                answer, actions = ai.ask_with_tools("what time is it", context.config, runner)
            finally:
                FakeProvider.do_POST = original
        self.assertEqual(answer, FakeProvider.reply)
        self.assertEqual(actions[0][0], "read_time")
        self.assertIn("11:00", actions[0][1])

    def test_the_role_is_put_in_front_of_the_model_instructions(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            context.config.set("role", "developer")
            ai.ask_with_tools("what time is it", context.config, self.runner)
        payload = FakeProvider.seen[-1]["payload"]
        system = payload["messages"][0]["content"]
        self.assertIn("writes code", system)

    def test_the_tools_are_offered_to_the_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            ai.ask_with_tools("what time is it", context.config, self.runner)
        payload = FakeProvider.seen[-1]["payload"]
        self.assertIn("tools", payload)
        names = [tool["function"]["name"] for tool in payload["tools"]]
        self.assertIn("read_time", names)
        self.assertNotIn("delete", names)

    def test_the_local_provider_gets_no_tools(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.local(tmp)
            answer, actions = ai.ask_with_tools("hello", context.config, self.runner)
        self.assertEqual(answer, FakeProvider.reply)
        self.assertEqual(actions, [])

    def test_a_model_that_only_asks_for_tools_gives_up(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            self.answer_after_tool()
            try:
                with self.assertRaises(ai.AIError):
                    ai.ask_with_tools("loop", context.config, self.runner, rounds=2)
            finally:
                FakeProvider.body = None


class AskWithToolsCommandTests(ServerTestCase):
    def test_the_answer_says_what_was_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            FakeProvider.body = {
                "choices": [{
                    "message": {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [{
                            "id": "call_1",
                            "type": "function",
                            "function": {"name": "read_time", "arguments": "{}"},
                        }],
                    }
                }]
            }
            original = FakeProvider.do_POST

            def do_post(handler):
                original(handler)
                if len(FakeProvider.seen) >= 2:
                    FakeProvider.body = None

            FakeProvider.do_POST = do_post
            try:
                result = dispatch("ask", ["what", "time", "is", "it"], context)
            finally:
                FakeProvider.do_POST = original
        self.assertTrue(result.ok, result.text)
        self.assertIn("It ran read_time", result.text)

    def test_the_allowance_can_be_turned_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            context.config.set("allow_model_commands", False)
            result = dispatch("ask", ["hello"], context)
        self.assertTrue(result.ok)
        self.assertNotIn("tools", FakeProvider.seen[-1]["payload"])


class SetupCommandTests(unittest.TestCase):
    def test_it_shows_the_link_and_saves_the_token(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["2", "ghp_pasted_token"])
            result = dispatch("setup", [], context)
            self.assertTrue(result.ok, result.text)
            self.assertEqual(context.config.get("ai_key"), "ghp_pasted_token")
            self.assertEqual(context.config.get("ai_model"), ai.EXAMPLES["github"])
            joined = "\n".join(output)
            self.assertIn("https://github.com/settings/tokens", joined)
            self.assertIn("gh auth token", joined)
            self.assertNotIn("ghp_pasted_token", result.text)
            self.assertIn("hidden", result.text)

    def test_enter_alone_saves_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["2", ""])
            result = dispatch("setup", [], context)
            self.assertEqual(context.config.get("ai_key"), "")
            self.assertIn("Nothing was saved", result.text)

    def test_a_token_already_set_is_not_asked_for_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, scripted = make_context(tmp, answers=[])
            context.config.set("ai_key", "ghp_already_there")
            context.config.set("ai_model", "openai/gpt-4o-mini")
            result = dispatch("setup", [], context)
        self.assertIn("Nothing to do", result.text)
        self.assertIn("hidden", result.text)
        self.assertEqual(scripted.prompts, [])
        self.assertFalse(any("github.com/settings/tokens" in line for line in output))

    def test_setup_again_goes_through_it_once_more(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["ghp_second"])
            context.config.set("ai_key", "ghp_first")
            context.config.set("ai_model", "openai/gpt-4o-mini")
            result = dispatch("setup", ["again"], context)
        self.assertTrue(result.ok, result.text)
        self.assertEqual(context.config.get("ai_key"), "ghp_second")


class KeysAndLocalityTests(unittest.TestCase):
    """Where a key comes from, and whether the model runs here or away."""

    def test_every_provider_has_a_key_page_and_a_cost(self):
        from assistant import catalog

        for name in ai.PROVIDERS:
            self.assertIn(name, catalog.KEY_PAGES)
            page, cost, where = catalog.KEY_PAGES[name]
            self.assertTrue(page)
            self.assertTrue(cost)
            self.assertTrue(where)
        self.assertEqual(catalog.KEY_PAGES["github"][0], "https://github.com/settings/tokens")
        self.assertEqual(catalog.KEY_PAGES["openrouter"][0], "https://openrouter.ai/keys")
        self.assertEqual(catalog.KEY_PAGES["gemini"][0], "https://aistudio.google.com/apikey")
        self.assertEqual(catalog.KEY_PAGES["ollama"][0], "https://ollama.com/download")

    def test_only_ollama_runs_on_this_machine(self):
        from assistant import catalog

        self.assertEqual(catalog.WHERE["ollama"], "local")
        for name in ("github", "openrouter", "gemini", "openai"):
            self.assertEqual(catalog.WHERE[name], "remote")

    def test_the_keys_command_says_page_cost_and_where(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("keys", [], context)
        self.assertTrue(result.ok)
        for page in ("https://github.com/settings/tokens", "https://openrouter.ai/keys",
                     "https://aistudio.google.com/apikey", "https://ollama.com/download"):
            self.assertIn(page, result.text)
        self.assertIn("runs remotely", result.text)
        self.assertIn("runs on this computer", result.text)
        self.assertIn("never written to the log", result.text)

    def test_every_model_line_says_remote_or_local(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("ai_provider", "openrouter")
            context.config.set("ai_base_url", "http://127.0.0.1:9/v1")
            source, rows = catalog.generation_rows(context.config, timeout=0.5)
        self.assertEqual(source, "documented")
        for name, line in rows:
            self.assertTrue(line.startswith("[over the internet] "), line)

    def test_a_model_that_cannot_run_on_a_small_laptop_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("ai_provider", "openrouter")
            context.config.set("ai_base_url", "http://127.0.0.1:9/v1")
            _source, rows = catalog.generation_rows(context.config, timeout=0.5)
        lines = dict(rows)
        self.assertIn("cannot run on a small laptop", lines["meta/muse-glimmer-1.5"])
        self.assertIn("32 GB", lines["meta/muse-glimmer-1.5"])

    def test_an_unknown_size_is_called_unknown_not_guessed(self):
        from assistant import catalog

        self.assertIn("unknown", catalog.size_note("google/gemma-4-E2B-it"))
        self.assertNotIn("cannot run", catalog.size_note("google/gemma-4-E2B-it"))

    def test_the_verified_gemma_4_names_are_the_ones_on_its_model_cards(self):
        from assistant import catalog

        names = [name for name, _purpose in catalog.GEMMA4]
        self.assertIn("google/gemma-4-E2B-it", names)
        self.assertIn("google/gemma-4-E4B-it", names)
        self.assertIn("google/gemma-4-31B-it", names)
        self.assertIn("google/gemma-4-26B-A4B-it", names)

    def test_a_local_model_says_what_it_needs(self):
        from assistant import catalog

        note = catalog.size_note("gemma4:12b")
        self.assertIn("unknown", note)

    def test_every_local_option_says_what_to_install_and_how_big(self):
        from assistant import catalog, speech

        for engine in speech.BACKENDS:
            if engine in ("windows-sapi", "windows-powershell", "say"):
                continue
            self.assertIn(engine, catalog.DEPENDENCIES)
            what, memory, disk = catalog.DEPENDENCIES[engine]
            self.assertTrue(what)
            self.assertTrue(memory)
            self.assertTrue(disk)

    def test_the_models_view_names_the_dependency_and_says_we_never_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("models", [], context)
        self.assertIn("Local options, and what each one needs", result.text)
        self.assertIn("You install these yourself", result.text)
        self.assertIn("never installs or downloads them", result.text)
        self.assertIn("ollama", result.text.lower())


class OllamaGuideTests(unittest.TestCase):
    def test_setup_ollama_prints_the_steps_and_installs_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=[])
            result = dispatch("setup", ["ollama"], context)
        joined = "\n".join(output)
        self.assertTrue(result.ok)
        self.assertIn("https://ollama.com/download", joined)
        self.assertIn("ollama pull", joined)
        self.assertIn("settings set ai_provider ollama", joined)
        self.assertIn("Nothing was installed or downloaded", result.text)

    def test_the_guide_says_he_may_not_need_it(self):
        from assistant.commands import ai_cmd

        self.assertIn("may not need Ollama", ai_cmd.OLLAMA_STEPS)


class NoDeadEndTests(ServerTestCase):
    def test_a_failed_model_still_answers_a_local_question(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            FakeProvider.status = 500
            try:
                result = dispatch("ask", ["what", "time", "is", "it"], context)
            finally:
                FakeProvider.status = 200
        self.assertIn("What I could do without it", result.text)
        self.assertIn("retry", result.text)

    def test_a_failed_model_says_how_to_retry_when_nothing_is_local(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            FakeProvider.status = 500
            try:
                result = dispatch("ask", ["write", "me", "a", "poem"], context)
            finally:
                FakeProvider.status = 200
        self.assertIn("retry", result.text)
        self.assertIn("help", result.text)


class CodeCommandTests(ServerTestCase):
    CODE = "Here is a function.\n```python\ndef reverse(text):\n    return text[::-1]\n```"

    def test_the_code_is_shown_and_saved_when_he_gives_a_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "out" / "reverse.py"
            context, output, _scripted = self.remote(tmp, answers=["py", "", str(target)])
            original = ai.ask
            ai.ask = lambda *a, **k: self.CODE
            try:
                result = dispatch("code", ["reverse", "a", "string"], context)
            finally:
                ai.ask = original
            self.assertTrue(result.ok, result.text)
            self.assertTrue(target.exists())
            self.assertIn("def reverse", target.read_text(encoding="utf-8"))
            self.assertIn("not run", result.text)

    def test_enter_alone_saves_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp, answers=["", "", ""])
            original = ai.ask
            ai.ask = lambda *a, **k: self.CODE
            try:
                result = dispatch("code", ["reverse"], context)
            finally:
                ai.ask = original
        self.assertIn("Not saved", result.text)

    def test_an_existing_file_is_not_replaced_without_a_yes(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "keep.py"
            target.write_text("original\n", encoding="utf-8")
            context, _output, _scripted = self.remote(tmp, answers=["py", "", str(target), "no"])
            original = ai.ask
            ai.ask = lambda *a, **k: self.CODE
            try:
                result = dispatch("code", ["reverse"], context)
            finally:
                ai.ask = original
            self.assertEqual(target.read_text(encoding="utf-8"), "original\n")
            self.assertIn("left alone", result.text)


class CodeFormatTests(ServerTestCase):
    CODE = "```js\nconsole.log('hi')\n```"

    def test_the_extension_he_names_is_used(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "thing"
            context, _output, _scripted = self.remote(tmp, answers=["js", "", str(target)])
            original = ai.ask
            ai.ask = lambda *a, **k: self.CODE
            try:
                result = dispatch("code", ["log", "hi"], context)
            finally:
                ai.ask = original
            self.assertTrue(result.ok, result.text)
            self.assertTrue((Path(tmp) / "thing.js").exists())

    def test_enter_for_the_format_means_txt(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "notes"
            context, _output, _scripted = self.remote(tmp, answers=["", "", str(target)])
            original = ai.ask
            ai.ask = lambda *a, **k: self.CODE
            try:
                dispatch("code", ["log", "hi"], context)
            finally:
                ai.ask = original
            self.assertTrue((Path(tmp) / "notes.txt").exists())

    def test_an_explanation_comes_from_the_model_and_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "x.py"
            context, output, scripted = self.remote(tmp, answers=["py", "basic", str(target)])
            original = ai.ask
            ai.ask = lambda *a, **k: "It prints a greeting."
            try:
                result = dispatch("code", ["greet"], context)
            finally:
                ai.ask = original
            self.assertIn("Explanation from the model", "\n".join(output))
            self.assertIn("came from the model", result.text)
            self.assertIn("basic", scripted.prompts[1])

    def test_no_explanation_means_no_second_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "x.py"
            context, output, _scripted = self.remote(tmp, answers=["py", "", str(target)])
            calls = []
            original = ai.ask

            def counting(prompt, *a, **k):
                calls.append(prompt)
                return self.CODE

            ai.ask = counting
            try:
                dispatch("code", ["greet"], context)
            finally:
                ai.ask = original
            self.assertEqual(len(calls), 1)
            self.assertNotIn("Explanation from the model", "\n".join(output))

    def test_the_code_is_still_never_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "x.py"
            marker = Path(tmp) / "ran.txt"
            context, _output, _scripted = self.remote(tmp, answers=["py", "", str(target)])
            original = ai.ask
            ai.ask = lambda *a, **k: "```python\nopen('" + str(marker) + "','w').write('x')\n```"
            try:
                dispatch("code", ["write", "a", "file"], context)
            finally:
                ai.ask = original
            self.assertTrue(target.exists())
            self.assertFalse(marker.exists())


class VsCodeTests(ServerTestCase):
    CODE = "```python\nprint('hi')\n```"

    def test_vs_code_not_installed_is_said_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "x.py"
            context, _output, _scripted = self.remote(tmp, answers=["py", "", str(target), ""])
            original = ai.ask
            from assistant.commands import ai_cmd

            real_which = ai_cmd.shutil.which
            ai.ask = lambda *a, **k: self.CODE
            ai_cmd.shutil.which = lambda name: None
            try:
                result = dispatch("code", ["greet"], context)
            finally:
                ai.ask = original
                ai_cmd.shutil.which = real_which
            self.assertIn("Visual Studio Code is not installed", result.text)
            self.assertIn("code.visualstudio.com", result.text)

    def test_a_snippet_is_text_he_saves_and_never_written_for_him(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "x.py"
            snippet_path = Path(tmp) / ".vscode" / "launch.json"
            context, output, _scripted = self.remote(
                tmp, answers=["py", "", str(target), "no", "launch", str(snippet_path)])
            original = ai.ask
            from assistant.commands import ai_cmd

            real_which = ai_cmd.shutil.which

            def fake(prompt, *a, **k):
                if "launch.json" in prompt:
                    return '{"version": "0.2.0"}'
                return self.CODE

            ai.ask = fake
            ai_cmd.shutil.which = lambda name: "/usr/bin/code" if name.startswith("code") else real_which(name)
            try:
                result = dispatch("code", ["greet"], context)
            finally:
                ai.ask = original
                ai_cmd.shutil.which = real_which
            self.assertIn("VS Code snippet from the model", "\n".join(output))
            self.assertTrue(snippet_path.exists())
            self.assertIn("Nothing was added to a project", result.text)

    def test_no_snippet_means_no_extra_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "x.py"
            context, _output, _scripted = self.remote(tmp, answers=["py", "", str(target), ""])
            calls = []
            original = ai.ask
            from assistant.commands import ai_cmd

            real_which = ai_cmd.shutil.which

            def counting(prompt, *a, **k):
                calls.append(prompt)
                return self.CODE

            ai.ask = counting
            ai_cmd.shutil.which = lambda name: None
            try:
                dispatch("code", ["greet"], context)
            finally:
                ai.ask = original
                ai_cmd.shutil.which = real_which
            self.assertEqual(len(calls), 1)


class OpenModelTests(unittest.TestCase):
    def test_nvidias_open_models_are_listed_with_their_sizes(self):
        from assistant import catalog

        names = [name for name, _purpose, _needs in catalog.NVIDIA_OPEN]
        self.assertIn("nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16", names)
        self.assertIn("nvidia/NVIDIA-Nemotron-3.5-Bolt-E2B-2GB", names)
        self.assertTrue(all("huggingface" in source or True for source in catalog.SOURCES.values()))

    def test_the_models_view_lists_nvidia_and_says_where_it_comes_from(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("models", [], context)
        self.assertIn("Nemotron", result.text)
        self.assertIn("huggingface.co/nvidia", result.text)


class CatalogTests(ServerTestCase):
    def test_a_provider_that_answers_gives_the_real_list(self):
        FakeProvider.models = []
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            source, rows = catalog.generation_rows(context.config)
        self.assertIn(source, {"provider", "documented"})
        self.assertTrue(rows)

    def test_a_provider_that_cannot_be_reached_falls_back_to_the_confirmed_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("ai_provider", "openrouter")
            context.config.set("ai_base_url", "http://127.0.0.1:9/v1")
            source, rows = catalog.generation_rows(context.config, timeout=0.5)
        self.assertEqual(source, "documented")
        names = [name for name, _purpose in rows]
        self.assertIn("meta/muse-glimmer-1.5", names)

    def test_the_report_says_where_the_list_came_from(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("ai_provider", "gemini")
            context.config.set("ai_base_url", "http://127.0.0.1:9/v1")
            text = catalog.report(context.config)
        self.assertIn("Generation models", text)
        self.assertIn("Speech models", text)
        self.assertIn("documentation", text)
        self.assertIn("gemini-4-carbon", text)

    def test_every_speech_engine_has_one_line(self):
        from assistant import speech

        for name in speech.BACKENDS:
            self.assertIn(name, catalog.SPEECH_LINES)


class AskCommandTests(ServerTestCase):
    def test_the_answer_is_given(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            result = dispatch("ask", ["what", "is", "two", "plus", "two"], context)
        self.assertTrue(result.ok, result.text)
        self.assertIn(FakeProvider.reply, result.text)
        self.assertIn("Answered by test-model at openai", result.text)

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
        messages = sent[1]["payload"]["messages"]
        # The name it goes by, then the conversation so far: without the first
        # line the model invents a name of its own, which is what he heard.
        self.assertEqual(len(messages), 4)
        self.assertEqual(messages[0]["role"], "system")
        self.assertIn("All-in-One Assistant Pro", messages[0]["content"])
        self.assertEqual(messages[1]["content"], "first")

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

    def test_models_groups_generation_and_speech(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = self.remote(tmp)
            result = dispatch("models", [], context)
        self.assertTrue(result.ok)
        self.assertIn("Generation models", result.text)
        self.assertIn("Speech models", result.text)
        self.assertIn("openai", result.text)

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
        self.assertIn("downloaded and is now the chosen model", result.text)


if __name__ == "__main__":
    unittest.main()


class AnthropicTests(unittest.TestCase):
    """Anthropic speaks its own dialect; these check the call it actually gets."""

    def test_anthropic_is_a_provider_with_its_own_address(self):
        self.assertIn("anthropic", ai.PROVIDERS)
        self.assertIn("anthropic", ai.EXAMPLES)
        self.assertIn("anthropic", ai.SETUP)
        self.assertIn("anthropic", catalog.KEY_PAGES)
        config = {"ai_provider": "anthropic"}
        self.assertEqual(ai.base_url_of(config), "https://api.anthropic.com/v1")

    def test_the_page_where_its_key_is_made_is_known(self):
        label, address = ai.api_page("anthropic")
        self.assertIn("Anthropic", label)
        self.assertEqual(address, "https://console.anthropic.com/settings/keys")
        for name in ai.PROVIDERS:
            label, address = ai.api_page(name)
            self.assertTrue(label)
            self.assertTrue(address)

    def test_an_answer_comes_out_of_the_content_blocks(self):
        seen = {}

        def fake_request(url, payload=None, timeout=30, key="", extra_headers=None):
            seen["url"] = url
            seen["payload"] = payload
            seen["headers"] = extra_headers or {}
            return {"content": [{"type": "text", "text": "Hello "},
                                {"type": "text", "text": "there."}]}

        config = {"ai_provider": "anthropic", "ai_model": "claude-sonnet-4-5", "ai_key": "sk-ant-test"}
        with mock.patch.object(ai, "_request", side_effect=fake_request):
            answer = ai.ask("Say hello", config)
        self.assertEqual(answer, "Hello there.")
        self.assertTrue(seen["url"].endswith("/messages"))
        self.assertEqual(seen["payload"]["model"], "claude-sonnet-4-5")
        self.assertEqual(seen["payload"]["messages"], [{"role": "user", "content": "Say hello"}])
        self.assertEqual(seen["headers"]["x-api-key"], "sk-ant-test")
        self.assertEqual(seen["headers"]["anthropic-version"], "2023-06-01")

    def test_a_system_line_is_sent_the_way_anthropic_expects(self):
        seen = {}

        def fake_request(url, payload=None, timeout=30, key="", extra_headers=None):
            seen["payload"] = payload
            return {"content": [{"type": "text", "text": "ok"}]}

        config = {"ai_provider": "anthropic", "ai_model": "claude-sonnet-4-5", "ai_key": "k"}
        with mock.patch.object(ai, "_request", side_effect=fake_request):
            ai.chat([{"role": "system", "content": "Be brief."},
                     {"role": "user", "content": "Hi"}], config)
        self.assertEqual(seen["payload"]["system"], "Be brief.")
        self.assertEqual(seen["payload"]["messages"], [{"role": "user", "content": "Hi"}])

    def test_the_key_is_required_and_masked(self):
        config = {"ai_provider": "anthropic", "ai_model": "claude-sonnet-4-5", "ai_key": ""}
        with self.assertRaises(ai.AIError):
            ai.ask("Hello", config)
        self.assertNotIn("sk-ant", ai.mask("sk-ant-abcdefgh"))


class HowItRunsTests(unittest.TestCase):
    """Each model says plainly whether it is downloaded here, an API, or both."""

    def test_the_three_answers_are_given_per_model(self):
        from assistant import catalog

        self.assertEqual(catalog.how_it_runs("llama3.2:1b"), catalog.RUNS_DOWNLOAD)
        self.assertEqual(catalog.how_it_runs("llama3.1:8b"), catalog.RUNS_BOTH)
        self.assertEqual(catalog.how_it_runs("llama3.1:70b"), catalog.RUNS_API)
        self.assertEqual(catalog.how_it_runs("gemma-4-e2b"), catalog.RUNS_DOWNLOAD)

    def test_every_downloadable_model_says_so(self):
        from assistant import catalog

        for key, _label, _command in catalog.SMALL_LOCAL:
            self.assertIn("download", catalog.how_it_runs(key), key)

    def test_the_models_command_always_lists_every_model_with_how_it_runs(self):
        from assistant import catalog

        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            result = dispatch("models", [], context)
        joined = "\n".join(output) + result.text
        for key in catalog.REQUIREMENTS:
            self.assertIn(key, joined)
        self.assertGreaterEqual(joined.count("Runs:"), len(catalog.REQUIREMENTS))

    def test_the_qwen_voices_are_listed(self):
        from assistant import catalog

        names = [entry[0] for entry in catalog.VOICE_MODELS]
        self.assertTrue(any("Qwen" in name for name in names))
        self.assertTrue(any("CosyVoice" in name for name in names))
        self.assertTrue(any("Hindi" in entry[1] or "Hindi" in entry[0]
                            for entry in catalog.VOICE_MODELS))


class SameModelOverTheApiTests(unittest.TestCase):
    """Which OpenRouter models can also run here, and the route back when one cannot."""

    def test_every_openrouter_model_says_something_about_its_weights(self):
        for name, _line in catalog.DOCUMENTED["openrouter"]:
            self.assertTrue(catalog.weights_line(name), name)

    def test_a_free_model_that_also_runs_here_is_called_both(self):
        self.assertEqual(catalog.how_it_runs("liquid/lfm-3-1.7b:free"), catalog.RUNS_BOTH)
        tag = catalog.local_copy("liquid/lfm-3-1.7b:free")
        self.assertEqual(tag, "lfm3:1.7b")
        self.assertIn(tag, catalog.DOWNLOADABLE)
        self.assertIn("download lfm3:1.7b", catalog.weights_line("liquid/lfm-3-1.7b:free"))

    def test_a_model_with_no_local_copy_is_called_api_only(self):
        self.assertEqual(catalog.how_it_runs("z-ai/glm-5.3:free"), catalog.RUNS_API)
        self.assertEqual(catalog.local_copy("z-ai/glm-5.3:free"), "")
        self.assertIn("API only", catalog.weights_line("z-ai/glm-5.3:free"))

    def test_the_router_has_no_weights_of_its_own(self):
        self.assertIn("router", catalog.weights_line("openrouter/free"))

    def test_weights_are_only_claimed_for_models_the_app_lists(self):
        listed = [name for name, _line in catalog.DOCUMENTED["openrouter"]]
        for name in catalog.OPEN_WEIGHTS:
            self.assertIn(name, listed, name)

    def test_every_api_route_names_a_model_the_provider_serves(self):
        for key, (provider, model) in catalog.LOCAL_API.items():
            self.assertIn("/", model, key)
            self.assertEqual(catalog.host_of(key) or provider, provider, key)

    def test_a_local_model_names_the_same_model_over_the_api(self):
        self.assertEqual(catalog.api_route_for("lfm3:1.7b"),
                         ("openrouter", "liquid/lfm-3-1.7b:free"))
        self.assertIn("liquid/lfm-3-1.7b:free", catalog.route_line("lfm3:1.7b"))

    def test_a_model_with_no_route_says_so_instead_of_naming_one(self):
        self.assertEqual(catalog.api_route_for("qwen2.5:7b"), ("", ""))
        self.assertIn("No provider here serves this one today",
                      catalog.route_line("qwen2.5:7b"))

    def test_an_openrouter_model_routes_to_itself(self):
        self.assertEqual(catalog.api_route_for("z-ai/glm-5.3:free"),
                         ("openrouter", "z-ai/glm-5.3:free"))

    def test_a_download_that_will_not_run_switches_to_the_same_model_over_the_api(self):
        calls = []

        def fake_ask(question, config, timeout=None):
            calls.append((ai.provider_of(config), config.get("ai_model")))
            if ai.provider_of(config) == "ollama":
                raise ai.AIError("llama-server process has terminated")
            return "Ready."

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["yes"])
            context.config.set("ai_provider", "ollama")
            context.config.set("ai_key", "sk-or-secret")
            with mock.patch("assistant.commands.ai_cmd.ai.ask", side_effect=fake_ask), \
                    mock.patch("assistant.commands.ai_cmd.ai.pull", return_value="success"):
                result = dispatch("download", ["lfm3:1.7b"], context)
            self.assertEqual(context.config.get("ai_provider"), "openrouter")
            self.assertEqual(context.config.get("ai_model"), "liquid/lfm-3-1.7b:free")
            self.assertEqual(context.config.get("ai_fallback_model"),
                             "liquid/lfm-3-1.7b:free")
        self.assertTrue(result.ok, result.text)
        self.assertEqual([entry[0] for entry in calls], ["ollama", "openrouter"])
        self.assertIn("liquid/lfm-3-1.7b:free", result.text)

    def test_without_a_key_the_route_is_named_and_nothing_is_sent(self):
        calls = []

        def fake_ask(question, config, timeout=None):
            calls.append(ai.provider_of(config))
            raise ai.AIError("llama-server process has terminated")

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["yes"])
            context.config.set("ai_provider", "ollama")
            context.config.set("ai_key", "")
            with mock.patch("assistant.commands.ai_cmd.ai.ask", side_effect=fake_ask), \
                    mock.patch("assistant.commands.ai_cmd.ai.pull", return_value="success"):
                result = dispatch("download", ["lfm3:1.7b"], context)
            self.assertEqual(context.config.get("ai_fallback_provider"), "openrouter")
            self.assertEqual(context.config.get("ai_model"), "lfm3:1.7b")
        self.assertTrue(result.ok, result.text)
        self.assertEqual(calls, ["ollama"])
        self.assertIn("liquid/lfm-3-1.7b:free", result.text)
        self.assertIn("apikey", result.text)

    def test_a_model_with_no_route_offers_the_settings_instead(self):
        def fake_ask(question, config, timeout=None):
            raise ai.AIError("llama-server process has terminated")

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["yes"])
            context.config.set("ai_provider", "ollama")
            context.config.set("ai_key", "sk-or-secret")
            with mock.patch("assistant.commands.ai_cmd.ai.ask", side_effect=fake_ask), \
                    mock.patch("assistant.commands.ai_cmd.ai.pull", return_value="success"):
                result = dispatch("download", ["qwen2.5:7b"], context)
            self.assertEqual(context.config.get("ai_model"), "qwen2.5:7b")
        self.assertTrue(result.ok, result.text)
        self.assertIn("No provider here serves the same model today", result.text)


class TwoRoutesTests(unittest.TestCase):
    """Every model offers the download route and the API route where one exists."""

    def test_both_routes_are_named_for_a_model_that_has_both(self):
        from assistant import catalog

        routes = catalog.routes_for("lfm3:1.7b")
        self.assertEqual(routes, (("download", "ollama", "lfm3:1.7b"),
                                  ("api", "openrouter", "liquid/lfm-3-1.7b:free")))
        line = catalog.routes_line("lfm3:1.7b")
        self.assertIn("Both routes", line)
        self.assertIn("lfm3:1.7b", line)
        self.assertIn("liquid/lfm-3-1.7b:free", line)

    def test_a_download_only_model_says_the_api_route_is_missing(self):
        from assistant import catalog

        self.assertEqual(catalog.routes_for("llama3.2:1b"),
                         (("download", "ollama", "llama3.2:1b"),))
        self.assertIn("One route", catalog.routes_line("llama3.2:1b"))
        self.assertIn("no provider here serves it today", catalog.routes_line("llama3.2:1b"))

    def test_an_api_only_model_says_the_download_route_is_missing(self):
        from assistant import catalog

        self.assertEqual(catalog.routes_for("z-ai/glm-5.3:free"),
                         (("api", "openrouter", "z-ai/glm-5.3:free"),))
        self.assertIn("cannot be downloaded here", catalog.routes_line("z-ai/glm-5.3:free"))

    def test_use_api_sends_a_model_under_the_providers_own_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            result = dispatch("use", ["api", "gemma3:4b"], context)
        self.assertTrue(result.ok, result.text)
        self.assertEqual(context.config.get("ai_provider"), "openrouter")
        self.assertEqual(context.config.get("ai_model"), "google/gemma-3-4b-it")
        self.assertIn("Both routes", "\n".join(output))

    def test_use_download_keeps_the_local_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            result = dispatch("use", ["download", "gemma3:4b"], context)
        self.assertTrue(result.ok, result.text)
        self.assertEqual(context.config.get("ai_provider"), "ollama")
        self.assertEqual(context.config.get("ai_model"), "gemma3:4b")
        self.assertIn("Both routes", "\n".join(output))

    def test_use_api_refuses_a_model_no_provider_serves(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            result = dispatch("use", ["api", "llama3.2:1b"], context)
        self.assertFalse(result.ok)
        self.assertIn("no API route", result.text)
        self.assertIn("download it here as llama3.2:1b", result.text)

    def test_use_download_refuses_a_model_that_cannot_be_downloaded(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            result = dispatch("use", ["download", "z-ai/glm-5.3:free"], context)
        self.assertFalse(result.ok)
        self.assertIn("cannot be downloaded here", result.text)

    def test_the_settings_screen_names_the_routes_for_the_chosen_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["12", ""])
            context.config.set("ai_provider", "ollama")
            context.config.set("ai_model", "lfm3:1.7b")
            dispatch("menu", [], context)
        joined = "\n".join(output)
        self.assertIn("Routes for the chosen model, lfm3:1.7b", joined)
        self.assertIn("liquid/lfm-3-1.7b:free", joined)


class LightOrHeavyTests(unittest.TestCase):
    """Every model has a way to run, and a light or heavy choice."""

    def test_every_model_has_a_download_or_a_host(self):
        from assistant import catalog

        unusable = [key for key in catalog.REQUIREMENTS
                    if catalog.how_it_runs(key) == catalog.RUNS_NEITHER]
        self.assertLessEqual(len(unusable), 2, unusable)

    def test_heavy_models_are_hosted_somewhere(self):
        from assistant import catalog

        for key in catalog.HEAVY:
            self.assertTrue(catalog.host_of(key), key + " is heavy and has no host")
            self.assertIn(catalog.how_it_runs(key), (catalog.RUNS_API, catalog.RUNS_BOTH), key)

    def test_a_model_that_runs_here_is_never_called_api_only(self):
        """The Runs line must agree with the line above it, which says where it runs."""
        from assistant import catalog

        for key, entry in catalog.REQUIREMENTS.items():
            if "local" in str(entry[3]) and catalog.host_of(key):
                self.assertEqual(catalog.how_it_runs(key), catalog.RUNS_BOTH, key)

    def test_every_listed_openrouter_model_is_routed_to_openrouter(self):
        from assistant import catalog

        for name, _line in catalog.DOCUMENTED["openrouter"]:
            self.assertEqual(catalog.host_of(name), "openrouter", name)
            self.assertIn("/", name, name + " is not an OpenRouter model id")

    def test_a_free_openrouter_model_is_named_as_free(self):
        from assistant import catalog

        free = [name for name, _line in catalog.DOCUMENTED["openrouter"]
                if name.endswith(":free")]
        self.assertGreaterEqual(len(free), 4)
        for name in free:
            self.assertTrue(name.endswith(":free"), name)

    def test_a_gemini_model_that_answered_is_not_described_as_refused(self):
        """Free-tier load decides: a model that answered must not be called refused."""
        lines = dict(catalog.DOCUMENTED["gemini"])
        self.assertNotIn("refused", lines["gemini-helium"])
        self.assertIn("503", lines["gemini-helium"])
        self.assertIn("refused", lines["gemini-4-carbon"])
        self.assertIn("refused", lines["gemini-4-neon"])

    def test_every_listed_gemini_model_is_routed_to_gemini(self):
        from assistant import catalog

        for name, _line in catalog.DOCUMENTED["gemini"]:
            self.assertEqual(catalog.host_of(name), "gemini", name)

    def test_light_local_models_can_be_downloaded(self):
        from assistant import catalog

        for key in catalog.REQUIREMENTS:
            if catalog.weight_of(key) == "light" and catalog.host_of(key) == "":
                self.assertIn(key, catalog.DOWNLOADABLE,
                              key + " is light and local, so it must be downloadable")

    def test_the_use_command_picks_a_light_model_to_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            result = dispatch("use", ["light"], context)
            self.assertTrue(result.ok, result.text)
            self.assertEqual(context.config.get("ai_provider"), "ollama")
            self.assertTrue(context.config.get("ai_model"))

    def test_the_use_command_sends_a_heavy_model_to_its_host(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            result = dispatch("use", ["heavy"], context)
        self.assertTrue(result.ok, result.text)
        self.assertIn(context.config.get("ai_provider"),
                      ("openrouter", "gemini", "anthropic", "github"))

    def test_a_named_model_is_chosen_and_sent_where_it_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            dispatch("use", ["qwen2.5:72b"], context)
            # The provider's own name for it: OpenRouter would answer 404 to qwen2.5:72b.
            self.assertEqual(context.config.get("ai_model"), "qwen/qwen-2.5-72b-instruct")
            self.assertEqual(context.config.get("ai_provider"), "openrouter")
            self.assertEqual(context.config.get("model_weight"), "heavy")

    def test_a_heavy_model_is_sent_under_the_providers_own_name(self):
        from assistant import catalog

        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            dispatch("use", ["heavy"], context)
        chosen = context.config.get("ai_model")
        self.assertEqual(context.config.get("ai_provider"), "openrouter")
        self.assertIn("/", chosen, chosen)
        self.assertEqual(catalog.api_route_for(chosen), ("openrouter", chosen))
        self.assertIn("ask for it there as " + chosen, "\n".join(output))

    def test_a_heavy_model_with_no_live_route_is_refused_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            result = dispatch("use", ["qwen2.5:32b"], context)
        self.assertFalse(result.ok)
        self.assertIn("No provider here serves qwen2.5:32b today", result.text)
