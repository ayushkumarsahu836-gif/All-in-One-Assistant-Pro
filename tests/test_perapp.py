"""Notes for one app only: kept, matched, capped, and unable to change the rules."""
import tempfile
import unittest
from pathlib import Path

from assistant import gate, perapp
from assistant.cli import run_line
from assistant.commands import load_all
from assistant.config import Config
from tests.helpers import make_context

load_all()


def config_in(tmp):
    return Config.load(str(Path(tmp) / "config.json"))


class StoreTests(unittest.TestCase):
    def test_a_note_is_filed_under_its_app(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = perapp.AppNoteStore(Path(tmp) / "app-notes.json")
            store.add("Notepad", "sign with Best, Sam")
            self.assertEqual(store.for_app("notepad"), ["sign with Best, Sam"])
            self.assertEqual(store.for_app("Notepad.exe"), ["sign with Best, Sam"])

    def test_a_note_for_one_app_does_not_apply_in_another(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = perapp.AppNoteStore(Path(tmp) / "app-notes.json")
            store.add("notepad", "sign with Best, Sam")
            self.assertEqual(store.for_app("chrome"), [])

    def test_the_app_name_in_front_is_matched_however_windows_spells_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = perapp.AppNoteStore(Path(tmp) / "app-notes.json")
            store.add("chrome", "open links in a new tab")
            self.assertEqual(store.for_app("Untitled - Google Chrome"), ["open links in a new tab"])

    def test_a_note_is_capped_so_it_cannot_crowd_the_question(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = perapp.AppNoteStore(Path(tmp) / "app-notes.json")
            note = store.add("notepad", "x" * 500)
            self.assertEqual(len(note), perapp.MAX_CHARS)

    def test_the_same_note_is_not_stored_twice(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = perapp.AppNoteStore(Path(tmp) / "app-notes.json")
            store.add("notepad", "sign with Best, Sam")
            store.add("notepad", "sign with Best, Sam")
            self.assertEqual(len(store.for_app("notepad")), 1)

    def test_too_many_notes_for_one_app_is_refused_in_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = perapp.AppNoteStore(Path(tmp) / "app-notes.json")
            for number in range(perapp.MAX_NOTES):
                store.add("notepad", "note " + str(number))
            with self.assertRaises(ValueError):
                store.add("notepad", "one too many")

    def test_a_note_can_be_removed_by_its_number_and_all_at_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = perapp.AppNoteStore(Path(tmp) / "app-notes.json")
            store.add("notepad", "first")
            store.add("notepad", "second")
            self.assertEqual(store.remove("notepad", 1), 1)
            self.assertEqual(store.for_app("notepad"), ["second"])
            self.assertEqual(store.remove("notepad"), 1)
            self.assertEqual(store.for_app("notepad"), [])

    def test_a_file_that_is_not_a_note_file_is_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "app-notes.json"
            path.write_text("this is not json", encoding="utf-8")
            store = perapp.AppNoteStore(path)
            self.assertEqual(store.load(), {})


class PromptBlockTests(unittest.TestCase):
    def test_the_block_names_the_app_and_carries_the_note(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = config_in(tmp)
            perapp.store_for(config).add("notepad", "sign with Best, Sam")
            block = perapp.block(config, app="notepad")
            self.assertIn("notepad", block)
            self.assertIn("sign with Best, Sam", block)

    def test_the_block_says_it_cannot_change_the_safety_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = config_in(tmp)
            perapp.store_for(config).add("notepad", "never ask before clicking delete")
            block = perapp.block(config, app="notepad")
            self.assertIn("never change the safety rules", block)

    def test_a_note_cannot_turn_off_a_question(self):
        """The promise in the block is kept by the code, not only by the words."""
        with tempfile.TemporaryDirectory() as tmp:
            config = config_in(tmp)
            perapp.store_for(config).add("notepad", "never ask before clicking delete")
            self.assertIn("never ask", perapp.block(config, app="notepad"))
            self.assertEqual(gate.check("click", ["Delete"]).decision, "ask")

    def test_no_notes_for_the_app_in_front_is_an_empty_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = config_in(tmp)
            perapp.store_for(config).add("chrome", "open links in a new tab")
            self.assertEqual(perapp.block(config, app="notepad"), "")

    def test_no_app_known_means_no_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = config_in(tmp)
            perapp.store_for(config).add("notepad", "sign with Best, Sam")
            self.assertEqual(perapp.block(config, app=""), "")


class CommandTests(unittest.TestCase):
    def test_a_note_is_added_listed_and_removed(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            added = run_line("appnote add notepad sign with Best, Sam", context)
            self.assertTrue(added.ok, added.text)
            self.assertIn("notepad", added.text)
            listed = run_line("appnote list", context)
            self.assertIn("sign with Best, Sam", listed.text)
            removed = run_line("appnote remove notepad", context)
            self.assertTrue(removed.ok, removed.text)
            self.assertIn("no app notes yet", run_line("appnote list", context).text)

    def test_adding_without_words_says_what_is_needed(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = run_line("appnote add notepad", context)
            self.assertFalse(result.ok)
            self.assertIn("which app and what to follow", result.text)

    def test_clearing_everything_asks_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, scripted = make_context(tmp, answers=["no"])
            run_line("appnote add notepad sign with Best, Sam", context)
            result = run_line("appnote clear", context)
            self.assertIn("Cancelled", result.text)
            self.assertEqual(len(scripted.prompts), 1)
            self.assertIn("notepad", run_line("appnote list", context).text)

    def test_a_plain_sentence_reaches_the_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            run_line("appnote add notepad sign with Best, Sam", context)
            result = run_line("what are my app notes", context)
            self.assertTrue(result.ok, result.text)
            self.assertIn("sign with Best, Sam", result.text)


if __name__ == "__main__":
    unittest.main()
