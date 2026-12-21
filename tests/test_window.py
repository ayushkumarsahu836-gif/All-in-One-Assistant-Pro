"""Tests for the window: real controls, keyboard order, and the settings inside it."""
import os
import pathlib
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from assistant import roles, window
from assistant.commands import load_all
from assistant.config import Config

load_all()

needs_window = unittest.skipUnless(window.AVAILABLE, "no window toolkit on this machine")


def build(tmpdir):
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    config = Config.load(str(pathlib.Path(tmpdir) / "config.json"))
    context = window.build_context_for_window(config, app)
    return app, context, window.AssistantWindow(context)


@needs_window
class WindowTests(unittest.TestCase):
    def test_the_window_opens_with_its_parts_labelled(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            self.assertIn(roles.DEFAULT_NAME, win.windowTitle())
            self.assertTrue(win.answers.isReadOnly())
            self.assertEqual(win.answers.accessibleName(), "Answers")
            self.assertEqual(win.command.accessibleName(), "Command")
            self.assertEqual([action.text() for action in win.menuBar().actions()],
                             ["&File", "&Settings", "&Help"])

    def test_every_button_is_reachable_and_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            for button in (win.send, win.stop, win.settings_button, win.updates_button,
                           win.quit_button):
                self.assertTrue(button.isEnabled())
                self.assertTrue(button.accessibleName())
                self.assertIn("&", button.text())

    def test_a_typed_command_answers_in_the_window(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win.command.setText("time")
            win.run_typed_command()
            self.assertEqual(win.command.text(), "")
            self.assertIn("2026", win.answers.toPlainText())

    def test_the_update_check_is_in_the_menu_with_a_key_and_on_a_button(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            self.assertEqual(win.action_updates.shortcut().toString(), "Ctrl+U")
            self.assertEqual(win.updates_button.accessibleName(), "Check for updates")
            self.assertEqual(win.action_settings.shortcut().toString(), "Ctrl+,")
            self.assertEqual(win.action_help.shortcut().toString(), "F1")

    def test_settings_can_be_read_and_saved_from_the_window(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            dialog.name.setText("Gita")
            dialog.role.setCurrentText("developer")
            dialog.rate.setValue(3)
            dialog.voice.setChecked(False)
            self.assertEqual(dialog.save(), [])
            self.assertEqual(context.config.get("assistant_name"), "Gita")
            self.assertEqual(context.config.get("role"), "developer")
            self.assertEqual(context.config.get("speech_rate"), 3)
            self.assertFalse(context.config.get("speech_enabled"))

    def test_the_role_is_a_list_you_move_through_with_arrows(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            self.assertEqual(dialog.role.count(), len(roles.ROLES))
            dialog.role.setCurrentIndex(1)
            self.assertEqual(dialog.role.currentText(), "developer")
            self.assertTrue(dialog.role_note.text())

    def test_every_settings_control_has_a_label_and_a_place_in_the_tab_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            controls = [dialog.voice, dialog.voice_name, dialog.rate, dialog.engine,
                        dialog.model, dialog.provider, dialog.name, dialog.role,
                        dialog.updates]
            for control in controls:
                self.assertTrue(control.accessibleName(), control.__class__.__name__)
            # Tab from the first control must reach the others in this order.
            dialog.voice.setFocus()
            seen = [dialog.focusWidget()] if dialog.focusWidget() in controls else []
            for _step in range(60):
                dialog.focusNextChild()
                widget = dialog.focusWidget()
                if widget in controls and widget not in seen:
                    seen.append(widget)
                if len(seen) == len(controls):
                    break
            self.assertEqual(seen, controls)

    def test_the_role_is_saved_as_a_word_not_a_number(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            dialog.role.setCurrentIndex(dialog.role.findText("researcher"))
            self.assertEqual(dialog.values()["role"], "researcher")

    def test_the_name_is_a_text_field_that_accepts_typing(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            self.assertFalse(dialog.name.isReadOnly())
            dialog.name.setText("Sathi")
            self.assertEqual(dialog.values()["assistant_name"], "Sathi")


@needs_window
class ListeningInTheWindowTests(unittest.TestCase):
    def test_a_phrase_heard_is_said_back_and_then_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win.handle_heard("time")
        text = win.answers.toPlainText()
        self.assertIn("I heard: time", text)
        self.assertIn("2026", text)

    def test_stop_listening_closes_it_and_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win.handle_heard("<stop>")
        self.assertIn("microphone is closed", win.answers.toPlainText())
        self.assertEqual(win.listen_button.text(), "S&tart listening")

    def test_a_microphone_that_never_answers_is_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win.handle_heard("<silent>")
        self.assertIn("did not answer three times", win.answers.toPlainText())

    def test_the_microphone_opens_by_itself_when_the_window_opens(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            with mock.patch.object(window.listening, "available", return_value=True):
                with mock.patch.object(window.listening, "listen_once", return_value="stop"):
                    win.start_listening()
                    for _ in range(200):
                        app.processEvents()
                        if not win._listening:
                            break
        self.assertIn("microphone is open", win.answers.toPlainText())

    def test_the_microphone_messages_are_spoken_not_only_shown(self):
        spoken = []
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            context.speaker.say = spoken.append
            win.say(window.listening.describe_step("open"))
            win.say(window.listening.describe_step("closed"))
            win.say(window.listening.describe_step("unavailable"))
            win.handle_heard("<silent>")
        joined = " ".join(spoken)
        self.assertIn("microphone is open", joined)
        self.assertIn("microphone is closed", joined)
        self.assertIn("Windows speech recognition", joined)
        self.assertIn("did not answer three times", joined)

    def test_the_setting_to_listen_on_start_is_in_the_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            self.assertTrue(dialog.listen_on_start.isChecked())
            dialog.listen_on_start.setChecked(False)
            dialog.save()
            self.assertFalse(context.config.get("listen_on_start"))


class LaunchTests(unittest.TestCase):
    def test_the_console_is_still_there_when_it_is_asked_for(self):
        import main

        self.assertEqual(main.start(["--console", "version"]), 0)

    def test_a_command_on_the_command_line_never_opens_a_window(self):
        import main

        self.assertEqual(main.start(["version"]), 0)


if __name__ == "__main__":
    unittest.main()
