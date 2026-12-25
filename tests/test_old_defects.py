"""The three defects he hit on 6.6.7, checked against this tree.

He said "File Explorer does not open" and "weather does not work". These tests
hold the fixed behaviour, and the weather one is about the words as much as the
answer: when it cannot read the weather it has to say what to do next.
"""
import os
import tempfile
import unittest
from unittest import mock

from assistant import catalog, weather, winutil
from assistant.cli import dispatch
from assistant.commands import load_all
from assistant.commands.apps import KNOWN_APPS, open_app
from tests.helpers import make_context

load_all()


class FileExplorerTests(unittest.TestCase):
    """The program command, which is where "open file explorer" actually lands."""

    def test_every_name_he_might_say_is_a_program_on_the_list(self):
        for name in ("explorer", "files", "file explorer", "windows explorer",
                     "file manager", "my files"):
            self.assertIn(name, KNOWN_APPS, name)
            self.assertEqual(KNOWN_APPS[name][0], "explorer.exe", name)

    def test_opening_it_by_the_words_he_uses_starts_explorer(self):
        with mock.patch.object(winutil, "is_windows", return_value=True), \
                mock.patch.object(winutil, "find_program",
                                  side_effect=lambda n: r"C:\Windows\explorer.exe"
                                  if "explorer" in n.lower() else ""), \
                mock.patch.object(winutil, "start_process",
                                  return_value=(True, "Started explorer.exe")) as started:
            worked, message = open_app("file explorer")
        self.assertTrue(worked, message)
        self.assertIn("File Explorer", message)
        self.assertEqual(started.call_args[0][0], [r"C:\Windows\explorer.exe"])

    def test_the_app_command_reaches_it_too(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            with mock.patch.object(winutil, "is_windows", return_value=True), \
                    mock.patch.object(winutil, "find_program",
                                      side_effect=lambda n: r"C:\Windows\explorer.exe"
                                      if "explorer" in n.lower() else ""), \
                    mock.patch.object(winutil, "start_process",
                                      return_value=(True, "Started explorer.exe")):
                result = dispatch("app", ["file", "explorer"], context)
        self.assertTrue(result.ok, result.text)
        self.assertIn("File Explorer", result.text)


class WindowsFolderLookupTests(unittest.TestCase):
    """File Explorer lives in the Windows folder, which a shortened PATH can lose."""

    def test_a_program_in_the_windows_folder_is_found_without_the_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = os.path.join(tmp, "explorer.exe")
            open(exe, "w").close()
            with mock.patch.object(winutil, "is_windows", return_value=True), \
                    mock.patch.object(winutil.shutil, "which", return_value=None), \
                    mock.patch.object(winutil, "from_registry", return_value=""), \
                    mock.patch.object(winutil, "from_start_menu", return_value=""), \
                    mock.patch.object(winutil, "from_usual_folders", return_value=""), \
                    mock.patch.dict(os.environ, {"SystemRoot": tmp}):
                self.assertEqual(winutil.find_program("explorer.exe"), exe)
                self.assertEqual(winutil.how_it_was_found("explorer.exe"), "in the Windows folder")

    def test_nothing_there_means_nothing_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(winutil.shutil, "which", return_value=None), \
                    mock.patch.object(winutil, "from_registry", return_value=""), \
                    mock.patch.object(winutil, "from_start_menu", return_value=""), \
                    mock.patch.object(winutil, "from_usual_folders", return_value=""), \
                    mock.patch.dict(os.environ, {"SystemRoot": tmp}):
                self.assertEqual(winutil.find_program("explorer.exe"), "")

    def test_the_message_says_where_it_looked(self):
        said = winutil.not_found_message("explorer.exe")
        self.assertIn("Windows folder", said)
        self.assertIn("full path", said)


class WeatherTests(unittest.TestCase):
    """It needs no key, and when it cannot answer it says what to do."""

    def test_a_working_answer_is_one_short_sentence(self):
        said = weather.describe("Bhubaneswar", fetch=lambda url: {
            "current_condition": [{"temp_C": "25", "FeelsLikeC": "26", "humidity": "54",
                                   "windspeedKmph": "7",
                                   "weatherDesc": [{"value": "Sunny"}]}],
            "nearest_area": [{"areaName": [{"value": "Bhubaneswar"}]}],
        })
        self.assertTrue(said.startswith("Bhubaneswar: 25 degrees, sunny."), said)

    def test_no_key_is_needed_anywhere_in_the_module(self):
        source = (catalog.__file__ and weather.__file__)
        with open(source, encoding="utf-8") as stream:
            text = stream.read()
        for word in ("api_key", "apikey", "token", "Authorization"):
            self.assertNotIn(word, text, "the weather module asks for a key")

    def test_a_network_failure_says_what_to_do_next(self):
        def broken(url):
            raise weather.WeatherError("the network could not be reached")

        with self.assertRaises(weather.WeatherError) as caught:
            weather.describe("Bhubaneswar", fetch=broken)
        said = str(caught.exception)
        self.assertIn("could not read the weather", said)
        self.assertIn("Check the connection and try again", said)

    def test_without_a_city_it_suggests_naming_one(self):
        def broken(url):
            raise weather.WeatherError("the network could not be reached")

        with self.assertRaises(weather.WeatherError) as caught:
            weather.describe("", fetch=broken)
        self.assertIn("Saying a city's name", str(caught.exception))

    def test_a_service_that_sends_nothing_usable_says_so(self):
        with self.assertRaises(weather.WeatherError) as caught:
            weather.describe("Bhubaneswar", fetch=lambda url: {})
        self.assertIn("Try again in a moment", str(caught.exception))


class StaleNameTests(unittest.TestCase):
    """A name the provider has retired is caught by the check, not by him."""

    LIVE = {
        "nvidia": ["nvidia/nemotron-3.5-lightning-30b-a3b",
                   "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
                   "nvidia/nemotron-3-ultra-550b-a55b"],
        "openrouter": [],
    }

    def test_the_names_this_assistant_suggests_are_on_the_provider_list(self):
        checked, stale = catalog.stale_models(live=self.LIVE)
        self.assertEqual(stale, [])
        self.assertIn("nvidia", checked)

    def test_a_retired_name_is_reported_with_the_provider(self):
        live = {"nvidia": ["nvidia/nemotron-3.5-lightning-30b-a3b"], "openrouter": []}
        checked, stale = catalog.stale_models(live=live)
        self.assertIn("nvidia", checked)
        self.assertEqual(stale[0][0], "nvidia")
        self.assertIn("nvidia/nemotron-3-nano-omni-30b-a3b-reasoning", stale[0][1])

    def test_a_provider_that_cannot_be_reached_is_not_called_wrong(self):
        def broken(url, timeout):
            raise OSError("no connection")

        checked, stale = catalog.stale_models(fetch=broken)
        self.assertEqual(checked, [])
        self.assertEqual(stale, [])

    def test_the_doctor_reports_it_in_words(self):
        from assistant.commands import doctor_cmd

        def reader(url, timeout):
            if "nvidia" in url:
                return {"data": [{"id": "nvidia/nemotron-3.5-lightning-30b-a3b"}]}
            return {"data": [{"id": name} for name, _line
                             in catalog.DOCUMENTED.get("openrouter", [])]}

        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            context.fetch = reader
            label, state, detail = doctor_cmd._model_names_row(context)
        self.assertEqual(label, "Model names")
        self.assertEqual(state, doctor_cmd.WARN)
        self.assertIn("retired at the provider", detail)
        self.assertIn("nvidia", detail)

    def test_the_doctor_says_nothing_is_wrong_when_the_lists_agree(self):
        from assistant.commands import doctor_cmd

        def reader(url, timeout):
            if "nvidia" in url:
                return {"data": [{"id": name} for name in self.LIVE["nvidia"]]}
            return {"data": [{"id": name} for name, _line
                             in catalog.DOCUMENTED.get("openrouter", [])]}

        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            context.fetch = reader
            label, state, detail = doctor_cmd._model_names_row(context)
        self.assertEqual(state, doctor_cmd.OK, detail)
        self.assertIn("nvidia", detail)


if __name__ == "__main__":
    unittest.main()
