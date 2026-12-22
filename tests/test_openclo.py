"""The OpenClaw bridge: what it reports, what it refuses, and what it sends.

OpenClaw is not installed on the machine these tests run on. A small fake
program on the path stands in for `openclaw`, and a fake gateway on a loopback
port stands in for its server, so the real code path is exercised without
anything being installed or contacted.
"""
from __future__ import annotations

import json
import pathlib
import tempfile
import threading
import unittest
from unittest import mock
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from assistant import openclo
from assistant.cli import dispatch
from tests.helpers import make_context, needs_posix
from tests.test_voice_engines import fake_programs


class FakeGateway(BaseHTTPRequestHandler):
    answer = "The calendar is clear tomorrow."
    seen = []
    status = 200

    def log_message(self, *args):
        return

    def _send(self, payload, status=200):
        raw = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        try:
            self.wfile.write(raw)
        except BrokenPipeError:
            pass

    def do_GET(self):
        FakeGateway.seen.append({"method": "GET", "path": self.path,
                                 "auth": self.headers.get("Authorization", "")})
        if FakeGateway.status != 200:
            self._send({"error": "no"}, FakeGateway.status)
            return
        if self.path == "/v1/models":
            self._send({"data": [{"id": "anthropic/claude-3.5-sonnet"}]})
            return
        self._send({"error": "not found"}, 404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        payload = json.loads(self.rfile.read(length) or b"{}")
        FakeGateway.seen.append({"method": "POST", "path": self.path,
                                 "auth": self.headers.get("Authorization", ""),
                                 "payload": payload})
        if FakeGateway.status != 200:
            self._send({"error": "no"}, FakeGateway.status)
            return
        self._send({"choices": [{"message": {"role": "assistant", "content": FakeGateway.answer}}]})


class GatewayTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeGateway)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        FakeGateway.seen = []
        FakeGateway.status = 200
        FakeGateway.answer = "The calendar is clear tomorrow."


class OpenClawIsItsOwnAddressTests(unittest.TestCase):
    """OpenClaw has its own address and token, so it must never go to the
    plain OpenAI-compatible address, which is empty for that provider."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.context, self.output, _scripted = make_context(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_ask_goes_through_the_gateway_and_not_a_plain_address(self):
        from assistant import ai

        self.context.config.set("ai_provider", "openclaw")
        self.context.config.set("ai_base_url", "")
        self.context.config.set("openclo_port", 18765)
        with mock.patch.object(openclo, "ask", return_value="from the gateway") as gateway:
            answer, actions = ai.ask_with_tools("what is the time", self.context.config,
                                                lambda name, args: (True, ""))
        self.assertEqual(answer, "from the gateway")
        self.assertEqual(actions, [])
        self.assertEqual(gateway.call_count, 1)

    def test_chat_goes_through_the_gateway_and_keeps_the_conversation(self):
        from assistant import ai

        self.context.config.set("ai_provider", "openclaw")
        self.context.config.set("ai_base_url", "")
        self.context.config.set("openclo_port", 18765)
        with mock.patch.object(openclo, "ask", return_value="from the gateway") as gateway:
            answer = ai.chat([{"role": "user", "content": "first question"},
                              {"role": "assistant", "content": "first answer"},
                              {"role": "user", "content": "second question"}],
                             self.context.config)
        self.assertEqual(answer, "from the gateway")
        sent = gateway.call_args[0][0]
        self.assertIn("first question", sent)
        self.assertIn("first answer", sent)
        self.assertIn("second question", sent)

    def test_a_hosted_gateway_goes_through_its_own_route(self):
        from assistant import ai

        self.context.config.set("ai_provider", "openclaw-hosted")
        with mock.patch.object(openclo, "hosted_ask", return_value="hosted answer") as hosted:
            answer = ai.chat([{"role": "user", "content": "hello"}], self.context.config)
        self.assertEqual(answer, "hosted answer")
        self.assertEqual(hosted.call_count, 1)


class StatusTests(GatewayTestCase):
    def test_with_nothing_installed_it_says_so_and_points_at_the_docs(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("openclo_port", 1)
            result = dispatch("openclo", [], context)
        self.assertTrue(result.ok)
        self.assertIn("not found", result.text)
        self.assertIn("docs.openclaw.ai", result.text)
        self.assertIn("will not install it for you", result.text)

    def test_a_reachable_gateway_is_reported_with_its_models(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("openclo_port", self.port)
            context.config.set("openclo_token", "gateway-token")
            result = dispatch("openclo", [], context)
        self.assertIn("answering", result.text)
        self.assertIn("anthropic/claude-3.5-sonnet", result.text)
        self.assertIn("set, hidden", result.text)
        self.assertNotIn("gateway-token", result.text)

    def test_a_closed_port_is_not_answering(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("openclo_port", 1)
            state = openclo.status(context.config)
        self.assertFalse(state["reachable"])
        self.assertEqual(state["port"], 1)

    def test_the_default_port_is_its_documented_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            self.assertEqual(openclo.port_of(context.config), 18789)

    @needs_posix
    def test_an_installed_program_is_found_and_its_version_read(self):
        with fake_programs({"openclaw": '#!/bin/sh\necho "openclaw 1.2.3"\n'}) as root:
            with tempfile.TemporaryDirectory() as tmp:
                context, _output, _scripted = make_context(tmp)
                context.config.set("openclo_port", 1)
                state = openclo.status(context.config)
        self.assertTrue(state["installed"])
        self.assertIn("1.2.3", state["version"])


class AskTests(GatewayTestCase):
    def test_without_a_token_nothing_is_sent(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("openclo_port", self.port)
            result = dispatch("openclo", ["ask", "what is on my calendar"], context)
        self.assertFalse(result.ok)
        self.assertIn("openclo_token", result.text)
        self.assertIn("Nothing was sent", result.text)
        self.assertEqual(FakeGateway.seen, [])

    def test_a_task_goes_to_the_gateway_and_its_answer_comes_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("openclo_port", self.port)
            context.config.set("openclo_token", "gateway-token")
            result = dispatch("openclo", ["ask", "what", "is", "on", "my", "calendar"], context)
        self.assertTrue(result.ok, result.text)
        self.assertIn("OpenClaw answered", result.text)
        self.assertIn(FakeGateway.answer, result.text)
        posts = [item for item in FakeGateway.seen if item["method"] == "POST"]
        self.assertEqual(posts[-1]["path"], "/v1/chat/completions")
        self.assertEqual(posts[-1]["auth"], "Bearer gateway-token")
        self.assertEqual(posts[-1]["payload"]["messages"][0]["content"],
                         "what is on my calendar")

    def test_a_refused_token_is_a_plain_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("openclo_port", self.port)
            context.config.set("openclo_token", "wrong")
            FakeGateway.status = 401
            try:
                result = dispatch("openclo", ["ask", "hello"], context)
            finally:
                FakeGateway.status = 200
        self.assertFalse(result.ok)
        self.assertIn("refused the token", result.text)

    def test_a_gateway_that_is_not_running_says_how_to_start_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("openclo_port", 1)
            context.config.set("openclo_token", "gateway-token")
            result = dispatch("openclo", ["ask", "hello"], context)
        self.assertFalse(result.ok)
        self.assertIn("openclaw gateway", result.text)
        self.assertIn("Nothing was sent", result.text)

    def test_words_without_ask_are_taken_as_the_task(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("openclo_port", self.port)
            context.config.set("openclo_token", "gateway-token")
            result = dispatch("openclo", ["tidy", "my", "notes"], context)
        self.assertTrue(result.ok, result.text)
        posts = [item for item in FakeGateway.seen if item["method"] == "POST"]
        self.assertEqual(posts[-1]["payload"]["messages"][0]["content"], "tidy my notes")

    def test_no_task_is_a_question_not_a_guess(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("openclo", ["ask"], context)
        self.assertFalse(result.ok)
        self.assertIn("What should OpenClaw do", result.text)


class NothingIsInstalledTests(unittest.TestCase):
    def test_the_only_installer_it_knows_is_openclaws_own_documented_one(self):
        source = pathlib.Path(openclo.__file__).read_text(encoding="utf-8")
        self.assertIn("https://openclaw.ai/install.sh", source)
        self.assertIn("https://openclaw.ai/install.ps1", source)
        for forbidden in ("pip install", "npm install", "openclaw onboard"):
            self.assertNotIn(forbidden, source)

    def test_it_only_ever_talks_to_the_loopback_address_or_openclaws_own_site(self):
        source = pathlib.Path(openclo.__file__).read_text(encoding="utf-8")
        self.assertNotIn("http://", source.replace("http://127.0.0.1", ""))
        for url in ("https://docs.openclaw.ai", "https://openclaw.ai"):
            source = source.replace(url, "")
        self.assertNotIn("https://", source)

    def test_the_token_is_only_read_from_the_settings_or_the_environment(self):
        source = pathlib.Path(openclo.__file__).read_text(encoding="utf-8")
        self.assertIn("openclo_token", source)
        self.assertIn("OPENCLAW_GATEWAY_TOKEN", source)
        self.assertNotIn("openclaw.json\"", source.replace("~/.openclaw/openclaw.json", ""))



class ChannelTests(unittest.TestCase):
    def test_the_channels_it_knows_are_the_documented_ones(self):
        for name in ("telegram", "whatsapp", "discord", "slack", "signal", "imessage"):
            self.assertIn(name, openclo.CHANNELS)

    def test_the_channel_list_is_read_from_openclaws_own_answer(self):
        said = "telegram  ready\nwhatsapp  not configured\ndiscord  ready\n"
        with mock.patch.object(openclo, "program", return_value="/usr/bin/openclaw"):
            with mock.patch.object(openclo, "_run", return_value=(0, said, "")):
                ready, text = openclo.channel_status()
        self.assertEqual(ready, ["telegram", "discord"])
        self.assertIn("whatsapp", text)

    def test_a_send_is_refused_for_a_channel_openclaw_does_not_list(self):
        with self.assertRaises(openclo.OpenClawError):
            openclo.send("carrierpigeon", "@someone", "hello")

    def test_a_send_with_no_text_is_refused(self):
        with self.assertRaises(openclo.OpenClawError):
            openclo.send("telegram", "@someone", "   ")

    def test_the_send_uses_the_documented_command_and_no_shell(self):
        calls = []

        def fake_run(arguments, timeout=60.0):
            calls.append(arguments)
            return 0, "sent", ""

        with mock.patch.object(openclo, "program", return_value="/usr/bin/openclaw"):
            with mock.patch.object(openclo, "_run", side_effect=fake_run):
                worked, said = openclo.send("telegram", "@mychat", "the exam is on Monday")
        self.assertTrue(worked)
        self.assertEqual(calls[0][:4], ["message", "send", "--channel", "telegram"])
        self.assertIn("@mychat", calls[0])
        self.assertIn("the exam is on Monday", calls[0])

    def test_a_queued_delivery_is_not_called_a_failure(self):
        with mock.patch.object(openclo, "program", return_value="/usr/bin/openclaw"):
            with mock.patch.object(openclo, "_run", return_value=(0, '{"status": "delivery_queued"}', "")):
                worked, said = openclo.send("telegram", "@mychat", "hello")
        self.assertTrue(worked)
        self.assertIn("Do not send it again", said)


class SendCommandTests(unittest.TestCase):
    def test_nothing_is_sent_without_a_yes(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["no"])
            with mock.patch.object(openclo, "send") as sender:
                result = dispatch("openclo", ["send", "telegram", "@mychat", "hello there"], context)
        self.assertFalse(result.ok)
        self.assertIn("Nothing was sent", result.text)
        sender.assert_not_called()

    def test_the_exact_text_and_recipient_are_shown_before_sending(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["yes"])
            with mock.patch.object(openclo, "send", return_value=(True, "sent")) as sender:
                result = dispatch("openclo", ["send", "telegram", "@mychat", "the exam is on Monday"], context)
        joined = "\n".join(output)
        self.assertIn("@mychat", joined)
        self.assertIn("the exam is on Monday", joined)
        self.assertIn("cannot be unsent", joined)
        sender.assert_called_once_with("telegram", "@mychat", "the exam is on Monday")
        self.assertIn("Sent through telegram", result.text)

    def test_a_channel_that_does_not_exist_is_refused_before_asking(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, scripted = make_context(tmp, answers=["yes"])
            result = dispatch("openclo", ["send", "pigeon", "@mychat", "hello"], context)
        self.assertFalse(result.ok)
        self.assertIn("does not list a channel", result.text)
        self.assertEqual(scripted.prompts, [])

    def test_too_few_words_says_how_to_type_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("openclo", ["send", "telegram"], context)
        self.assertFalse(result.ok)
        self.assertIn("openclo send telegram", result.text)



class ConnectTests(unittest.TestCase):
    def test_the_documented_install_command_is_shown_and_nothing_runs_without_yes(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["no"])
            with mock.patch.object(openclo, "program", return_value=""):
                with mock.patch.object(openclo, "install") as installer:
                    result = dispatch("openclo", ["connect"], context)
        joined = "\n".join(output)
        self.assertIn("https://openclaw.ai/install", joined)
        self.assertIn(openclo.install_command(), joined)
        self.assertFalse(result.ok)
        self.assertIn("Nothing was installed", result.text)
        installer.assert_not_called()

    def test_a_yes_runs_the_installer_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["yes"])
            with mock.patch.object(openclo, "program", side_effect=["", ""]):
                with mock.patch.object(openclo, "install", return_value=(True, "done")) as installer:
                    result = dispatch("openclo", ["connect"], context)
        installer.assert_called_once()
        self.assertFalse(result.ok)
        self.assertIn("still not found", result.text)

    def test_a_running_gateway_is_reported_with_its_channels(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch.object(openclo, "program", return_value="/usr/bin/openclaw"):
                with mock.patch.object(openclo, "gateway_status", return_value=(True, "Runtime: running")):
                    with mock.patch.object(openclo, "channel_status", return_value=(["telegram"], "ok")):
                        result = dispatch("openclo", ["connect"], context)
        self.assertTrue(result.ok)
        self.assertIn("gateway is running", result.text)
        self.assertIn("telegram", result.text)
        self.assertIn("QR code", result.text)

    def test_starting_the_gateway_needs_its_own_yes(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["no"])
            with mock.patch.object(openclo, "program", return_value="/usr/bin/openclaw"):
                with mock.patch.object(openclo, "gateway_status", return_value=(False, "Runtime: stopped")):
                    with mock.patch.object(openclo, "gateway_start") as starter:
                        result = dispatch("openclo", ["connect"], context)
        starter.assert_not_called()
        self.assertIn("was not started", result.text)

    def test_a_yes_starts_the_gateway_and_checks_it_again(self):
        statuses = [(False, "Runtime: stopped"), (True, "Runtime: running")]
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["yes"])
            with mock.patch.object(openclo, "program", return_value="/usr/bin/openclaw"):
                with mock.patch.object(openclo, "gateway_status", side_effect=statuses):
                    with mock.patch.object(openclo, "gateway_start", return_value=(True, "started")) as starter:
                        with mock.patch.object(openclo, "channel_status", return_value=([], "none")):
                            result = dispatch("openclo", ["connect"], context)
        starter.assert_called_once()
        self.assertIn("gateway was started", result.text)

    def test_it_never_promises_to_touch_openclaws_configuration(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch.object(openclo, "program", return_value="/usr/bin/openclaw"):
                with mock.patch.object(openclo, "gateway_status", return_value=(True, "running")):
                    with mock.patch.object(openclo, "channel_status", return_value=([], "")):
                        result = dispatch("openclo", ["connect"], context)
        self.assertIn("does not read or write OpenClaw's configuration", result.text)


if __name__ == "__main__":
    unittest.main()
