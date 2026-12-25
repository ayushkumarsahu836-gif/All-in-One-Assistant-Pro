"""The phone's voice setting and the pieces the hosted voice is asked for.

These run the real bridge, not a copy of its rules: the same code the app calls
from Kotlin. What is checked here is what can be checked without a device - the
setting, the language, the cutting of a reply into pieces, the cost, and that the
key never appears in anything the screen can see.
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


class PhoneVoiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="phone-voice-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        # Starting the bridge tells the process it is a phone, which it must not
        # go on believing after this test: the other tests run as a computer.
        self.before = dict(os.environ)
        self.addCleanup(self.restore)
        androidbridge.start(self.tmp)

    def restore(self):
        for key in ("HOME", "XDG_CONFIG_HOME", "APPDATA", "ALLINONE_PLATFORM"):
            if key in self.before:
                os.environ[key] = self.before[key]
            else:
                os.environ.pop(key, None)

    def config(self):
        return androidbridge._state["context"].config

    def test_the_phone_starts_on_its_own_voice(self):
        info = json.loads(androidbridge.voice())
        self.assertEqual(info["engine"], "android")
        self.assertEqual(len(info["languages"]), 23)
        self.assertFalse(info["key_set"])
        self.assertEqual(info["chunk"], 300)
        self.assertAlmostEqual(info["rate_per_1000"], 0.025)
        self.assertTrue(info["url"].startswith("https://fal.run/"))

    def test_choosing_the_hosted_voice_saves_it(self):
        saved = json.loads(androidbridge.save_settings(json.dumps(
            {"voice": "chatterbox-api", "voice_language": "Hindi",
             "chatterbox_key": "k-123"})))
        self.assertTrue(saved["ok"], saved)
        info = json.loads(androidbridge.voice())
        self.assertEqual(info["engine"], "chatterbox-api")
        self.assertEqual(info["language"], "hi")
        self.assertEqual(info["language_name"], "Hindi")
        self.assertTrue(info["key_set"])
        # The desktop's own setting is untouched: on a phone it is Kotlin that speaks.
        self.assertEqual(str(self.config().get("speech_backend") or ""), "")

    def test_a_language_it_does_not_speak_is_refused(self):
        saved = json.loads(androidbridge.save_settings(json.dumps({"voice_language": "Klingon"})))
        self.assertFalse(saved["ok"])
        self.assertIn("23", saved["message"])

    def test_a_voice_it_does_not_have_is_refused(self):
        saved = json.loads(androidbridge.save_settings(json.dumps({"voice": "sapi"})))
        self.assertFalse(saved["ok"])
        self.assertIn("no voice", saved["message"])

    def test_the_key_never_reaches_a_screen(self):
        androidbridge.save_settings(json.dumps({"chatterbox_key": "secret-key-42"}))
        for answer in (androidbridge.voice(), androidbridge.settings()):
            self.assertNotIn("secret-key-42", answer)
        # Only the player's own call hands it over, and only inside the app.
        self.assertEqual(json.loads(androidbridge.voice_key())["key"], "secret-key-42")

    def test_a_long_answer_is_cut_where_the_service_allows(self):
        text = ("This is one sentence. " * 40).strip()
        plan = json.loads(androidbridge.voice_plan(text))
        self.assertTrue(plan["ok"])
        self.assertGreater(len(plan["pieces"]), 1)
        for piece in plan["pieces"]:
            self.assertLessEqual(len(piece), 300, piece)
        # Nothing is lost in the cutting: every word is still there, in order.
        self.assertEqual(" ".join(plan["pieces"]).split(), text.split())
        self.assertEqual(plan["characters"], sum(len(piece) for piece in plan["pieces"]))
        self.assertAlmostEqual(plan["cost"], round(plan["characters"] / 1000 * 0.025, 4))
        # The player is given the rules rather than keeping its own copy.
        self.assertTrue(plan["url"].startswith("https://fal.run/"))
        self.assertEqual(plan["chunk"], 300)

    def test_the_language_is_asked_for_by_name(self):
        androidbridge.save_settings(json.dumps({"voice_language": "hi-IN"}))
        plan = json.loads(androidbridge.voice_plan("Namaste"))
        self.assertEqual(plan["language"], "hindi")

    def test_a_machine_wide_settings_folder_is_never_used(self):
        """Windows takes the settings folder from APPDATA, so the bridge pins it.

        Without this, a phone bridge on a Windows machine reads the real user's
        settings file: a key saved by one run is already there in the next, which
        is exactly how this failed on the Windows test run.
        """
        from unittest import mock

        from assistant import config as config_module

        decoy = Path(self.tmp) / "machine-wide"
        decoy.mkdir()
        os.environ["APPDATA"] = str(decoy)
        androidbridge.start(self.tmp)
        with mock.patch.object(sys, "platform", "win32"):
            directory = config_module.default_config_dir()
        self.assertEqual(Path(self.tmp).resolve(), directory.parent.resolve(),
                         "the settings folder is not the app's own")
        self.assertNotEqual(decoy.resolve(), directory.parent.resolve())
        self.assertTrue(
            str(androidbridge._state["context"].config.path).startswith(str(self.tmp)),
            "the running assistant is not using the app's own settings file")

    def test_the_page_of_things_the_phone_cannot_do_says_this(self):
        lines = json.loads(androidbridge.limits())
        joined = " ".join(lines)
        self.assertIn("3.2 gigabytes", joined)
        self.assertIn("fal.ai", joined)


if __name__ == "__main__":
    unittest.main()
