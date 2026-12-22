"""Every command answers, and nothing dangerous happens by default."""
import importlib.util
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from assistant.cli import dispatch
from assistant.commands.files_cmd import _protected
from assistant.registry import registry
from assistant.result import Result
from tests.helpers import SHIPPED_COMMANDS, make_context


def fake_send2trash():
    """A stand-in for the send2trash package, plus the list of calls it got."""
    module = types.ModuleType("send2trash")
    calls = []

    def send2trash(path):
        calls.append(path)

    module.send2trash = send2trash
    return module, calls


def send2trash_present(name):
    """Pretend send2trash is installed, without touching anything else."""
    import importlib.util

    if name == "send2trash":
        return True
    return importlib.util.find_spec(name) is not None


class EveryCommandAnswersTests(unittest.TestCase):
    def test_no_command_crashes_or_stays_silent(self):
        for command in registry.all():
            with tempfile.TemporaryDirectory() as tmp:
                context, _output, _scripted = make_context(tmp)
                result = dispatch(command.name, [], context)
            self.assertIsInstance(result, Result, command.name)
            self.assertTrue(result.text.strip(), command.name + " answered with nothing")

    def test_every_command_has_help_text(self):
        for command in registry.all():
            self.assertTrue(command.summary.strip(), command.name)
            self.assertTrue(command.usage.strip(), command.name)
            self.assertTrue(
                command.usage.lower().startswith(command.name),
                command.name + " usage should start with the command name",
            )

    def test_no_two_commands_share_a_name(self):
        names = registry.names()
        self.assertEqual(len(names), len(set(names)))

    def test_help_lists_every_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            text = dispatch("help", [], context).text
        for name in registry.names():
            self.assertIn(name, text)

    def test_help_all_shows_usage_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            text = dispatch("help", ["all"], context).text
        for command in registry.all():
            self.assertIn(command.usage, text)

    def test_help_for_one_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            text = dispatch("help", ["battery"], context).text
        self.assertIn("Usage:", text)
        self.assertIn("battery", text.lower())

    def test_help_for_a_typo_suggests_the_real_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("help", ["battry"], context)
        self.assertFalse(result.ok)
        self.assertIn("battery", result.text)


class SettingsCommandTests(unittest.TestCase):
    def test_settings_are_listed(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            text = dispatch("settings", [], context).text
        self.assertIn("allow_file_delete", text)
        self.assertIn("speech_rate", text)

    def test_settings_can_be_changed_and_saved(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("settings", ["set", "speech_rate", "2"], context)
            self.assertTrue(result.ok)
            self.assertEqual(context.config.get("speech_rate"), 2)
            self.assertTrue(Path(context.config.path).exists())

    def test_bad_value_is_refused_and_nothing_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("settings", ["set", "speech_rate", "99"], context)
            self.assertFalse(result.ok)
            self.assertEqual(context.config.get("speech_rate"), 0)

    def test_unknown_setting_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("settings", ["set", "made_up", "1"], context)
        self.assertFalse(result.ok)
        self.assertIn("no setting", result.text)


class DeleteSafetyTests(unittest.TestCase):
    def test_delete_is_off_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "note.txt"
            target.write_text("hello", encoding="utf-8")
            context, _output, _scripted = make_context(tmp)
            result = dispatch("delete", [str(target)], context)
            self.assertFalse(result.ok)
            self.assertIn("turned off", result.text)
            self.assertTrue(target.exists())

    def test_delete_cancelled_keeps_the_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "note.txt"
            target.write_text("hello", encoding="utf-8")
            context, _output, _scripted = make_context(tmp, answers=["no"])
            context.config.set("allow_file_delete", True)
            module, calls = fake_send2trash()
            with mock.patch.dict(sys.modules, {"send2trash": module}), mock.patch(
                "assistant.winutil.have_module", side_effect=send2trash_present
            ):
                result = dispatch("delete", [str(target)], context)
            self.assertIn("Cancelled", result.text)
            self.assertEqual(calls, [])
            self.assertTrue(target.exists())

    def test_delete_needs_the_exact_word(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "note.txt"
            target.write_text("hello", encoding="utf-8")
            context, _output, _scripted = make_context(tmp, answers=["yes"])
            context.config.set("allow_file_delete", True)
            module, calls = fake_send2trash()
            with mock.patch.dict(sys.modules, {"send2trash": module}), mock.patch(
                "assistant.winutil.have_module", side_effect=send2trash_present
            ):
                result = dispatch("delete", [str(target)], context)
            self.assertIn("Cancelled", result.text)
            self.assertEqual(calls, [])

    def test_delete_works_when_enabled_and_confirmed(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "note.txt"
            target.write_text("hello", encoding="utf-8")
            context, _output, _scripted = make_context(tmp, answers=["DELETE"])
            context.config.set("allow_file_delete", True)
            module, calls = fake_send2trash()
            with mock.patch.dict(sys.modules, {"send2trash": module}), mock.patch(
                "assistant.winutil.have_module", side_effect=send2trash_present
            ):
                result = dispatch("delete", [str(target)], context)
            self.assertTrue(result.ok, result.text)
            self.assertEqual(calls, [str(target)])

    def test_delete_refuses_a_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("allow_file_delete", True)
            result = dispatch("delete", [tmp], context)
        self.assertFalse(result.ok)
        self.assertIn("folder", result.text)

    def test_delete_refuses_a_missing_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("allow_file_delete", True)
            result = dispatch("delete", [str(Path(tmp) / "nope.txt")], context)
        self.assertFalse(result.ok)
        self.assertIn("does not exist", result.text)

    @unittest.skipIf(importlib.util.find_spec("send2trash") is not None, "send2trash is installed here")
    def test_delete_says_what_to_install_when_the_package_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "note.txt"
            target.write_text("hello", encoding="utf-8")
            context, _output, _scripted = make_context(tmp, answers=["DELETE"])
            context.config.set("allow_file_delete", True)
            result = dispatch("delete", [str(target)], context)
            self.assertFalse(result.ok)
            self.assertIn("send2trash", result.text)
            self.assertTrue(target.exists())

    def test_protected_paths(self):
        self.assertIsNotNone(_protected(Path("/")))
        self.assertIsNotNone(_protected(Path("C:/Windows/System32/kernel32.dll")))
        self.assertIsNotNone(_protected(Path("C:/Program Files/App/app.exe")))
        self.assertIsNone(_protected(Path("C:/Users/Me/Downloads/old.txt")))


class PowerSafetyTests(unittest.TestCase):
    def test_power_commands_are_off_by_default(self):
        for name in ("shutdown", "restart", "lock"):
            with tempfile.TemporaryDirectory() as tmp:
                context, _output, _scripted = make_context(tmp)
                result = dispatch(name, [], context)
            self.assertFalse(result.ok, name)
            self.assertIn("turned off", result.text, name)

    def test_power_needs_the_typed_word(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=[""])
            context.config.set("allow_power_actions", True)
            with mock.patch("assistant.winutil.is_windows", return_value=True), mock.patch(
                "assistant.winutil.start_process", return_value=(True, "Started")
            ) as started:
                result = dispatch("shutdown", [], context)
            self.assertIn("Cancelled", result.text)
            self.assertFalse(started.called)

    def test_shutdown_runs_when_allowed_and_confirmed(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["SHUTDOWN"])
            context.config.set("allow_power_actions", True)
            with mock.patch("assistant.winutil.is_windows", return_value=True), mock.patch(
                "assistant.winutil.start_process", return_value=(True, "Started")
            ) as started:
                result = dispatch("shutdown", [], context)
            self.assertTrue(result.ok, result.text)
            started.assert_called_once_with(["shutdown", "/s", "/t", "0"])

    def test_power_says_it_needs_windows(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("allow_power_actions", True)
            with mock.patch("assistant.winutil.is_windows", return_value=False):
                result = dispatch("restart", [], context)
        self.assertFalse(result.ok)
        self.assertIn("Windows", result.text)


class VoiceCommandTests(unittest.TestCase):
    def test_bolo_repeats_the_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("bolo", ["this", "is", "a", "test"], context)
        self.assertTrue(result.ok)
        self.assertEqual(result.text, "this is a test")

    def test_bolo_explains_when_the_voice_is_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, speech=False)
            result = dispatch("bolo", ["hello"], context)
        self.assertFalse(result.ok)
        self.assertIn("voice is off", result.text)

    def test_type_is_off_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("type", ["hello"], context)
        self.assertFalse(result.ok)
        self.assertIn("turned off", result.text)

    def test_mic_points_at_listen_where_the_engine_is_there(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch("assistant.hearing.can_listen", return_value=True):
                result = dispatch("mic", [], context)
        self.assertIn("Type listen to start", result.text)
        self.assertIn("Nothing listens until you do", result.text)

    def test_mic_says_plainly_where_the_engine_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch("assistant.hearing.can_listen", return_value=False):
                result = dispatch("mic", [], context)
        self.assertFalse(result.ok)
        self.assertIn("Nothing is listening", result.text)
        self.assertIn("hearing engine", result.text)

    def test_update_says_nothing_happens_without_a_yes(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("update", [], context)
        self.assertTrue(result.ok)
        self.assertIn("until you say yes", result.text)


class TimerCommandTests(unittest.TestCase):
    def test_timer_starts_and_reports(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("timer", ["5", "tea"], context)
            self.assertTrue(result.ok, result.text)
            self.assertIn("5 minutes", result.text)
            self.assertEqual(len(context.timers.active()), 1)
            context.timers.cancel_all()

    def test_timer_refuses_rubbish(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("timer", ["soon"], context)
        self.assertFalse(result.ok)
        self.assertEqual(context.timers.active(), [])

    def test_timer_refuses_more_than_a_day(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("timer", ["48h"], context)
        self.assertFalse(result.ok)

    def test_timers_lists_nothing_when_idle(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("timers", [], context)
        self.assertIn("No timers", result.text)


class NotesCommandTests(unittest.TestCase):
    def test_add_list_and_delete(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["yes"])
            dispatch("note", ["add", "buy", "milk"], context)
            listing = dispatch("note", ["list"], context).text
            self.assertIn("buy milk", listing)
            result = dispatch("note", ["delete", "1"], context)
            self.assertIn("deleted", result.text)
            self.assertIn("no notes", dispatch("note", ["list"], context).text.lower())

    def test_note_delete_can_be_cancelled(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=["no"])
            dispatch("note", ["add", "keep me"], context)
            dispatch("note", ["delete", "1"], context)
            self.assertIn("keep me", dispatch("note", ["list"], context).text)

    def test_empty_note_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("note", ["add"], context)
        self.assertFalse(result.ok)


if __name__ == "__main__":
    unittest.main()

class DocumentationTests(unittest.TestCase):
    """The README and the command list must not drift away from the code."""

    def setUp(self):
        self.root = Path(__file__).resolve().parent.parent

    def test_readme_lists_every_command_with_its_usage(self):
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        for command in SHIPPED_COMMANDS:
            self.assertIn("`" + command.usage + "`", readme, command.name)

    def test_commands_doc_matches_the_registry(self):
        doc = (self.root / "docs" / "COMMANDS.md").read_text(encoding="utf-8")
        self.assertIn("Total: " + str(len(SHIPPED_COMMANDS)) + " commands.", doc)
        for command in SHIPPED_COMMANDS:
            self.assertIn("`" + command.usage + "`", doc, command.name)

    def test_manifest_lists_the_main_files(self):
        manifest = (self.root / "MANIFEST.md").read_text(encoding="utf-8")
        for name in ("main.py", "README.md", "LICENSE", "assistant/cli.py", "tests/test_cli.py"):
            self.assertIn(name, manifest)

class PretendWindowsTests(unittest.TestCase):
    """On a machine that claims to be Windows but has no PowerShell, every
    command must still answer in words instead of raising."""

    def test_every_command_answers_when_windows_is_claimed(self):
        for command in SHIPPED_COMMANDS:
            with tempfile.TemporaryDirectory() as tmp:
                context, _output, _scripted = make_context(tmp, answers=["", ""])
                with mock.patch("assistant.winutil.is_windows", return_value=True):
                    with mock.patch("assistant.listening.available", return_value=False):
                        result = dispatch(command.name, [], context)
            self.assertIsInstance(result, Result, command.name)
            self.assertTrue(result.text.strip(), command.name + " answered with nothing")


class StopAndClearTests(unittest.TestCase):
    """F3 and F5 have typed commands now, and the words say what happened."""

    def test_stop_is_a_real_command_that_stops_the_voice(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch.object(context.speaker, "stop") as stop:
                result = dispatch("stop", [], context)
            stop.assert_called_once()
        self.assertTrue(result.ok)
        self.assertIn("Stopped speaking", result.text)

    def test_clear_is_a_real_command_that_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            result = dispatch("clear", [], context)
        self.assertTrue(result.ok)
        self.assertIn("Screen cleared", result.text)
        self.assertTrue(any(not line.strip() for line in output))

    def test_every_shortcut_word_is_a_command(self):
        from assistant import shortcuts
        from assistant.commands import load_all
        from assistant.registry import registry

        load_all()
        for key, entry in shortcuts.KEYS.items():
            command = entry[0] if isinstance(entry, tuple) else entry
            self.assertIsNotNone(registry.get(command), key + " points at " + str(command))


class HelpAndFeedbackTests(unittest.TestCase):
    """Help and feedback, the licence and the privacy policy, from inside the program."""

    def test_feedback_gives_the_address_and_the_issues_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            result = dispatch("feedback", [], context)
        self.assertTrue(result.ok)
        self.assertIn("ayushkumarsahu836@gmail.com", result.text)
        self.assertIn("issues/new", result.text)

    def test_the_licence_is_shown_from_the_file_when_it_is_there(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            result = dispatch("licence", [], context)
        self.assertTrue(result.ok)
        self.assertIn("MIT", "\n".join(output) + result.text)

    def test_the_privacy_policy_is_shown_or_pointed_at(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            result = dispatch("privacy", [], context)
        self.assertTrue(result.ok)
        self.assertIn("ayushkumarsahu836@gmail.com", "\n".join(output) + result.text)

    def test_the_aliases_work(self):
        from assistant.commands import load_all
        from assistant.registry import registry

        load_all()
        self.assertEqual(registry.get("license").name, "licence")
        self.assertEqual(registry.get("contact").name, "feedback")
        self.assertEqual(registry.get("privacypolicy").name, "privacy")


class PreviewTests(unittest.TestCase):
    def test_preview_speaks_a_sample_in_the_language_asked_for(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            with mock.patch.object(context.speaker, "say") as say:
                result = dispatch("preview", ["hindi"], context)
            spoken = " ".join(str(call.args[0]) for call in say.call_args_list)
            self.assertIn("नमस्ते", spoken)
        self.assertTrue(result.ok)
        self.assertTrue(any("Preview in hindi" in line for line in output))

    def test_preview_opens_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            with mock.patch("assistant.winutil.open_target") as opener:
                dispatch("preview", ["tamil"], context)
            opener.assert_not_called()


class EmbeddedDocumentsTests(unittest.TestCase):
    """The licence and the policy travel inside the program, not beside it."""

    def test_the_embedded_copies_match_the_files(self):
        import pathlib

        from assistant import documents

        root = pathlib.Path(__file__).resolve().parent.parent
        self.assertEqual(documents.LICENCE.strip(),
                         (root / "LICENSE").read_text(encoding="utf-8").strip())
        self.assertEqual(documents.PRIVACY.strip(),
                         (root / "PRIVACY.md").read_text(encoding="utf-8").strip())

    def test_feedback_opens_the_issues_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            with mock.patch("assistant.winutil.open_target",
                            return_value=(True, "Opening it")) as opener:
                dispatch("feedback", [], context)
            opener.assert_called_once()
        self.assertTrue(any("issues/new" in line for line in output))
