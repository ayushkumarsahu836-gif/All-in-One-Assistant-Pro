"""The phone app, checked where it can be checked without a phone.

These tests run on the build machine, not on Android. They prove three things
that would otherwise be guesses:

* the Python the app carries answers the same commands the console does,
* the model picker is built from the catalogue rather than a second list,
* the app's screens are made of words, so a screen reader has something to say.
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent
ANDROID = ROOT / "android"
BRIDGE_DIR = ANDROID / "app" / "src" / "main" / "python"


def _load_bridge():
    """Import the bridge the way the app does, from its own folder."""
    if str(BRIDGE_DIR) not in sys.path:
        sys.path.insert(0, str(BRIDGE_DIR))
    import androidbridge

    return androidbridge


class BridgeTests(unittest.TestCase):
    """The brain the app carries is the brain the desktop ships."""

    def setUp(self):
        self.bridge = _load_bridge()
        self.folder = tempfile.mkdtemp()
        self.saved = {key: os.environ.get(key)
                      for key in ("HOME", "XDG_CONFIG_HOME", "ALLINONE_PLATFORM")}
        self.bridge.start(self.folder)

    def tearDown(self):
        for key, value in self.saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self.bridge._state["context"] = None
        self.bridge._state["started"] = False

    def run_line(self, line: str) -> dict:
        return json.loads(self.bridge.run(line))

    def test_the_same_commands_answer_on_the_phone(self):
        for line in ("time", "today", "aimodel", "keys", "notes"):
            answer = self.run_line(line)
            self.assertTrue(answer["text"], line + " gave no words")
            self.assertTrue(answer["ok"], line + " failed: " + answer["text"])

    def test_help_feedback_and_privacy_answer_on_the_phone(self):
        for line, marker in (("help", "aimodel"),
                             ("feedback", "github.com"),
                             ("privacy", "Privacy")):
            answer = self.run_line(line)
            self.assertTrue(answer["ok"], line + " failed: " + answer["text"])
            self.assertIn(marker, answer["text"], line + " did not answer as the desktop does")

    def test_the_settings_screen_offers_help_feedback_and_privacy(self):
        app = (ANDROID / "app" / "src" / "main" / "java" / "org" / "blindteck"
               / "allinone" / "ui" / "App.kt").read_text(encoding="utf-8")
        self.assertIn("Help and feedback", app)
        self.assertIn("Privacy policy", app)
        self.assertIn('command = "feedback"', app)
        self.assertIn('command = "privacy"', app)

    def test_the_full_command_list_is_there(self):
        answer = self.run_line("help")
        self.assertIn("aimodel", answer["text"])
        self.assertIn("models", answer["text"])
        self.assertGreater(len(answer["text"]), 1000)

    def test_a_model_can_be_chosen_over_each_route(self):
        both = self.run_line("use api gemma3:4b")
        self.assertTrue(both["ok"], both["text"])
        self.assertIn("openrouter", both["text"].lower())
        download = self.run_line("use download gemma3:4b")
        self.assertIn("ollama", download["text"].lower())

    def test_a_route_that_does_not_exist_is_refused_in_words(self):
        answer = self.run_line("use api gemini-4-carbon")
        self.assertTrue(answer["text"])
        self.assertIn("gemini", answer["text"].lower())

    def test_a_question_the_phone_cannot_ask_says_so(self):
        with self.assertRaises(self.bridge.NeedsAnAnswer) as caught:
            self.bridge._cannot_ask("Delete the file?")
        self.assertIn("nothing was changed", str(caught.exception))
        self.assertIn("computer", str(caught.exception))

    def test_the_key_never_comes_back_out(self):
        saved = json.loads(self.bridge.save_settings(json.dumps({"key": "not-a-real-key"})))
        self.assertTrue(saved["ok"])
        shown = self.bridge.settings()
        self.assertIn('"key_set": true', shown)
        self.assertNotIn("not-a-real-key", shown)

    def test_a_bad_provider_is_refused(self):
        answer = json.loads(self.bridge.save_settings(json.dumps({"provider": "nonsense"})))
        self.assertFalse(answer["ok"])
        self.assertIn("not a provider", answer["message"])

    def test_the_model_picker_comes_from_the_catalogue(self):
        catalog = json.loads(self.bridge.catalog())
        self.assertGreater(len(catalog["models"]), 20)
        self.assertGreater(len(catalog["providers"]), 4)
        keys = {model["key"] for model in catalog["models"]}
        self.assertIn("gemma3:4b", keys)
        self.assertIn("gemini-flash-latest", keys)
        both = [model for model in catalog["models"] if len(model["routes"]) == 2]
        self.assertTrue(both, "no model offers both a download and an API route")
        for model in catalog["models"]:
            self.assertTrue(model["routes_line"], model["key"] + " has no route line")
            for route in model["routes"]:
                self.assertIn(route["route"], ("download", "api"))
                self.assertTrue(route["name"], model["key"] + " has a route with no name")

    def test_the_phone_is_never_treated_as_a_linux_desktop(self):
        from assistant import updates

        self.assertEqual(updates.this_platform(), "android")
        self.assertFalse(updates.can_install_here(),
                         "the phone cannot install an update by itself")

    def test_the_update_check_offers_the_phone_file(self):
        from assistant import updates

        fake = {
            "tag_name": "v99.0.0",
            "html_url": "https://example.test/release",
            "assets": [
                {"name": "All-in-One-Assistant-Pro-99.0.0-x64-setup.exe",
                 "browser_download_url": "https://example.test/setup.exe", "size": 141549488},
                {"name": "All-in-One-Assistant-Pro-99.0.0-linux-x64",
                 "browser_download_url": "https://example.test/linux", "size": 50000000},
                {"name": "All-in-One-Assistant-Pro-99.0.0-macos-arm64",
                 "browser_download_url": "https://example.test/mac", "size": 50000000},
                {"name": "All-in-One-Assistant-Pro-99.0.0-android.apk",
                 "browser_download_url": "https://example.test/aio.apk", "size": 46084606},
            ],
        }

        def reader(url, timeout=0):
            return fake

        self.assertEqual(updates.file_for_this_machine(reader)[1],
                         "All-in-One-Assistant-Pro-99.0.0-android.apk")
        said = self.bridge._phone_update(reader)
        self.assertIn("-android.apk", said)
        self.assertIn("https://example.test/aio.apk", said)
        self.assertNotIn("setup.exe", said)
        self.assertNotIn("linux-x64", said)
        self.assertIn("Android asks", said)

    def test_a_release_with_no_phone_file_says_so(self):
        fake = {"tag_name": "v99.0.0", "html_url": "https://example.test/release",
                "assets": [{"name": "All-in-One-Assistant-Pro-99.0.0-x64-setup.exe",
                            "browser_download_url": "https://example.test/setup.exe",
                            "size": 1}]}

        def reader(url, timeout=0):
            return fake

        said = self.bridge._phone_update(reader)
        self.assertIn("no file for Android", said)

    def test_the_phone_says_what_it_cannot_do(self):
        limits = json.loads(self.bridge.limits())
        self.assertTrue(limits)
        joined = " ".join(limits).lower()
        self.assertIn("windows", joined)
        self.assertIn("ollama", joined)


class AppTests(unittest.TestCase):
    """The app itself: words on every control, nothing that needs eyes."""

    def kotlin(self) -> str:
        folder = ANDROID / "app" / "src" / "main" / "java"
        return "\n".join(path.read_text(encoding="utf-8")
                         for path in folder.rglob("*.kt"))

    def test_every_control_has_words(self):
        source = self.kotlin()
        self.assertIn("Text(", source)
        # An icon-only control says nothing to a screen reader, so there are none.
        for banned in ("IconButton(", "Icon(", "Image("):
            self.assertNotIn(banned, source, banned + " has no words for a screen reader")
        self.assertNotIn("contentDescription = null", source)

    def test_answers_are_announced(self):
        source = self.kotlin()
        self.assertIn("LiveRegionMode.Polite", source)
        self.assertIn("liveRegion", source)

    def test_the_voice_is_silent_while_the_microphone_is_open(self):
        """The release's silent-listening rule, on the phone's own voice."""
        app = (ANDROID / "app" / "src" / "main" / "java" / "org" / "blindteck"
               / "allinone" / "ui" / "App.kt").read_text(encoding="utf-8")
        talk = (ANDROID / "app" / "src" / "main" / "java" / "org" / "blindteck"
                / "allinone" / "Talk.kt").read_text(encoding="utf-8")
        # The app speaks through one door, Voice, so that is the door the rule
        # is checked at: it must stop both voices, and it must be shut before the
        # microphone opens.
        voice = (ANDROID / "app" / "src" / "main" / "java" / "org" / "blindteck"
                 / "allinone" / "Voice.kt").read_text(encoding="utf-8")
        self.assertIn("Voice.hold()", app, "the voice is never stopped for dictation")
        self.assertIn("Voice.release()", app, "the voice is never allowed back")
        self.assertLess(app.find("Voice.hold()"), app.find("dictate.launch("),
                        "the voice must stop before the microphone opens")
        self.assertIn("fun hold()", voice)
        self.assertIn("Chatterbox.stop()", voice, "the hosted voice is not stopped")
        self.assertIn("Talk.hold()", voice, "the phone's own voice is not stopped")
        self.assertIn("if (muted", talk,
                      "the phone's voice does not check whether the microphone is open")

    def test_the_conversation_loop_takes_turns_by_itself(self):
        """The 6.6.11 loop, in the phone's own code, in the same order."""
        app = (ANDROID / "app" / "src" / "main" / "java" / "org" / "blindteck"
               / "allinone" / "ui" / "App.kt").read_text(encoding="utf-8")
        ears = (ANDROID / "app" / "src" / "main" / "java" / "org" / "blindteck"
                / "allinone" / "Listener.kt").read_text(encoding="utf-8")

        self.assertIn("Tell me, I am listening.", app)
        invite_at = app.find("fun invite()")
        self.assertGreater(invite_at, -1)
        cue = app.find("Tell me, I am listening.", invite_at)
        hold = app.find("Voice.hold()", invite_at)
        start = app.find("ears.value?.start()", invite_at)
        self.assertGreater(cue, -1)
        self.assertGreater(hold, cue, "the voice must stop after the cue, before the microphone")
        self.assertGreater(start, hold, "the microphone opens only after the voice is stopped")
        self.assertIn("Voice.release()", app)
        self.assertIn("Voice.say(spoken) {", app)
        self.assertIn("isStop(", app)
        self.assertIn("Closed. Nothing is listening now.", app)
        self.assertIn("did not hear anything", app)
        self.assertIn("startListening(", ears)
        self.assertIn("stopListening(", ears)
        self.assertIn("onResults", ears)

    def test_headings_are_headings(self):
        source = self.kotlin()
        self.assertIn("heading()", source)

    def test_controls_are_big_enough_to_touch(self):
        source = self.kotlin()
        sizes = [int(value) for value in re.findall(r"heightIn\(min = (\d+)\.dp\)", source)]
        self.assertTrue(sizes)
        self.assertGreaterEqual(min(sizes), 48, "a control is smaller than 48dp")

    def test_the_manifest_asks_only_for_what_it_uses(self):
        tree = ElementTree.parse(ANDROID / "app" / "src" / "main" / "AndroidManifest.xml")
        namespace = "{http://schemas.android.com/apk/res/android}"
        permissions = {node.get(namespace + "name") for node in tree.iter("uses-permission")}
        self.assertEqual(
            permissions,
            {"android.permission.INTERNET", "android.permission.RECORD_AUDIO",
             "android.permission.ACCESS_COARSE_LOCATION"},
            "the app should need the network, the microphone and a rough location, and nothing else")
        # A rough location is enough to name his district for the weather, and the
        # finer permission is never asked for.
        self.assertNotIn("android.permission.ACCESS_FINE_LOCATION", permissions)

    def test_the_app_carries_the_desktop_version(self):
        text = (ANDROID / "app" / "build.gradle.kts").read_text(encoding="utf-8")
        self.assertIn("../assistant/__init__.py", text)
        self.assertIn("syncAssistant", text)

    def test_the_workflow_builds_an_apk_and_attaches_it(self):
        """Checked when the workflow is here.

        The workflow file needs a GitHub token with the `workflow` scope to
        push, and the one this repository is published with does not have it,
        so the file may not be in the tree. The build is then run by hand, which
        is what docs/ANDROID.md says. The check is skipped rather than failed,
        with the reason written out, so a missing file never blocks a release.
        """
        path = ROOT / ".github" / "workflows" / "build-android.yml"
        if not path.exists():
            self.skipTest("build-android.yml is not in this tree: the publishing "
                          "token has no workflow scope, so the APK is built by hand")
        text = path.read_text(encoding="utf-8")
        self.assertIn("assembleDebug", text)
        self.assertIn("android/app/build/outputs/apk/debug/app-debug.apk", text)
        self.assertIn("contents: write", text)
        self.assertIn("softprops/action-gh-release", text)
        self.assertIn("tests.test_android", text)

    def test_the_desktop_workflow_is_untouched(self):
        text = (ROOT / ".github" / "workflows" / "build-installer.yml").read_text(encoding="utf-8")
        self.assertIn("windows-latest", text)
        self.assertNotIn("android", text.lower())

    def test_the_phone_is_documented(self):
        page = ROOT / "docs" / "ANDROID.md"
        self.assertTrue(page.exists(), "docs/ANDROID.md is missing")
        text = page.read_text(encoding="utf-8")
        self.assertIn("Play Protect", text)
        self.assertIn("TalkBack", text)
        self.assertIn("Jieshuo", text)


if __name__ == "__main__":
    unittest.main()
