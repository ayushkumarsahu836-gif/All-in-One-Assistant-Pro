"""Tests for settings and the notes store."""
import json
import tempfile
import unittest
from pathlib import Path

from assistant.config import Config, default_config_dir, parse_bool
from assistant.notes import NoteStore


class ParseBoolTests(unittest.TestCase):
    def test_true_words(self):
        for word in ("yes", "YES", "true", "on", "1", "y", True):
            self.assertTrue(parse_bool(word))

    def test_false_words(self):
        for word in ("no", "NO", "false", "off", "0", "n", False):
            self.assertFalse(parse_bool(word))

    def test_rubbish_is_refused(self):
        with self.assertRaises(ValueError):
            parse_bool("maybe")


class ConfigTests(unittest.TestCase):
    def test_defaults_are_safe(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Config.load(str(Path(tmp) / "config.json"))
        self.assertFalse(config.get("allow_power_actions"))
        self.assertFalse(config.get("allow_file_delete"))
        self.assertFalse(config.get("allow_typing"))
        self.assertTrue(config.get("speech_enabled"))

    def test_set_and_save_and_load_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "config.json")
            config = Config.load(path)
            config.set("allow_file_delete", "yes")
            config.set("speech_rate", 3)
            config.save()

            again = Config.load(path)
        self.assertTrue(again.get("allow_file_delete"))
        self.assertEqual(again.get("speech_rate"), 3)

    def test_out_of_range_value_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Config.load(str(Path(tmp) / "config.json"))
        with self.assertRaises(ValueError):
            config.set("speech_rate", 99)
        with self.assertRaises(ValueError):
            config.set("speech_volume", -1)
        self.assertEqual(config.get("speech_rate"), 0)

    def test_unknown_setting_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Config.load(str(Path(tmp) / "config.json"))
        with self.assertRaises(KeyError):
            config.set("allow_everything", "yes")

    def test_broken_file_falls_back_to_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text("{ this is not json", encoding="utf-8")
            config = Config.load(str(path))
        self.assertTrue(config.get("speech_enabled"))
        self.assertFalse(config.get("allow_file_delete"))

    def test_unknown_keys_in_the_file_are_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text(json.dumps({"allow_file_delete": "yes", "made_up": 5}), encoding="utf-8")
            config = Config.load(str(path))
        self.assertTrue(config.get("allow_file_delete"))
        self.assertNotIn("made_up", config.as_dict())

    def test_config_dir_is_inside_the_user_folder(self):
        directory = default_config_dir()
        self.assertIn("AllInOneAssistantPro", str(directory))


class NoteStoreTests(unittest.TestCase):
    def test_add_and_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = NoteStore(Path(tmp) / "notes.json")
            store.add("buy milk")
            store.add("call the trainer")
            notes = store.all()
        self.assertEqual([note["text"] for note in notes], ["buy milk", "call the trainer"])

    def test_empty_note_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = NoteStore(Path(tmp) / "notes.json")
        with self.assertRaises(ValueError):
            store.add("   ")

    def test_get_is_one_based(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = NoteStore(Path(tmp) / "notes.json")
            store.add("first")
            self.assertEqual(store.get(1)["text"], "first")
            self.assertIsNone(store.get(2))
            self.assertIsNone(store.get(0))

    def test_delete_shifts_the_numbers(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = NoteStore(Path(tmp) / "notes.json")
            store.add("first")
            store.add("second")
            removed = store.delete(1)
            notes = store.all()
        self.assertEqual(removed["text"], "first")
        self.assertEqual([note["text"] for note in notes], ["second"])

    def test_delete_out_of_range_changes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = NoteStore(Path(tmp) / "notes.json")
            store.add("only")
            self.assertIsNone(store.delete(9))
            self.assertEqual(len(store.all()), 1)

    def test_clear_reports_how_many_went(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = NoteStore(Path(tmp) / "notes.json")
            store.add("a")
            store.add("b")
            self.assertEqual(store.clear(), 2)
            self.assertEqual(store.all(), [])

    def test_broken_file_reads_as_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "notes.json"
            path.write_text("not json at all", encoding="utf-8")
            store = NoteStore(path)
            self.assertEqual(store.all(), [])
            store.add("still works")
            self.assertEqual(len(store.all()), 1)


if __name__ == "__main__":
    unittest.main()
