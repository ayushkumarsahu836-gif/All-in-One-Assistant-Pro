"""The defects he found by using v6.6.7 on Windows, one test each.

Dictation that talks over him, File Explorer that does not open, weather that
does nothing, the providers that were missing, and the update path he will use
instead of a setup file.
"""
import tempfile
import unittest
from unittest import mock

from assistant import ai, catalog, dictation, updates, weather
from assistant.cli import dispatch
from tests.helpers import RecordingBackend, make_context


class DictationIsSilentTests(unittest.TestCase):
    """While the microphone is open the assistant says nothing at all."""

    class Speaker:
        def __init__(self):
            self.enabled = True
            self.said = []
            self.stopped = 0

        def stop(self):
            self.stopped += 1

        def say(self, text):
            self.said.append(text)

    def test_the_voice_is_off_for_the_whole_time_it_listens(self):
        speaker = self.Speaker()
        context = mock.Mock()
        context.speaker = speaker
        context.config = {}
        seen = {}

        def hear(config):
            seen["enabled_while_listening"] = speaker.enabled
            return "done"

        result = dictation.listen_once(context, hear=hear)
        self.assertEqual(result, "done")
        self.assertFalse(seen["enabled_while_listening"],
                         "the voice was on while the microphone was open")
        self.assertGreaterEqual(speaker.stopped, 1, "the voice was not stopped first")
        self.assertEqual(speaker.said, [], "something was said over the person speaking")

    def test_the_voice_comes_back_afterwards(self):
        speaker = self.Speaker()
        context = mock.Mock()
        context.speaker = speaker
        context.config = {}
        dictation.listen_once(context, hear=lambda config: "done")
        self.assertTrue(speaker.enabled)

    def test_the_voice_comes_back_even_when_hearing_fails(self):
        speaker = self.Speaker()
        context = mock.Mock()
        context.speaker = speaker
        context.config = {}

        def boom(config):
            raise RuntimeError("the microphone broke")

        with self.assertRaises(RuntimeError):
            dictation.listen_once(context, hear=boom)
        self.assertTrue(speaker.enabled, "the voice was left switched off for good")


class OpenFileExplorerTests(unittest.TestCase):
    """`open file explorer` must open the program, not look for a folder."""

    def test_file_explorer_is_treated_as_a_program(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            with mock.patch("assistant.commands.apps.open_app",
                            return_value=(True, "Opening File Explorer.")) as opened, \
                 mock.patch("assistant.winutil.open_target") as by_path:
                result = dispatch("open", ["file", "explorer"], context)
        opened.assert_called_once()
        self.assertEqual(opened.call_args[0][0], "explorer")
        by_path.assert_not_called()
        self.assertIn("File Explorer", result.text)

    def test_a_plain_path_still_opens_by_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            with mock.patch("assistant.commands.apps.open_app") as opened, \
                 mock.patch("assistant.winutil.open_target",
                            return_value=(True, "Opening /tmp")) as by_path:
                dispatch("open", ["/tmp"], context)
        opened.assert_not_called()
        by_path.assert_called_once()

    def test_explorer_is_started_as_a_program_not_a_document(self):
        with mock.patch("assistant.winutil.is_windows", return_value=True), \
             mock.patch("assistant.winutil.find_program",
                        side_effect=lambda n: "explorer.exe" if "explorer" in n.lower() else ""), \
             mock.patch("assistant.winutil.start_process",
                        return_value=(True, "Started explorer.exe")) as started, \
             mock.patch("os.startfile", create=True) as document:
            worked, said = __import__("assistant.commands.apps",
                                      fromlist=["open_app"]).open_app("explorer")
        self.assertTrue(worked, said)
        started.assert_called_once()
        self.assertEqual(started.call_args[0][0], ["explorer.exe"])
        document.assert_not_called()


class WeatherTests(unittest.TestCase):
    """Weather answers, in words, with no key."""

    DATA = {
        "current_condition": [{"temp_C": "28", "FeelsLikeC": "31", "humidity": "64",
                               "windspeedKmph": "9",
                               "weatherDesc": [{"value": "Partly cloudy"}]}],
        "nearest_area": [{"areaName": [{"value": "Bhubaneswar"}]}],
    }

    def test_it_says_the_temperature_the_sky_and_the_place(self):
        said = weather.describe("Bhubaneswar", fetch=lambda url: self.DATA)
        self.assertIn("Bhubaneswar", said)
        self.assertIn("28 degrees", said)
        self.assertIn("partly cloudy", said.lower())
        self.assertIn("Humidity 64", said)

    def test_the_command_answers_with_that_sentence(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            with mock.patch("assistant.weather.describe",
                            return_value="Bhubaneswar: 28 degrees."):
                result = dispatch("weather", ["Bhubaneswar"], context)
        self.assertTrue(result.ok, result.text)
        self.assertIn("28 degrees", result.text)

    def test_a_service_that_fails_says_so_and_does_nothing_else(self):
        def broken(url):
            raise weather.WeatherError("the network could not be reached")

        with self.assertRaises(weather.WeatherError) as caught:
            weather.describe("Bhubaneswar", fetch=broken)
        self.assertIn("could not read the weather", str(caught.exception))

    def test_the_command_reports_that_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            with mock.patch("assistant.weather.describe",
                            side_effect=weather.WeatherError("the network could not be reached")):
                result = dispatch("weather", [], context)
        self.assertFalse(result.ok)
        self.assertIn("Nothing else happened", result.text)


class WeatherPlaceTests(unittest.TestCase):
    """The weather names the district, and says when the place is only a guess."""

    DATA = {
        "current_condition": [{"temp_C": "24", "FeelsLikeC": "24", "humidity": "70",
                               "windspeedKmph": "6",
                               "weatherDesc": [{"value": "Clear"}]}],
        "nearest_area": [{"areaName": [{"value": "Baripada"}],
                          "region": [{"value": "Orissa"}]}],
    }

    def test_the_region_is_named_beside_the_town(self):
        said = weather.describe("Baripada", fetch=lambda url: self.DATA)
        self.assertTrue(said.startswith("Baripada, Orissa:"), said)

    def test_a_region_already_in_the_name_is_not_repeated(self):
        data = {"current_condition": self.DATA["current_condition"],
                "nearest_area": [{"areaName": [{"value": "Baripada, Orissa"}],
                                  "region": [{"value": "Orissa"}]}]}
        said = weather.describe("Baripada", fetch=lambda url: data)
        self.assertTrue(said.startswith("Baripada, Orissa:"), said)
        self.assertNotIn("Orissa, Orissa", said)

    def test_a_note_about_where_the_place_came_from_is_added(self):
        said = weather.describe("Baripada", fetch=lambda url: self.DATA,
                                note=" That place is a guess from your network.")
        self.assertIn("24 degrees", said)
        self.assertTrue(said.endswith("guess from your network."), said)

    def test_coordinates_are_asked_for_as_coordinates(self):
        seen = {}

        def fetch(url):
            seen["url"] = url
            return self.DATA

        weather.describe("21.94,86.73", fetch=fetch)
        self.assertIn("21.94", seen["url"])

    def test_the_command_never_asks_with_no_place_at_all(self):
        # An empty place is the whole bug: the service then answers with the
        # town of the internet connection instead of his own.
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            asked = {}

            def describe(query, note=""):
                asked["query"] = query
                return "Baripada, Orissa: 24 degrees."

            with mock.patch("assistant.weather.describe", side_effect=describe):
                result = dispatch("weather", [], context)
        self.assertTrue(result.ok, result.text)
        self.assertTrue(asked["query"].strip(), "the weather was asked with no place")
        self.assertIn("Baripada", asked["query"])

    def test_a_place_he_names_is_the_one_asked_for(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            asked = {}

            def describe(query, note=""):
                asked["query"] = query
                return "Puri, Orissa: 26 degrees."

            with mock.patch("assistant.weather.describe", side_effect=describe):
                dispatch("weather", ["Puri"], context)
        self.assertEqual(asked["query"], "Puri")

    def test_the_place_command_says_and_sets_the_place(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            said = dispatch("place", [], context)
            self.assertTrue(said.ok, said.text)
            self.assertIn("Baripada", said.text)
            set_it = dispatch("place", ["Puri", "Odisha"], context)
            self.assertTrue(set_it.ok, set_it.text)
            self.assertIn("Puri Odisha", set_it.text)
            self.assertEqual(context.config.get("home_place"), "Puri Odisha")


class CohereAndNvidiaTests(unittest.TestCase):
    """The two providers he named are in the app, with models to use."""

    def test_both_are_providers_with_their_own_address(self):
        self.assertIn("cohere", ai.PROVIDERS)
        self.assertIn("nvidia", ai.PROVIDERS)
        for name in ("cohere", "nvidia"):
            self.assertTrue(ai.EXAMPLES.get(name), name + " has no example model")
            self.assertIn(name, catalog.KEY_PAGES)

    def test_their_models_are_listed_and_routed_to_them(self):
        for provider in ("cohere", "nvidia"):
            names = [name for name, _line in catalog.DOCUMENTED.get(provider, [])]
            self.assertTrue(names, provider + " lists no models")
            for name in names:
                self.assertEqual(catalog.api_route_for(name)[0], provider, name)

    def test_use_accepts_a_cohere_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            result = dispatch("use", ["command-a-03-2025"], context)
        self.assertIn("command-a-03-2025", result.text)
        self.assertNotIn("not in the table", result.text)


class TheUpdateHeWillUseTests(unittest.TestCase):
    """He updates from inside the app, so that path has to work on Windows."""

    def release(self):
        names = ("All-in-One-Assistant-Pro-9.9.9-x64-setup.exe",
                 "All-in-One-Assistant-Pro-9.9.9-x64-setup-slim.exe",
                 "All-in-One-Assistant-Pro-9.9.9-win32.exe",
                 "All-in-One-Assistant-Pro-9.9.9-macos-arm64",
                 "All-in-One-Assistant-Pro-9.9.9-linux-x64")
        assets = [{"name": name, "size": 10, "browser_download_url": "https://x/" + name}
                  for name in names]
        return lambda target, timeout=1.0: {"tag_name": "v9.9.9", "assets": assets}

    def test_a_64_bit_windows_machine_gets_the_full_setup(self):
        chosen = updates.file_for_this_machine(self.release(), name="win32", bits=64)[1]
        self.assertEqual(chosen, "All-in-One-Assistant-Pro-9.9.9-x64-setup.exe")

    def test_a_32_bit_windows_machine_gets_the_32_bit_program(self):
        chosen = updates.file_for_this_machine(self.release(), name="win32", bits=32)[1]
        self.assertEqual(chosen, "All-in-One-Assistant-Pro-9.9.9-win32.exe")

    def test_the_update_runs_the_setup_silently_and_nothing_else(self):
        with mock.patch.object(updates.proc, "popen") as started, \
             mock.patch.object(updates, "can_install_here", return_value=True):
            said = updates.install("C:/Temp/setup.exe")
        started.assert_called_once()
        command = started.call_args[0][0]
        self.assertEqual(command[0], "C:/Temp/setup.exe")
        self.assertIn("/SILENT", command)
        self.assertIn("The new version is installing itself now", said)


if __name__ == "__main__":
    unittest.main()
