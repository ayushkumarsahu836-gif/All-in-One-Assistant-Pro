"""Every model on the phone has a way to be used, and the row says which model it is.

His requirement, in his words: if a downloaded model does not work on a phone,
give the API option for every model. What that can honestly mean is checked here,
by running the phone's own catalogue rather than reading the desktop's:

* a model a provider serves keeps its own API route;
* a model nobody serves by name gets the nearest model of the same family, named
  exactly as the provider names it, with a sentence saying it is not the same size;
* a model with no hosted equivalent at all says so in its row instead of offering
  a button that would fail.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

BRIDGE_DIR = Path(__file__).resolve().parent.parent / "android" / "app" / "src" / "main" / "python"
if str(BRIDGE_DIR) not in sys.path:
    sys.path.insert(0, str(BRIDGE_DIR))

import androidbridge  # noqa: E402  (after the path is set)

#: The rows that can only ever say why there is no API route.
NO_ROUTE = {"openclaw", "openclaw-hosted", "mixtral:8x7b"}


class PhoneModelRouteTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="phone-routes-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.before = dict(os.environ)
        self.addCleanup(self.restore)
        androidbridge.start(self.tmp)

    def restore(self):
        for key in ("HOME", "XDG_CONFIG_HOME", "APPDATA", "ALLINONE_PLATFORM"):
            if key in self.before:
                os.environ[key] = self.before[key]
            else:
                os.environ.pop(key, None)

    def models(self):
        return json.loads(androidbridge.catalog())["models"]

    def test_every_model_offers_an_api_route_or_says_why_not(self):
        for model in self.models():
            routes = model["routes"]
            has_api = any(route["route"] == "api" for route in routes)
            if has_api:
                continue
            self.assertIn(model["key"], NO_ROUTE, model["key"] + " has no API route and no reason")
            self.assertTrue(model.get("api_note"), model["key"] + " does not say why")

    def test_a_stand_in_route_names_the_model_it_really_reaches(self):
        for model in self.models():
            if model["key"] not in androidbridge.PHONE_API_SUBSTITUTES:
                continue
            stand_in, spoken = androidbridge.PHONE_API_SUBSTITUTES[model["key"]]
            names = [route["name"] for route in model["routes"] if route["route"] == "api"]
            self.assertIn(stand_in, names, model["key"])
            note = model.get("api_note", "")
            self.assertIn(stand_in, note, model["key"] + " does not name the model")
            self.assertIn(spoken, note, model["key"] + " does not say it in words")
            self.assertIn("not the same size", note, model["key"])

    def test_choosing_a_stand_in_switches_to_that_model_and_says_so(self):
        answer = json.loads(androidbridge.run("use api llama3.2"))
        self.assertTrue(answer["ok"], answer["text"])
        config = androidbridge._state["context"].config
        self.assertEqual(config.get("ai_provider"), "openrouter")
        self.assertEqual(config.get("ai_model"), "meta-llama/llama-3.2-3b-instruct")
        self.assertIn("meta-llama/llama-3.2-3b-instruct", answer["text"])
        self.assertIn("not the same size", answer["text"])

    def test_a_model_no_provider_serves_is_refused_with_the_reason(self):
        answer = json.loads(androidbridge.run("use api mixtral:8x7b"))
        self.assertFalse(answer["ok"])
        self.assertIn("No provider", answer["text"])

    def test_a_model_with_its_own_route_is_left_to_the_desktop_path(self):
        answer = json.loads(androidbridge.run("use api gemma3:12b"))
        self.assertTrue(answer["ok"], answer["text"])
        config = androidbridge._state["context"].config
        self.assertEqual(config.get("ai_provider"), "openrouter")
        self.assertEqual(config.get("ai_model"), "google/gemma-3-12b-it")


if __name__ == "__main__":
    unittest.main()
