"""Tests for the setup question about where the model runs, and the requirements."""
import tempfile
import unittest
from unittest import mock

from assistant import catalog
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
            context, _output, _scripted = make_context(tmp, answers=["1", "9"])
            result = dispatch("setup", [], context)
            self.assertEqual(str(context.config.get("ai_model") or ""), "")
        self.assertIn("not one of the numbers", result.text)


if __name__ == "__main__":
    unittest.main()
