"""Tests for the setup question about where the model runs, and the requirements."""
import tempfile
import unittest
from unittest import mock

from assistant import ai, catalog
from assistant.cli import dispatch
from tests.helpers import make_context


class RequirementTests(unittest.TestCase):
    def test_a_small_model_says_what_it_needs(self):
        line = catalog.requirement_line("nvidia/NVIDIA-Nemotron-3.5-Bolt-E2B-2GB")
        self.assertIn("Memory", line)
        self.assertIn("Disk", line)
        self.assertIn("Local", line)
        self.assertIn("no gpu or npu needed", line.lower())

    def test_a_large_model_says_where_it_runs_and_which_provider(self):
        line = catalog.requirement_line("nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16")
        self.assertIn("Remote", line)
        self.assertIn("Provider", line)

    def test_an_unknown_model_is_called_unknown(self):
        line = catalog.requirement_line("something/nobody-has-heard-of")
        self.assertIn("unknown", line)

    def test_every_small_model_has_a_fetch_command(self):
        self.assertTrue(catalog.SMALL_LOCAL)
        for key, label, command in catalog.SMALL_LOCAL:
            self.assertIn("ollama pull", command)
            self.assertIn(key, command)
            self.assertIn("about", label)

    def test_the_remote_sentence_says_nothing_is_hosted_here(self):
        self.assertIn("Nothing is hosted by this assistant", catalog.remote_route())
        self.assertIn("provider you have a key for", catalog.remote_route())

    def test_the_machine_memory_is_a_number(self):
        self.assertGreaterEqual(catalog.machine_memory_gb(), 0.0)


class EveryCommandOffersBothRoutesTests(unittest.TestCase):
    def test_the_choices_name_both_routes_and_the_key_pages(self):
        text = catalog.model_choices()
        self.assertIn("A small model on this computer", text)
        self.assertIn("A provider over the internet", text)
        self.assertIn("https://github.com/settings/tokens", text)
        self.assertIn("Nothing is hosted here", text)

    def test_asking_without_a_model_offers_the_remote_route_right_there(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("ask", ["what", "is", "the", "time"], context)
        self.assertFalse(result.ok)
        self.assertIn("A provider over the internet", result.text)
        self.assertIn("https://github.com/settings/tokens", result.text)

    def test_code_without_a_model_offers_it_too(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("code", ["a", "loop"], context)
        self.assertIn("A provider over the internet", result.text)


class SetupTests(unittest.TestCase):
    def test_a_small_local_model_can_be_chosen(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["1", "1"])
            result = dispatch("setup", [], context)
            self.assertEqual(context.config.get("ai_provider"), "ollama")
            self.assertEqual(context.config.get("ai_model"), catalog.SMALL_LOCAL[0][0])
        self.assertIn("Nothing has been downloaded", result.text)
        self.assertIn("pull", result.text)

    def test_the_remote_route_asks_for_a_key_and_says_where_it_goes(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["2", ""])
            dispatch("setup", [], context)
        joined = "\n".join(output)
        self.assertIn("github.com/settings/tokens", joined)
        self.assertIn("provider you have a key for", joined)

    def test_an_empty_answer_skips_without_changing_anything(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=[""])
            dispatch("setup", [], context)
            self.assertEqual(str(context.config.get("ai_model") or ""), "")

    def test_a_small_computer_is_never_a_dead_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["2", ""])
            with mock.patch.object(catalog, "machine_memory_gb", return_value=2.0):
                dispatch("setup", [], context)
        joined = "\n".join(output)
        self.assertIn("never a dead end", joined)
        self.assertIn("github.com/settings/tokens", joined)

    def test_a_bad_number_changes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["1", "99"])
            result = dispatch("setup", [], context)
            self.assertEqual(str(context.config.get("ai_model") or ""), "")
        self.assertIn("not one of the numbers", result.text)


if __name__ == "__main__":
    unittest.main()


class LocalThenRemoteTests(unittest.TestCase):
    """A local model that will not run falls back to a provider, and says so."""

    def test_a_failed_local_model_is_answered_through_the_provider(self):
        calls = []

        def fake_ask(question, config, timeout=None):
            calls.append(ai.provider_of(config))
            if ai.provider_of(config) == "ollama":
                raise ai.AIError("nothing answered at http://localhost:11434")
            return "The answer from the provider."

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("ai_provider", "ollama")
            context.config.set("ai_model", "llama3.2:1b")
            context.config.set("ai_key", "ghp_secret")
            context.config.set("ai_fallback_provider", "github")
            with mock.patch("assistant.commands.ai_cmd.ai.ask", side_effect=fake_ask):
                result = dispatch("ask", ["what", "is", "a", "loop"], context)
            self.assertEqual(calls, ["ollama", "github"])
            self.assertEqual(ai.provider_of(context.config), "ollama")
            self.assertEqual(context.config.get("ai_model"), "llama3.2:1b")
        self.assertTrue(result.ok)
        self.assertIn("Answered through github", result.text)
        self.assertIn("The answer from the provider.", result.text)

    def test_a_local_model_that_will_not_run_goes_to_the_same_model_over_the_api(self):
        calls = []

        def fake_ask(question, config, timeout=None):
            calls.append((ai.provider_of(config), config.get("ai_model")))
            if ai.provider_of(config) == "ollama":
                raise ai.AIError("nothing answered at http://localhost:11434")
            return "The answer from the provider."

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("ai_provider", "ollama")
            context.config.set("ai_model", "llama3.1:8b")
            context.config.set("ai_key", "sk-or-secret")
            context.config.set("ai_fallback_provider", "github")
            with mock.patch("assistant.commands.ai_cmd.ai.ask", side_effect=fake_ask):
                result = dispatch("ask", ["what", "is", "a", "loop"], context)
            self.assertEqual(ai.provider_of(context.config), "ollama")
            self.assertEqual(context.config.get("ai_model"), "llama3.1:8b")
        self.assertEqual(calls, [("ollama", "llama3.1:8b"),
                                 ("openrouter", "meta-llama/llama-3.1-8b-instruct")])
        self.assertTrue(result.ok)
        self.assertIn("the same model", result.text)
        self.assertIn("The answer from the provider.", result.text)

    def test_the_same_model_over_the_api_needs_no_fallback_setting(self):
        """The route to the same model must work with no provider chosen at all."""
        calls = []

        def fake_ask(question, config, timeout=None):
            calls.append((ai.provider_of(config), config.get("ai_model")))
            if ai.provider_of(config) == "ollama":
                raise ai.AIError("nothing answered at http://localhost:11434")
            return "The answer from the same model over the API."

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("ai_provider", "ollama")
            context.config.set("ai_model", "lfm3:1.7b")
            context.config.set("ai_key", "sk-or-secret")
            context.config.set("ai_fallback_provider", "")
            with mock.patch("assistant.commands.ai_cmd.ai.ask", side_effect=fake_ask):
                result = dispatch("ask", ["what", "is", "a", "loop"], context)
        self.assertEqual(calls, [("ollama", "lfm3:1.7b"),
                                 ("openrouter", "liquid/lfm-3-1.7b:free")])
        self.assertTrue(result.ok)
        self.assertIn("the same model", result.text)
        self.assertIn("The answer from the same model over the API.", result.text)

    def test_with_no_key_the_same_model_route_is_named_and_nothing_is_sent(self):
        calls = []

        def fake_ask(question, config, timeout=None):
            calls.append(ai.provider_of(config))
            raise ai.AIError("nothing answered at http://localhost:11434")

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("ai_provider", "ollama")
            context.config.set("ai_model", "lfm3:1.7b")
            context.config.set("ai_key", "")
            context.config.set("ai_fallback_provider", "")
            with mock.patch("assistant.commands.ai_cmd.ai.ask", side_effect=fake_ask):
                result = dispatch("ask", ["hello"], context)
        self.assertEqual(calls, ["ollama"])
        self.assertIn("liquid/lfm-3-1.7b:free", result.text)
        self.assertIn("apikey", result.text)

    def test_with_no_fallback_the_local_failure_is_still_reported(self):
        def fake_ask(question, config, timeout=None):
            raise ai.AIError("nothing answered at http://localhost:11434")

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("ai_provider", "ollama")
            context.config.set("ai_model", "llama3.2:1b")
            with mock.patch("assistant.commands.ai_cmd.ai.ask", side_effect=fake_ask):
                result = dispatch("ask", ["what", "is", "a", "loop"], context)
        self.assertIn("could not answer", result.text)
