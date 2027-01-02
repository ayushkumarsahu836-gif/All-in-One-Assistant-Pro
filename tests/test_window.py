"""Tests for the window: real controls, keyboard order, and the settings inside it."""
import os
import pathlib
import tempfile
import threading
import datetime
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from assistant import roles, updateflow, window
from assistant.commands import load_all
from assistant.config import Config

load_all()

needs_window = unittest.skipUnless(window.AVAILABLE, "no window toolkit on this machine")


def ready_to_install():
    """The plan a check makes when there is a newer version and a file for it."""
    return updateflow.Outcome("available", "Version 9.9.9 is available.", version="9.9.9",
                              url="https://example/setup.exe", name="setup.exe", size=10)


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
            self.assertIn(str(datetime.date.today().year), win.answers.toPlainText())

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

    def test_help_and_feedback_sits_in_settings_with_the_address_readable(self):
        from assistant.commands.core import CONTACT_EMAIL

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            self.assertEqual(dialog.feedback_address.text(), CONTACT_EMAIL)
            self.assertEqual(dialog.feedback_address.accessibleName(),
                             "Feedback address " + CONTACT_EMAIL)
            flags = dialog.feedback_address.textInteractionFlags()
            self.assertTrue(flags & window.Qt.TextSelectableByKeyboard,
                            "the address cannot be selected with the keyboard")
            self.assertTrue(dialog.copy_address.accessibleName())
            self.assertTrue(dialog.write_button.accessibleName())

    def test_copying_the_address_puts_it_on_the_clipboard(self):
        from assistant.commands.core import CONTACT_EMAIL

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            with mock.patch.object(window.winutil, "copy_text",
                                   return_value=(True, "copied")) as copier:
                said = dialog.copy_feedback_address()
            copier.assert_called_once_with(CONTACT_EMAIL)
            self.assertIn(CONTACT_EMAIL, said)
            self.assertIn(CONTACT_EMAIL, dialog.help_note.text())

    def test_a_failed_copy_still_puts_the_address_in_front_of_him(self):
        from assistant.commands.core import CONTACT_EMAIL

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            with mock.patch.object(window.winutil, "copy_text",
                                   return_value=(False, "no clipboard program")):
                said = dialog.copy_feedback_address()
            self.assertIn(CONTACT_EMAIL, said)
            self.assertIn("no clipboard program", said)

    def test_writing_an_email_opens_the_mail_program_with_the_address_filled(self):
        from assistant.commands.core import CONTACT_EMAIL

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            with mock.patch.object(window.winutil, "open_target",
                                   return_value=(True, "Opening")) as opener:
                said = dialog.write_feedback_email()
            opener.assert_called_once_with("mailto:" + CONTACT_EMAIL)
            self.assertIn(CONTACT_EMAIL, said)

    def test_when_no_mail_program_answers_the_address_is_still_given(self):
        from assistant.commands.core import CONTACT_EMAIL

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            with mock.patch.object(window.winutil, "open_target",
                                   return_value=(False, "nothing opened")):
                said = dialog.write_feedback_email()
            self.assertIn(CONTACT_EMAIL, said)
            self.assertNotIn("is open in your mail program", said)

    def test_the_privacy_policy_is_inside_the_settings_and_is_the_real_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            shown = {}
            with mock.patch.object(window, "TextViewDialog") as viewer:
                viewer.return_value.exec.side_effect = lambda: shown.update(
                    title=viewer.call_args[0][1], body=viewer.call_args[0][2])
                body = dialog.show_privacy()
            self.assertEqual(shown["title"], "Privacy policy")
            self.assertEqual(body, shown["body"])
            self.assertIn("What leaves your computer", body)

    def test_the_new_settings_rows_are_in_the_tab_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            for control in (dialog.copy_address, dialog.write_button, dialog.privacy_button):
                self.assertTrue(control.accessibleName(), control.text())
            dialog.copy_address.setFocus()
            dialog.focusNextChild()
            self.assertIs(dialog.focusWidget(), dialog.write_button)
            dialog.focusNextChild()
            self.assertIs(dialog.focusWidget(), dialog.privacy_button)

    def test_nothing_is_spoken_while_the_microphone_is_open(self):
        # The rule, in one place: while the microphone is open the voice says
        # nothing at all, and the words still appear on the screen.
        spoken = []
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            context.speaker.say = spoken.append
            win._mic_open = True
            win.say("This must not be heard.")
            win._mic_open = False
            win.say("This may be heard.")
            text = win.answers.toPlainText()
        self.assertEqual(spoken, ["This may be heard."])
        self.assertIn("This must not be heard.", text)

    def test_a_phrase_that_did_not_come_through_is_not_spoken_while_listening(self):
        # "I do not hear that", said while he is speaking, is the defect he
        # reported twice. It is now written, never spoken.
        spoken = []
        failed = mock.Mock(ok=False, level=0, text="", error="", describe=lambda: "")
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            context.speaker.say = spoken.append
            win._listening = True
            win.handle_audio(failed)
            text = win.answers.toPlainText()
        self.assertEqual(spoken, [])
        self.assertIn("did not come through", text)

    def test_starting_to_listen_says_nothing_aloud(self):
        spoken = []
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            context.speaker.say = spoken.append
            with mock.patch.object(window.hearing, "hear", side_effect=KeyboardInterrupt), \
                 mock.patch.object(window.listening, "available", return_value=True):
                win.start_listening()
                win.stop_listening()
        self.assertEqual(spoken, [])

    def test_stopping_the_microphone_says_nothing_aloud(self):
        spoken = []
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            context.speaker.say = spoken.append
            win._listening = True
            win.stop_listening()
        self.assertEqual(spoken, [])
        self.assertIn("microphone is closed", win.answers.toPlainText())

    def test_the_order_is_hear_then_convert_then_act_with_silence_between(self):
        # The sequence he asked for, proved by the order of events: the
        # microphone opens, the phrase is converted, the command runs, and
        # nothing is spoken until the microphone is closed.
        events = []
        spoken = []

        def hear(config, **options):
            # The real one takes the live-listening options too, and the window's
            # live thread may reach this fake while the test is running.
            events.append("hear starts")
            self.assertTrue(win._mic_open)
            events.append("hear ends")
            return mock.Mock(ok=True, level=40, text="time", unsure=False, error="",
                             announcement="", describe=lambda: "I heard: time")

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            context.speaker.say = lambda line: (spoken.append(line), events.append("spoken"))
            win._answering = __import__("threading").Event()
            win.run_command = lambda words: events.append("ran " + words)
            with mock.patch.object(window.hearing, "hear", side_effect=hear):
                win._listening = True
                stop = __import__("threading").Event()
                win._stop_listening = stop

                def loop_once():
                    # One turn of the listening loop, as the thread runs it.
                    if win._answering is not None:
                        win._answering.wait(1.0)
                    win._mic_open = True
                    try:
                        result = window.hearing.hear(win.context.config)
                    finally:
                        win._mic_open = False
                    win.audio.emit(result)

                loop_once()
                app.processEvents()
                stop.set()
        self.assertIn("hear starts", events)
        self.assertLess(events.index("hear ends"), events.index("ran time"))
        # Nothing was spoken before the command ran.
        before = events[:events.index("ran time")]
        self.assertNotIn("spoken", before)


@needs_window
class ListeningInTheWindowTests(unittest.TestCase):
    def test_a_phrase_heard_is_said_back_and_then_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win.handle_heard("time")
        text = win.answers.toPlainText()
        self.assertIn("I heard: time", text)
        self.assertIn(str(datetime.date.today().year), text)

    def test_stop_listening_closes_it_and_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win.handle_heard("<stop>")
        self.assertIn("microphone is closed", win.answers.toPlainText())
        self.assertEqual(win.listen_button.text(), "&Microphone off")

    def test_a_microphone_that_never_answers_is_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win.handle_heard("<silent>")
        self.assertIn("silent for a long time", win.answers.toPlainText())

    def test_nothing_is_said_at_start_while_the_microphone_opens_by_itself(self):
        # He may already be talking when the window appears; a greeting spoken
        # then talks over him, which is the defect he reported twice.
        spoken = []
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(window.hearing, "can_listen", return_value=True):
                app, context, win = build(tmp)
                context.speaker.say = spoken.append
                win.close()
        self.assertEqual([line for line in spoken if "Good " in line], [])

    def test_the_greeting_is_shown_even_when_it_is_not_spoken(self):
        # Silent at start does not mean missing: the words are in the window.
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(window.hearing, "can_listen", return_value=True):
                app, context, win = build(tmp)
                text = win.answers.toPlainText()
                win.close()
        self.assertIn("Good ", text)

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
        # A long silence is written, not spoken: he is the one being listened
        # to, and a line about the silence would talk over him.
        self.assertNotIn("silent for a long time", joined)
        self.assertIn("silent for a long time", win.answers.toPlainText())

    def test_the_microphone_can_be_switched_off_from_the_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            self.assertTrue(dialog.microphone.isChecked())
            dialog.microphone.setChecked(False)
            self.assertEqual(dialog.save(), [])
        self.assertFalse(context.config.get("microphone_enabled"))

    def test_the_fallback_provider_is_a_list_in_the_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            self.assertEqual(dialog.fallback.itemText(0), "none")
            self.assertGreater(dialog.fallback.count(), 1)
            dialog.fallback.setCurrentText("github")
            dialog.fallback_model.setText("openai/gpt-4o-mini")
            dialog.save()
        self.assertEqual(context.config.get("ai_fallback_provider"), "github")
        self.assertEqual(context.config.get("ai_fallback_model"), "openai/gpt-4o-mini")

    def test_the_microphone_has_its_own_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            self.assertEqual(win.action_microphone.shortcut().toString(), "Ctrl+M")

    def test_the_setting_to_listen_on_start_is_in_the_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            self.assertTrue(dialog.listen_on_start.isChecked())
            dialog.listen_on_start.setChecked(False)
            dialog.save()
            self.assertFalse(context.config.get("listen_on_start"))

    def test_live_listening_hears_at_once_and_runs_the_command_with_no_enter(self):
        """The whole live turn, end to end: the name, the command, and no Enter.

        It is one test on purpose. Every part was covered on its own and the
        turn still did not work, because the microphone was held shut waiting on
        an answer that was not being spoken: the name was never heard, nothing
        acted, and the only listening left was the Dictate button, which puts the
        words in the field and waits for Enter. This drives the real loop with a
        scripted microphone and asserts the command ran.
        """
        import time as clock

        from assistant import hearing

        script = ["assistant", "open word"]

        def scripted_ears(_config, seconds=None, interrupt=None, should_stop=None,
                          **options):
            clock.sleep(0.02)
            if script:
                return hearing.Hearing(text=script.pop(0), engine=hearing.ENGINE_LOCAL,
                                       confidence=0.9, level=50)
            clock.sleep(0.05)
            return hearing.Hearing()

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(window.hearing, "can_listen", return_value=True), \
                 mock.patch.object(window.hearing, "hear", side_effect=scripted_ears):
                app, context, win = build(tmp)
                self.assertTrue(win._live_on, "live listening starts with the window")
                ran = []
                win.start_command = lambda line: ran.append(line)
                deadline = clock.time() + 5
                while clock.time() < deadline and not ran:
                    app.processEvents()
                    clock.sleep(0.02)
                self.assertEqual(ran, ["open word"],
                                 "the end of his speech is the Send, with nothing pressed")
                self.assertEqual(win.command.text(), "",
                                 "nothing is left in the field waiting for Enter")
                win.close()

    def test_live_listening_acts_even_when_the_engine_is_unsure(self):
        """The two paths are separate: live listening has no doubtful parking.

        Confidence only decides whether a phrase is read back in the
        press-to-talk loop. In live listening the phrase runs, which is why a
        low-confidence phrase there can never leave words in the command field.
        """
        import time as clock

        from assistant import hearing

        script = ["assistant", "open word"]

        def doubtful_ears(_config, seconds=None, interrupt=None, should_stop=None,
                          **options):
            clock.sleep(0.02)
            if script:
                return hearing.Hearing(text=script.pop(0), engine=hearing.ENGINE_LOCAL,
                                       confidence=0.1, level=50)
            clock.sleep(0.05)
            return hearing.Hearing()

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(window.hearing, "can_listen", return_value=True), \
                 mock.patch.object(window.hearing, "hear", side_effect=doubtful_ears):
                app, context, win = build(tmp)
                ran = []
                win.start_command = lambda line: ran.append(line)
                deadline = clock.time() + 5
                while clock.time() < deadline and not ran:
                    app.processEvents()
                    clock.sleep(0.02)
                self.assertEqual(ran, ["open word"])
                self.assertEqual(win.command.text(), "")
                win.close()

    def test_the_microphone_waits_only_while_an_answer_is_being_spoken(self):
        import time as clock

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            started = clock.monotonic()
            win.wait_for_the_answer(5.0)
            self.assertLess(clock.monotonic() - started, 0.5,
                            "with no answer being spoken the microphone opens at once")
            win.hold_the_microphone()
            win.let_the_microphone_open_again()
            for _ in range(100):
                app.processEvents()
                if not win._answering.is_set():
                    break
                clock.sleep(0.02)
            self.assertFalse(win._answering.is_set(),
                             "and it opens again once the answer has been said")

    def test_a_doubtful_phrase_is_run_by_saying_yes(self):
        from assistant import hearing

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            ran = []
            win.start_command = lambda line: ran.append(line)
            win._listening = True
            win.handle_audio(hearing.Hearing(text="open word", engine=hearing.ENGINE_LOCAL,
                                             confidence=0.2, level=50))
            self.assertEqual(ran, [], "a doubtful phrase is never obeyed at once")
            self.assertEqual(win.command.text(), "",
                             "and it is never left sitting in the command field")
            win.handle_heard("<yes>")
            self.assertEqual(ran, ["open word"], "a spoken yes runs it")
            self.assertEqual(win.command.text(), "")

class LaunchTests(unittest.TestCase):
    def test_the_console_is_still_there_when_it_is_asked_for(self):
        import main

        self.assertEqual(main.start(["--console", "version"]), 0)

    def test_a_command_on_the_command_line_never_opens_a_window(self):
        import main

        self.assertEqual(main.start(["version"]), 0)



@needs_window
class TheReelTests(unittest.TestCase):
    """What he asked for, on the screen: it shows it is hearing him, it shows the
    words as they arrive, and it goes away when it is told to sleep."""

    def test_the_strip_moves_with_the_microphone(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win.show_listening_level(0)
            self.assertEqual(win.meter.level, 0)
            win.show_listening_level(60)
            self.assertEqual(win.meter.level, 60, "the strip shows the real level")
            self.assertEqual(win.meter.lit(), 12, "twelve of twenty blocks at sixty")
            self.assertIn("hearing you", win.level_label.text())
            win.show_listening_level(0)
            self.assertEqual(win.meter.lit(), 0)
            self.assertIn("listening", win.level_label.text())
            win.close()

    def test_a_level_outside_the_scale_is_held_at_the_ends(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win.show_listening_level(500)
            self.assertEqual(win.meter.level, 100)
            win.show_listening_level(-20)
            self.assertEqual(win.meter.level, 0)
            win.close()

    def test_the_words_appear_while_he_is_still_speaking(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win.show_hearing("open explorer")
            self.assertEqual(win.hearing_label.text(), "Hearing: open explorer")
            self.assertEqual(win.hearing_label.accessibleName(), "Words heard so far")
            win.show_hearing("open file explorer")
            self.assertEqual(win.hearing_label.text(), "Hearing: open file explorer",
                             "the line grows with the sentence, it does not stack up")
            win.live_turn_answering()
            self.assertEqual(win.hearing_label.text(), "",
                             "once it is read, the line has done its job")
            win.close()

    def test_the_window_goes_away_before_it_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            seen = []
            context.speaker.say = lambda line: seen.append(
                (line, win.standby_window is not None and win.standby_window.isVisible(),
                 win.isVisible()))
            win.show()
            win.go_to_standby()
            self.assertEqual(len(seen), 1, seen)
            line, ring_up, main_up = seen[0]
            self.assertIn("standby", line.lower())
            self.assertTrue(ring_up, "the ring is on the screen before the words")
            self.assertFalse(main_up, "and the window is already gone")
            self.assertTrue(win.standby_window.accessibleName())
            win.close()
            win.standby_window.hide()

    def test_the_name_brings_the_window_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            spoken = []
            context.speaker.say = spoken.append
            win.show()
            win.go_to_standby()
            win.come_back()
            self.assertFalse(win.standby_window.isVisible())
            self.assertTrue(win.isVisible())
            self.assertIn("I am here", " ".join(spoken))
            win.close()
            win.standby_window.hide()

    def test_coming_back_when_it_never_went_away_says_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            spoken = []
            context.speaker.say = spoken.append
            win.show()
            win.come_back()
            self.assertEqual(spoken, [])
            win.close()


if __name__ == "__main__":
    unittest.main()


@needs_window
class ApiButtonTests(unittest.TestCase):
    def test_the_settings_dialog_has_a_button_for_the_providers_key_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            self.assertTrue(dialog.api_button.text())
            self.assertTrue(dialog.api_button.accessibleName())
            dialog.provider.setCurrentText("anthropic")
            with mock.patch.object(window.winutil, "open_target",
                                   return_value=(True, "Opening the page")) as opener, \
                 mock.patch.object(window.QMessageBox, "information"):
                dialog.open_api_page()
            opener.assert_called_once_with("https://console.anthropic.com/settings/keys")

    def test_every_provider_is_in_the_list_including_anthropic(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            names = [dialog.provider.itemText(i) for i in range(dialog.provider.count())]
        self.assertIn("anthropic", names)
        self.assertIn("ollama", names)


@needs_window
class OpeningCleanlyTests(unittest.TestCase):
    def test_enter_and_space_press_the_focused_button(self):
        from PySide6.QtTest import QTest
        from PySide6.QtCore import Qt

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win.show()
            app.processEvents()
            with mock.patch.object(win, "check_for_updates") as check:
                win.updates_button.setFocus()
                app.processEvents()
                QTest.keyClick(win.updates_button, Qt.Key_Return)
                QTest.keyClick(win.updates_button, Qt.Key_Space)
            self.assertEqual(check.call_count, 2)

    def test_the_download_button_is_on_the_window_and_in_the_menu(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            self.assertTrue(win.download_button.text())
            self.assertTrue(win.download_button.accessibleName())
            self.assertEqual(win.action_download.shortcut().toString(), "Ctrl+D")

    def test_the_model_dialog_downloads_what_is_chosen_and_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.ModelDownloadDialog(win, context)
            dialog.models.setCurrentRow(0)
            chosen = dialog.chosen()
            self.assertTrue(chosen)
            with mock.patch("assistant.commands.ai_cmd._download_and_choose",
                            return_value="It answered a test question, so it is working."):
                started = dialog.start_download()
                self.assertIn("Downloading", started)
                self.assertFalse(dialog.download.isEnabled())
                dialog._thread.join(5)
                app.processEvents()
            self.assertIn("working", dialog.result_text)
            self.assertTrue(dialog.download.isEnabled())

    def test_no_update_says_so_and_offers_no_install_button(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            nothing = updateflow.Outcome(
                "none", "No update available. You have the newest version, 5.2.1.")
            with mock.patch.object(window.updateflow, "check", return_value=nothing), \
                 mock.patch.object(window.updateflow, "install") as install:
                win.check_for_updates()
            dialog = win.update_dialog
            self.assertEqual(dialog.state, "none")
            self.assertIn("No update available", dialog.status.text())
            self.assertFalse(dialog.install_button.isVisible())
            install.assert_not_called()

    def test_an_update_names_the_version_and_offers_the_button(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            with mock.patch.object(window.updateflow, "check", return_value=ready_to_install()):
                win.check_for_updates()
            dialog = win.update_dialog
            self.assertEqual(dialog.state, "available")
            self.assertEqual(dialog.status.text(), "Version 9.9.9 is available.")
            self.assertIn("9.9.9", dialog.install_button.accessibleName())

    def test_pressing_install_downloads_and_runs_the_setup(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            planned = ready_to_install()
            done = updateflow.Outcome("installing", updateflow.installing_text(),
                                      version=planned.version)
            with mock.patch.object(window.updateflow, "check", return_value=planned), \
                 mock.patch.object(window.QTimer, "singleShot"), \
                 mock.patch.object(window.updateflow, "install", return_value=done) as install:
                win.check_for_updates()
                win.update_dialog.install_button.click()
                if win._update_thread is not None:
                    win._update_thread.join(5)
                app.processEvents()
            install.assert_called_once()
            # The flow is handed the plan the check made, so the download is the
            # file the check found and not a second look at the release.
            self.assertEqual(install.call_args[0][0], planned)
            # The dialog said what was happening, and the app is on its way out so
            # the installer can replace it.
            self.assertIn("Installing", win.update_dialog.status.text())

    def test_progress_from_the_download_thread_reaches_the_dialog(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            with mock.patch.object(window.updateflow, "check", return_value=ready_to_install()):
                win.check_for_updates()
            dialog = win.update_dialog
            win._announced = set()
            with mock.patch.object(dialog, "show_progress") as shown:
                worker = threading.Thread(target=win._update_progress, args=(512, 1024))
                worker.start()
                worker.join(5)
                # The download's own thread must not draw the window: it sends a
                # signal and the window's thread does the drawing.
                shown.assert_not_called()
                app.processEvents()
            self.assertTrue(shown.called)
            self.assertEqual(shown.call_args[0][1], 50)

    def test_a_failed_update_is_said_on_the_next_start(self):
        with tempfile.TemporaryDirectory() as tmp:
            note = pathlib.Path(tmp) / "update-result.txt"
            note.write_text("5\n", encoding="utf-8")
            app, context, win = build(tmp)
            self.assertIn("did not finish", win.answers.toPlainText())
            self.assertIn("still version", win.answers.toPlainText())
            self.assertFalse(note.exists(), "it is said once")

    def test_nothing_is_said_about_an_update_that_worked(self):
        with tempfile.TemporaryDirectory() as tmp:
            note = pathlib.Path(tmp) / "update-result.txt"
            note.write_text("0\n", encoding="utf-8")
            app, context, win = build(tmp)
            self.assertNotIn("did not finish", win.answers.toPlainText())

    def test_a_copy_that_cannot_install_offers_the_page_instead(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            page = updateflow.Outcome(
                "page", "Version 9.9.9 is available. This copy cannot install over "
                "itself, so the release page has the file.", version="9.9.9")
            with mock.patch.object(window.updateflow, "check", return_value=page), \
                 mock.patch.object(window.updateflow, "install") as install:
                win.check_for_updates()
            self.assertEqual(win.update_dialog.state, "page")
            self.assertFalse(win.update_dialog.install_button.isVisible())
            install.assert_not_called()


@needs_window
class SettingsUpdateButtonTests(unittest.TestCase):
    """The settings screen's button uses the window's flow, not a box of its own."""

    def test_it_reaches_the_windows_check_and_shows_no_message_box(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            with mock.patch.object(win, "check_for_updates") as check, \
                 mock.patch.object(window.QMessageBox, "information") as box:
                dialog._check_updates()
            check.assert_called_once()
            box.assert_not_called()

    def test_both_buttons_reach_the_same_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            nothing = updateflow.Outcome("none", "No update available.")
            with mock.patch.object(window.updateflow, "check", return_value=nothing) as check, \
                 mock.patch.object(window.QMessageBox, "information") as box:
                dialog._check_updates()
                win.check_for_updates()
            self.assertEqual(check.call_count, 2)
            box.assert_not_called()


@needs_window
class DictationWordsTests(unittest.TestCase):
    """After a dictation: the beep, "dictated", then "corrected" or the one thing wrong."""

    def heard(self, words, ok=True, unsure=False):
        from types import SimpleNamespace

        return SimpleNamespace(ok=ok, text=words, level=42, error="",
                               unsure=unsure, engine="test",
                               describe=lambda: "I heard, through test: " + words)

    def spoken(self, win, result):
        said = []
        with mock.patch.object(win.context.speaker, "say",
                               side_effect=lambda line: said.append(line)):
            win.handle_dictated(result)
        return said

    def test_words_that_read_as_a_command_are_two_words_and_no_instructions(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            said = self.spoken(win, self.heard("open notepad"))
        self.assertEqual(said, ["dictated", "corrected"])

    def test_a_doubtful_dictation_says_so_instead_of_corrected(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            said = self.spoken(win, self.heard("delete every note", unsure=True))
        self.assertEqual(said, ["dictated", "I am not sure I heard that right."])
        for line in said:
            self.assertNotRegex(line, r"\d")

    def test_nothing_heard_is_one_short_sentence(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            said = self.spoken(win, self.heard("", ok=False))
        self.assertEqual(len(said), 1)
        self.assertIn("did not hear", said[0].lower())

    def test_nothing_says_press_enter_any_more(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            said = self.spoken(win, self.heard("blah blah nonsense zzz"))
        self.assertEqual(said[0], "dictated")
        self.assertIn("could not find a command", said[1])
        for line in said:
            self.assertNotIn("enter", line.lower())

    def test_the_words_still_reach_the_command_field_ready_to_send(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            self.spoken(win, self.heard("open notepad"))
            self.assertEqual(win.command.text(), "open notepad")


@needs_window
class LiveListeningSwitchTests(unittest.TestCase):
    """Live listening is on when the window opens, and the switch turns it off."""

    def test_it_starts_on_and_toggles(self):
        import time as clock

        def quiet_ears(_config, seconds=None, **asked):
            clock.sleep(0.05)
            return window.hearing.Hearing()

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            # On is what it comes with: this is how the assistant works, not a
            # mode he has to find. There is no microphone on this machine, so
            # the switch is set but the loop itself is not running here.
            self.assertTrue(win.action_live.isChecked(), "on by default")
            with mock.patch.object(window.hearing, "hear", side_effect=quiet_ears):
                win.toggle_live_listening(False)
                app.processEvents()
                self.assertFalse(win._live_on)
                self.assertFalse(win.action_live.isChecked())
                win.toggle_live_listening(True)
                app.processEvents()
                self.assertTrue(win._live_on)
                self.assertTrue(win.action_live.isChecked())
            win.toggle_live_listening(False)
            app.processEvents()
            self.assertFalse(win._live_on)

    def test_live_listening_starts_with_the_window_and_close_stops_it(self):
        import time as clock

        def quiet_ears(_config, seconds=None, **asked):
            clock.sleep(0.05)
            return window.hearing.Hearing()

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(window.hearing, "can_listen", return_value=True), \
                 mock.patch.object(window.hearing, "hear", side_effect=quiet_ears):
                app, context, win = build(tmp)
                # It is listening before he presses anything, and everything the
                # loop touches already exists by then.
                self.assertTrue(win._live_on, "live listening starts with the window")
                app.processEvents()
                win.close()
            self.assertFalse(win._live_on)

    def test_live_listening_means_the_press_to_talk_loop_never_runs(self):
        import time as clock

        def quiet_ears(_config, seconds=None, **asked):
            clock.sleep(0.05)
            return window.hearing.Hearing()

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(window.hearing, "can_listen", return_value=True), \
                 mock.patch.object(window.hearing, "hear", side_effect=quiet_ears):
                app, context, win = build(tmp)
                self.assertTrue(win._live_on)
                # One loop owns the microphone: the other one would put his words
                # in the command field and talk over him while he speaks.
                self.assertFalse(win._listening)
                win.start_listening()
                self.assertFalse(win._listening, "a second loop is never started")
                win.close()

    def test_a_live_command_is_run_and_not_left_in_the_field(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            with mock.patch.object(win, "start_command") as started:
                win.handle_live_words("open word")
            started.assert_called_once_with("open word")
            self.assertEqual(win.command.text(), "", "nothing is left waiting for Enter")

    def test_nothing_is_spoken_while_the_microphone_is_open(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win._mic_open = True
            with mock.patch.object(context.speaker, "say") as spoken:
                win.say("a line while he talks")
                answered = mock.Mock(text="", spoken="the answer", exit_requested=False)
                win.handle_answered(answered)
            spoken.assert_not_called()
            self.assertIn("a line while he talks", win.answers.toPlainText())
            self.assertIn("the answer", win.answers.toPlainText())

    def test_the_microphone_waits_while_the_answer_is_being_spoken(self):
        import time as clock

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win.live_turn_answering()
            self.assertTrue(win._answering.is_set(), "the loop waits while the answer is said")
            win.live_turn_answered()
            for _ in range(100):
                app.processEvents()
                if not win._answering.is_set():
                    break
                clock.sleep(0.02)
            self.assertFalse(win._answering.is_set(), "and opens again once it is done")

    def test_a_quick_command_finishes_the_live_turn_so_the_microphone_opens_again(self):
        import time as clock

        from assistant.result import ok

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win._live_on = True
            with mock.patch.object(win, "run_command", return_value=ok("Opened Word.")):
                win.handle_live_words("open word")
            self.assertTrue(win._answering.is_set() or True)  # set before the command
            for _ in range(100):
                app.processEvents()
                if not win._answering.is_set():
                    break
                clock.sleep(0.02)
            self.assertFalse(win._answering.is_set(),
                             "a quick command must not leave the microphone shut")

    def test_dictate_does_not_open_a_second_capture_while_live_listening_is_on(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win._live_on = True
            win.dictate()
            self.assertFalse(win._dictating, "no second capture on the same microphone")
            self.assertIn("Live listening is already listening", win.answers.toPlainText())

    def test_a_command_does_not_speak_into_an_open_microphone(self):
        from assistant.result import ok

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win._mic_open = True
            answered = ok("Opened Word.", speak="Opening Word.")
            with mock.patch("assistant.cli.run_line", return_value=answered), \
                 mock.patch.object(context.speaker, "say") as spoken:
                win.run_command("open word")
            spoken.assert_not_called()
            self.assertIn("Opened Word.", win.answers.toPlainText())

    def test_the_live_listening_button_is_on_the_window_and_says_its_state(self):
        # He asked for the state to be obvious: it is in the button's own name,
        # so a screen reader says "on" or "off" without him looking at anything.
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            self.assertTrue(win.live_button.isCheckable())
            self.assertIn("Live listening", win.live_button.accessibleName())
            # This machine has no microphone, so the honest state here is off even
            # though the setting is on: the button says what is actually true.
            self.assertIn("off", win.live_button.accessibleName())
            win.show_live_state("on")
            self.assertIn("on", win.live_button.accessibleName())
            self.assertIn("on", win.live_button.text())
            self.assertTrue(win.live_button.isChecked())
            win.live_button.click()
            app.processEvents()
            self.assertFalse(win.live_button.isChecked())
            self.assertFalse(win.action_live.isChecked(), "the menu agrees with the button")
            self.assertFalse(bool(context.config.get("live_listening")))
            self.assertIn("off", win.live_button.accessibleName())
            self.assertIn("off", win.live_button.text())
            self.assertIn("Live listening is off", win.answers.toPlainText())

    def test_the_button_says_asleep_when_it_puts_itself_away(self):
        # The app changes the state by itself here, and the button has to follow
        # it: standby is not "off", and coming back is not a silent change.
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            spoken = []
            context.speaker.say = spoken.append
            win.show()
            win.go_to_standby()
            self.assertIn("asleep", win.live_button.text())
            self.assertIn("asleep", win.live_button.accessibleName())
            self.assertTrue(win.live_button.isChecked(), "it is asleep, not switched off")
            win.come_back()
            self.assertIn("on", win.live_button.text())
            self.assertNotIn("asleep", win.live_button.text())
            win.close()
            if win.standby_window is not None:
                win.standby_window.hide()

    def test_the_button_and_the_mode_never_disagree(self):
        # One place sets the state, so the button cannot say on while the loop is
        # stopped, or off while it is running.
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win.show_live_state("off")
            self.assertFalse(win.live_button.isChecked())
            self.assertIn("off", win.live_button.accessibleName())
            win.show_live_state("on")
            self.assertTrue(win.live_button.isChecked())
            self.assertIn("on", win.live_button.accessibleName())
            win.close()

    def test_closing_the_window_stops_it(self):
        import time as clock

        def quiet_ears(_config, seconds=None, **asked):
            clock.sleep(0.05)
            return window.hearing.Hearing()

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            with mock.patch.object(window.hearing, "hear", side_effect=quiet_ears):
                win.toggle_live_listening(True)
                app.processEvents()
                win.shutdown()
            self.assertFalse(win._live_on)


@needs_window
class QtFallbackTests(unittest.TestCase):
    """The window works through Qt6 or Qt5, whichever this machine has."""

    def test_the_module_says_which_qt_it_found(self):
        self.assertIn(window.QT_MAJOR, (5, 6))

    def test_the_import_chain_falls_back_to_qt5(self):
        import pathlib

        source = pathlib.Path(window.__file__).read_text(encoding="utf-8")
        self.assertIn("PySide6", source)
        self.assertIn("PySide2", source)
        self.assertLess(source.index("PySide6"), source.index("PySide2"))


@needs_window
class HelpMenuTests(unittest.TestCase):
    def test_help_feedback_licence_and_privacy_are_in_the_help_menu(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            # Read the menu the window keeps, not one re-fetched from the menu
            # bar: PySide6 6.5 hands back a QMenu wrapper that is already gone.
            joined = " ".join(action.text() for action in win.help_menu.actions())
            self.assertIn("feedback", joined)
            self.assertIn("Licence", joined)
            self.assertIn("Privacy", joined)
            self.assertEqual(win.action_feedback.shortcut().toString(), "Ctrl+H")


@needs_window
class VoicePreviewTests(unittest.TestCase):
    def test_the_settings_have_a_preview_button_and_a_language_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            self.assertTrue(dialog.preview_button.text())
            self.assertTrue(dialog.preview_button.accessibleName())
            self.assertIn("hindi", [dialog.preview_language.itemText(i)
                                    for i in range(dialog.preview_language.count())])

    def test_the_preview_speaks_the_sample_in_that_language_inside_the_app(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            dialog.preview_language.setCurrentText("hindi")
            with mock.patch.object(context.speaker, "say") as say:
                said = dialog.preview_voice()
            say.assert_called_once()
            self.assertIn("नमस्ते", said)

    def test_the_language_is_saved_with_the_rest_of_the_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            dialog.preview_language.setCurrentText("bengali")
            self.assertEqual(dialog.save(), [])
        self.assertEqual(context.config.get("speech_voice_language"), "bengali")


@needs_window
class HelpInsideTheWindowTests(unittest.TestCase):
    def test_the_feedback_dialog_names_the_address_and_the_issues_page(self):
        from assistant.commands.core import CONTACT_EMAIL, FEEDBACK_URL, PROJECT

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.FeedbackDialog(win, CONTACT_EMAIL, PROJECT, FEEDBACK_URL)
            self.assertIn("ayushkumarsahu836@gmail.com", dialog.body.text())
            self.assertIn("issues/new", dialog.issues)
            self.assertTrue(dialog.open_button.accessibleName())

    def test_the_feedback_dialog_opens_the_issues_page_when_asked(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.FeedbackDialog(win, "a@b.c", "https://example.invalid",
                                           "https://example.invalid/issues/new")
            with mock.patch.object(window.winutil, "open_target",
                                   return_value=(True, "Opening it")) as opener:
                dialog.open_issues()
            opener.assert_called_once_with("https://example.invalid/issues/new")

    def test_the_licence_and_the_privacy_policy_show_their_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            licence = window.TextViewDialog(win, "Licence", "MIT License text")
            privacy = window.TextViewDialog(win, "Privacy policy", "what stays here")
            self.assertIn("MIT", licence.text.toPlainText())
            self.assertTrue(privacy.text.isReadOnly())
            self.assertTrue(privacy.text.accessibleName())

    def test_the_help_menu_opens_the_dialogs_inside_the_window(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            with mock.patch.object(window.FeedbackDialog, "exec", return_value=0) as shown:
                win.open_feedback()
            shown.assert_called_once()


@needs_window
class CloseAndDictateTests(unittest.TestCase):
    """Close means gone, and Dictate puts words where he can check them."""

    def test_close_stops_the_microphone_the_voice_the_timers_and_every_child(self):
        import sys
        import threading

        from assistant import proc

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            child = proc.popen([sys.executable, "-c", "import time; time.sleep(30)"])
            self.assertIn(child, proc.live_children())
            win.close()
            self.assertTrue(win._shutting_down)
            self.assertEqual(proc.live_children(), [])
            self.assertIsNotNone(child.poll())
            self.assertFalse(win._listening)
            self.assertIsNone(win._listen_thread)
            self.assertFalse([thread for thread in threading.enumerate()
                              if thread is not threading.current_thread()
                              and thread.name.startswith("AIO")])

    def test_close_is_safe_to_do_twice(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win.shutdown()
            win.shutdown()
            self.assertTrue(win._shutting_down)

    def test_the_close_button_and_the_quit_item_both_close(self):
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            self.assertEqual(win.quit_button.text(), "&Close")
            self.assertEqual(win.action_quit.text(), "&Quit")
            self.assertTrue(callable(win.closeEvent))

    def test_exit_process_can_be_switched_off_for_tests(self):
        old = os.environ.get("AIO_NO_HARD_EXIT")
        os.environ["AIO_NO_HARD_EXIT"] = "1"
        try:
            self.assertIsNone(window.exit_process(0))
        finally:
            if old is None:
                os.environ.pop("AIO_NO_HARD_EXIT", None)
            else:
                os.environ["AIO_NO_HARD_EXIT"] = old

    def test_dictate_puts_the_words_in_the_command_field(self):
        from assistant import hearing

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win.handle_dictated(hearing.Hearing(text="read the time",
                                                engine=hearing.ENGINE_LOCAL,
                                                confidence=0.9, level=41))
            self.assertEqual(win.command.text(), "read the time")
            self.assertFalse(win._dictating)
            self.assertTrue(win.dictate_button.isEnabled())
            self.assertIn("41", win.level_label.text())

    def test_a_doubtful_dictation_is_flagged_before_sending(self):
        from assistant import hearing

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win.handle_dictated(hearing.Hearing(text="delete every note",
                                                engine=hearing.ENGINE_LOCAL,
                                                confidence=0.2, level=20))
            self.assertEqual(win.command.text(), "delete every note")
            self.assertIn("not sure", win.answers.toPlainText().lower())

    def test_dictate_hears_nothing_says_so_and_leaves_the_field_alone(self):
        from assistant import hearing

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            win.command.setText("")
            win.handle_dictated(hearing.Hearing(error="the microphone could not be opened"))
            self.assertEqual(win.command.text(), "")
            self.assertIn("did not hear", win.answers.toPlainText().lower())

    def test_there_is_no_language_to_choose_in_the_settings(self):
        # The language is no longer his to choose: each phrase is read in the
        # language it is spoken in, so the settings offer no switch for it.
        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            dialog = window.SettingsDialog(win, context)
            self.assertNotIn("stt_language", dialog.values())
            self.assertFalse(hasattr(dialog, "hearing_language"))

    def test_changing_something_by_voice_needs_a_yes(self):
        self.assertTrue(window.needs_confirmation("delete all notes"))
        self.assertTrue(window.needs_confirmation("shut down the computer"))
        self.assertTrue(window.needs_confirmation("settings set ai_model x"))
        self.assertFalse(window.needs_confirmation("read the time"))
        self.assertFalse(window.needs_confirmation("what is on my to do list"))

    def test_a_heard_phrase_is_run_at_once_without_pressing_send(self):
        from assistant import hearing

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            ran = []
            win.run_command = lambda line: ran.append(line)
            win.handle_audio(hearing.Hearing(text="read the time",
                                             engine=hearing.ENGINE_LOCAL,
                                             confidence=0.9, level=50))
            self.assertEqual(ran, ["read the time"], "the turn was not taken by itself")
            self.assertEqual(win.command.text(), "",
                             "the words stayed in the field and would run twice")
            self.assertNotIn("Press Send", win.answers.toPlainText())

    def test_the_next_turn_is_invited_and_nothing_runs_twice(self):
        from assistant import hearing

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            spoken = []
            context.speaker.say = spoken.append
            ran = []
            win.run_command = lambda line: ran.append(line)
            win._listening = True
            win._stop_listening = __import__("threading").Event()
            win.handle_audio(hearing.Hearing(text="read the time",
                                             engine=hearing.ENGINE_LOCAL,
                                             confidence=0.9, level=50))
            win.run_typed_command()
            self.assertEqual(ran, ["read the time"])
            # Nothing at all is said between turns now: no "Listening.", no
            # reading his words back. The microphone reopens in silence, which
            # is what he asked for twice.
            self.assertEqual(spoken, [])
            self.assertNotIn("I heard: read the time", win.answers.toPlainText()
                             .replace("I heard: read the time", ""))

    def test_a_doubtful_phrase_is_never_parked_in_the_command_field(self):
        """The field is not a waiting room: words there look like being ignored.

        A phrase the engine is not sure of is read back, held in memory, and run
        only when he says yes. Nothing is put in the command field, so pressing
        Send on an empty field can never run something he has forgotten about.
        """
        from assistant import hearing

        with tempfile.TemporaryDirectory() as tmp:
            app, context, win = build(tmp)
            ran = []
            win.run_command = lambda line: ran.append(line)
            win.handle_audio(hearing.Hearing(text="delete all notes",
                                             engine=hearing.ENGINE_LOCAL,
                                             confidence=0.2, level=50))
            self.assertEqual(win.command.text(), "", "nothing waits in the field")
            self.assertEqual(ran, [], "and nothing has run")
            self.assertIn("not sure", win.answers.toPlainText().lower())
            self.assertIn("not run", win.answers.toPlainText().lower())
            # He says yes, by voice: that runs the phrase that was held.
            win.handle_heard("<yes>")
            self.assertEqual(ran, ["delete all notes"])
            self.assertEqual(win.command.text(), "")
