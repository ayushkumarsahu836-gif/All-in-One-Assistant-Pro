"""A real window, with real controls, for people who work by ear.

This is the product. The console stays as a fallback for a machine with no
graphical toolkit, but everything here is meant to be used with a screen
reader: ordinary labelled widgets, a menu bar with the usual keys, Tab and
Shift+Tab between fields, arrows inside a list, Enter or Space to activate,
and typing straight into a text field. No number is ever the only way to
choose something.

Nothing here draws its own controls: every widget is a standard Qt widget, so
Windows exposes them to NVDA and JAWS the way it exposes any other application.
"""
from __future__ import annotations

import os
import pathlib
import sys
import tempfile
import threading
from typing import List, Optional

#: Which Qt this copy is using: 6 through PySide6, or 5 through PySide2.
#: PySide6 has no 32-bit Windows package, and PySide2 does, which is how a
#: 32-bit Windows machine gets a real window instead of a console.
QT_MAJOR = 0

try:
    if os.environ.get("AIO_FORCE_QT5"):
        raise ImportError("Qt5 was asked for")
    from PySide6.QtCore import Qt, QTimer, Signal
    from PySide6.QtGui import QAction, QKeySequence
    from PySide6.QtWidgets import (
        QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
        QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem,
        QMainWindow, QMessageBox, QPushButton, QSpinBox, QTextEdit, QVBoxLayout,
        QWidget,
    )
    QT_MAJOR = 6
    AVAILABLE = True
except Exception:  # no toolkit on this machine: the console still works
    AVAILABLE = False

if not AVAILABLE:
    try:  # Qt5: the only window toolkit with a 32-bit Windows package
        from PySide2.QtCore import Qt, QTimer, Signal
        from PySide2.QtGui import QKeySequence
        from PySide2.QtWidgets import (
            QAction, QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
            QFormLayout, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget,
            QListWidgetItem, QMainWindow, QMessageBox, QPushButton, QSpinBox,
            QTextEdit, QVBoxLayout, QWidget,
        )
        QT_MAJOR = 5
        AVAILABLE = True
    except Exception:  # neither toolkit: the console still works
        AVAILABLE = False

from . import __version__, ai, catalog, listening, roles, speech, updates, winutil
from .config import Config
from .commands import load_all
from .context import Context
from .notes import NoteStore
from .registry import registry
from .result import Result
from .timers import TimerManager


def why_not_available() -> str:
    """A plain sentence for a machine with no window toolkit."""
    return ("This copy has no window toolkit, so it runs in the console instead. "
            "The console does everything the window does; it just looks like text.")


if AVAILABLE:

    class TextViewDialog(QDialog):
        """A document, shown inside the window, readable by a screen reader."""

        def __init__(self, parent, title: str, body: str) -> None:
            super().__init__(parent)
            self.setWindowTitle(title)
            self.resize(700, 500)
            layout = QVBoxLayout(self)
            self.heading = QLabel(title)
            self.heading.setAccessibleName(title)
            layout.addWidget(self.heading)
            self.text = QTextEdit()
            self.text.setReadOnly(True)
            self.text.setPlainText(body)
            self.text.setAccessibleName(title + " text")
            layout.addWidget(self.text)
            row = QHBoxLayout()
            self.close_button = QPushButton("&Close")
            self.close_button.setAccessibleName("Close")
            self.close_button.clicked.connect(self.accept)
            self.close_button.setDefault(True)
            row.addWidget(self.close_button)
            layout.addLayout(row)
            self.text.setFocus()

    class FeedbackDialog(QDialog):
        """Help and feedback: the address, the project, and the issues page."""

        def __init__(self, parent, email: str, project: str, issues: str) -> None:
            super().__init__(parent)
            self.setWindowTitle("Help and feedback")
            self.email = email
            self.issues = issues
            layout = QVBoxLayout(self)
            self.heading = QLabel("Help and feedback")
            self.heading.setAccessibleName("Help and feedback")
            layout.addWidget(self.heading)
            self.body = QLabel(
                "Email: " + email + "\n\n"
                "Issues go straight to the project: " + issues + "\n\n"
                "Project page: " + project + "\n\n"
                "When you write, say what you typed, what you expected, and what you got. "
                "That is enough to start.")
            self.body.setWordWrap(True)
            self.body.setAccessibleName("Help and feedback details")
            self.body.setTextInteractionFlags(Qt.TextSelectableByKeyboard)
            layout.addWidget(self.body)
            row = QHBoxLayout()
            self.open_button = QPushButton("&Open the issues page")
            self.open_button.setAccessibleName("Open the GitHub issues page in the browser")
            self.open_button.clicked.connect(self.open_issues)
            self.open_button.setDefault(True)
            row.addWidget(self.open_button)
            self.close_button = QPushButton("&Close")
            self.close_button.setAccessibleName("Close")
            self.close_button.clicked.connect(self.accept)
            row.addWidget(self.close_button)
            layout.addLayout(row)
            self.open_button.setFocus()

        def open_issues(self) -> str:
            worked, said = winutil.open_target(self.issues)
            self.body.setText(self.body.text() + "\n\n" + said)
            return said

    class ModelDownloadDialog(QDialog):
        """Pick a model, download it, and let the assistant set it up.

        The download runs in a thread of its own, so the window keeps answering
        the keyboard and the screen reader for the whole of a multi-gigabyte
        download instead of freezing with no explanation.
        """

        finished = Signal(str)

        def __init__(self, parent, context: Context) -> None:
            super().__init__(parent)
            self.context = context
            self.result_text = "Nothing was downloaded."
            self.setWindowTitle("Download a model")
            layout = QVBoxLayout(self)
            self.title = QLabel(
                "Which model should be downloaded and set up? A model is one to eight "
                "gigabytes on disk, and needs several gigabytes of memory to run.")
            self.title.setWordWrap(True)
            layout.addWidget(self.title)

            self.models = QListWidget()
            self.models.setAccessibleName("Models you can download")
            for key, label, _command in catalog.SMALL_LOCAL:
                item = QListWidgetItem(label + " (" + key + ")")
                item.setData(Qt.UserRole, key)
                self.models.addItem(item)
            self.models.setCurrentRow(0)
            layout.addWidget(self.models)

            self.status = QLabel("Nothing downloaded yet.")
            self.status.setWordWrap(True)
            self.status.setAccessibleName("Download status")
            layout.addWidget(self.status)

            row = QHBoxLayout()
            self.download = QPushButton("&Download and set it up")
            self.download.setAccessibleName("Download the chosen model and set it up")
            self.download.clicked.connect(self.start_download)
            row.addWidget(self.download)
            self.close_button = QPushButton("&Close")
            self.close_button.setAccessibleName("Close without downloading")
            self.close_button.clicked.connect(self.reject)
            row.addWidget(self.close_button)
            layout.addLayout(row)
            self.finished.connect(self._done)
            self._thread = None

        def chosen(self) -> str:
            item = self.models.currentItem()
            return str(item.data(Qt.UserRole)) if item is not None else ""

        def start_download(self) -> str:
            """Start the download in the background and say that it started."""
            name = self.chosen()
            if not name:
                self.result_text = "Nothing was chosen, so nothing was downloaded."
                self.status.setText(self.result_text)
                return self.result_text
            self.download.setEnabled(False)
            started = ("Downloading " + name + ". This can take a while; the window stays "
                       "usable and the answer will appear here.")
            self.status.setText(started)
            self.context.emit(started)
            self._thread = threading.Thread(target=self._work, args=(name,), daemon=True)
            self._thread.start()
            return started

        def _work(self, name: str) -> None:
            """Runs in the background thread. It only emits; it never touches widgets."""
            from .commands.ai_cmd import download_model

            try:
                said = download_model(self.context, name)
            except Exception as exc:  # a failed download must never take the window down
                said = "The model could not be downloaded: " + str(exc)
            self.finished.emit(said)

        def _done(self, said: str) -> None:
            """Back on the window's own thread, with the answer."""
            self.result_text = said
            self.status.setText(said)
            self.download.setEnabled(True)
            self.context.emit(said)

    class SettingsDialog(QDialog):
        """Every setting, as ordinary labelled controls."""

        def __init__(self, parent, context: Context) -> None:
            super().__init__(parent)
            self.context = context
            self.config: Config = context.config
            self.setWindowTitle("Settings")
            self.setAccessibleName("Settings")
            form = QFormLayout(self)

            self.voice = QCheckBox("Speak answers out loud")
            self.voice.setChecked(bool(self.config.get("speech_enabled")))
            self.voice.setAccessibleName("Voice, on or off")
            form.addRow("Voice:", self.voice)

            self.voice_name = QComboBox()
            self.voice_name.setEditable(True)
            self.voice_name.addItems(speech.list_voices())
            self.voice_name.setCurrentText(str(self.config.get("speech_voice") or ""))
            self.voice_name.setAccessibleName("Voice to use")
            self.voice_row = QWidget()
            voice_row = QHBoxLayout(self.voice_row)
            voice_row.setContentsMargins(0, 0, 0, 0)
            voice_row.addWidget(self.voice_name, 1)
            self.preview_button = QPushButton("&Preview this voice")
            self.preview_button.setAccessibleName("Hear this voice before choosing it")
            self.preview_button.setToolTip("Speaks a short sample in the language below, here in the app")
            self.preview_button.clicked.connect(self.preview_voice)
            voice_row.addWidget(self.preview_button)
            form.addRow("Voice to use:", self.voice_row)

            self.preview_language = QComboBox()
            self.preview_language.addItems(sorted(catalog.VOICE_SAMPLES))
            self.preview_language.setCurrentText(
                str(self.config.get("speech_voice_language") or "english"))
            self.preview_language.setAccessibleName("Language for the preview")
            form.addRow("Preview in:", self.preview_language)
            self.preview_note = QLabel("")
            self.preview_note.setWordWrap(True)
            self.preview_note.setAccessibleName("What was last previewed")
            form.addRow("", self.preview_note)

            self.rate = QSpinBox()
            self.rate.setRange(-10, 10)
            self.rate.setValue(int(self.config.get("speech_rate") or 0))
            self.rate.setAccessibleName("Speaking speed, minus ten to ten")
            form.addRow("Speaking speed:", self.rate)

            self.engine = QComboBox()
            self.engine.setEditable(True)
            self.engine.addItems([name for name in speech.BACKENDS])
            self.engine.setCurrentText(str(self.config.get("speech_backend") or ""))
            self.engine.setAccessibleName("Voice engine")
            form.addRow("Voice engine:", self.engine)

            self.model = QLineEdit(str(self.config.get("ai_model") or ""))
            self.model.setAccessibleName("AI model")
            form.addRow("AI model:", self.model)

            self.provider = QComboBox()
            self.provider.addItems(list(ai.PROVIDERS))
            self.provider.setCurrentText(ai.provider_of(self.config))
            self.provider.setAccessibleName("AI provider")
            self.provider_row = QWidget()
            provider_row = QHBoxLayout(self.provider_row)
            provider_row.setContentsMargins(0, 0, 0, 0)
            provider_row.addWidget(self.provider, 1)
            self.api_button = QPushButton("How to get the &API")
            self.api_button.setAccessibleName("How to get the API key for this provider")
            self.api_button.setToolTip("Opens this provider's own page, where you make the key yourself")
            self.api_button.clicked.connect(self.open_api_page)
            provider_row.addWidget(self.api_button)
            form.addRow("AI provider:", self.provider_row)

            self.name = QLineEdit(roles.name_of(self.config))
            self.name.setAccessibleName("What the assistant calls itself")
            form.addRow("Its name:", self.name)

            self.role = QComboBox()
            self.role.addItems(list(roles.ROLES))
            self.role.setCurrentText(roles.role_of(self.config))
            self.role.setAccessibleName("What you mostly do here")
            form.addRow("What you mostly do:", self.role)

            self.role_note = QLabel(roles.ROLES.get(roles.role_of(self.config), ""))
            self.role_note.setWordWrap(True)
            form.addRow("", self.role_note)
            self.role.currentTextChanged.connect(self._role_changed)


            self.fallback = QComboBox()
            self.fallback.addItem("none")
            for name in ai.PROVIDERS:
                if name != "ollama":
                    self.fallback.addItem(name)
            self.fallback.setCurrentText(str(self.config.get("ai_fallback_provider") or "none"))
            self.fallback.setAccessibleName("Provider to use when a local model will not run")
            form.addRow("If a local model fails:", self.fallback)

            self.fallback_model = QLineEdit(str(self.config.get("ai_fallback_model") or ""))
            self.fallback_model.setAccessibleName("Model to use through that provider")
            self.fallback_model.setPlaceholderText("leave empty for the provider's default")
            form.addRow("Model there:", self.fallback_model)

            self.microphone = QCheckBox("Microphone on")
            self.microphone.setChecked(bool(self.config.get("microphone_enabled", True)))
            self.microphone.setAccessibleName("Microphone on or off")
            form.addRow("Microphone:", self.microphone)

            self.listen_on_start = QCheckBox("Listen as soon as the window opens")
            self.listen_on_start.setChecked(bool(self.config.get("listen_on_start", True)))
            self.listen_on_start.setAccessibleName("Listen as soon as the window opens")
            form.addRow("On start:", self.listen_on_start)

            buttons = QHBoxLayout()
            self.updates = QPushButton("Check for &updates")
            self.updates.setAccessibleName("Check for updates")
            self.updates.clicked.connect(self._check_updates)
            buttons.addWidget(self.updates)
            self.read_all = QPushButton("&Read every setting")
            self.read_all.setAccessibleName("Read every setting")
            self.read_all.clicked.connect(self._read_everything)
            buttons.addWidget(self.read_all)
            form.addRow(buttons)

            box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
            box.accepted.connect(self.accept)
            box.rejected.connect(self.reject)
            form.addRow(box)
            self.setTabOrder(self.voice, self.voice_name)
            self.setTabOrder(self.voice_name, self.rate)
            self.setTabOrder(self.rate, self.engine)
            self.setTabOrder(self.engine, self.model)
        def preview_voice(self) -> str:
            """Speak a sample here, in the app, in the language chosen."""
            language = self.preview_language.currentText().strip() or "english"
            sample = catalog.sample_for(language)
            voice = self.voice_name.currentText().strip()
            if voice:
                self.context.speaker.apply(voice=voice)
            self.context.speaker.say(sample)
            self.preview_note.setText("Preview in " + language + ": " + sample)
            return sample

            self.setTabOrder(self.model, self.provider)
            self.setTabOrder(self.provider, self.name)
            self.setTabOrder(self.name, self.role)
            self.setTabOrder(self.role, self.updates)

        def open_api_page(self) -> None:
            """Open the page where this provider's key is made. Nothing is filled in."""
            provider = self.provider.currentText().strip()
            label, address = ai.api_page(provider)
            worked, said = winutil.open_target(address)
            QMessageBox.information(
            self,
            "How to get the API key",
            label + ": " + address + "\n\n" + said
            + "\n\nMake or copy the key on that page yourself, then paste it here with "
              "Control V. The key is kept in your settings file and shown only masked.",
            )

        def _role_changed(self, name: str) -> None:
            self.role_note.setText(roles.ROLES.get(name, ""))
            self.context.speaker.say(name + ": " + roles.ROLES.get(name, ""))

        def _read_everything(self) -> None:
            lines = []
            for key in self.config.keys():
                lines.append(key + " is " + str(self.config.get(key)))
            words = ". ".join(lines)
            self.context.emit(words)
            QMessageBox.information(self, "Every setting", "\n".join(lines))

        def _check_updates(self) -> None:
            from .commands.core import cmd_update

            result = cmd_update(self.context, [])
            self.context.emit(result.text)
            QMessageBox.information(self, "Check for updates", result.text or "Done.")

        def values(self) -> dict:
            """What the controls hold, ready to be saved."""
            return {
                "speech_enabled": self.voice.isChecked(),
                "speech_voice": self.voice_name.currentText().strip(),
                "speech_voice_language": self.preview_language.currentText().strip(),
                "speech_rate": int(self.rate.value()),
                "speech_backend": self.engine.currentText().strip(),
                "ai_model": self.model.text().strip(),
                "ai_provider": self.provider.currentText().strip(),
                "assistant_name": self.name.text().strip(),
                "role": self.role.currentText().strip(),
                "listen_on_start": self.listen_on_start.isChecked(),
                "microphone_enabled": self.microphone.isChecked(),
                "ai_fallback_provider": ("" if self.fallback.currentText() == "none"
                                         else self.fallback.currentText().strip()),
                "ai_fallback_model": self.fallback_model.text().strip(),
            }

        def save(self) -> List[str]:
            """Store every value, and say which ones could not be stored."""
            problems = []
            for key, value in self.values().items():
                try:
                    self.config.set(key, value)
                except (KeyError, ValueError) as exc:
                    problems.append(key + ": " + str(exc))
            try:
                self.config.save()
            except OSError:
                problems.append("the settings file could not be saved")
            return problems

    class AssistantWindow(QMainWindow):
        """The main window: an answer area, a command field, and the settings."""

        heard = Signal(str)
        update_ready = Signal(str)
        update_failed = Signal(str)

        def __init__(self, context: Context) -> None:
            super().__init__()
            self.context = context
            self.setWindowTitle(roles.name_of(context.config) + " " + __version__)
            self.resize(900, 600)

            central = QWidget(self)
            layout = QVBoxLayout(central)

            self.answers = QTextEdit()
            self.answers.setReadOnly(True)
            self.answers.setAccessibleName("Answers")
            self.answers.setAccessibleDescription("Every answer appears here as words.")
            layout.addWidget(QLabel("Answers:"))
            layout.addWidget(self.answers, 1)

            self.command_label = QLabel("&Command:")
            self.command = QLineEdit()
            self.command.setAccessibleName("Command")
            self.command.setPlaceholderText("Type a command and press Enter")
            self.command_label.setBuddy(self.command)
            self.command.returnPressed.connect(self.run_typed_command)
            layout.addWidget(self.command_label)
            layout.addWidget(self.command)

            row = QHBoxLayout()
            self.send = QPushButton("&Send")
            self.send.setAccessibleName("Send the command")
            self.send.clicked.connect(self.run_typed_command)
            row.addWidget(self.send)
            self.stop = QPushButton("S&top speaking")
            self.stop.setAccessibleName("Stop speaking")
            self.stop.clicked.connect(self.stop_speaking)
            row.addWidget(self.stop)
            self.settings_button = QPushButton("Se&ttings")
            self.settings_button.setAccessibleName("Settings")
            self.settings_button.clicked.connect(self.open_settings)
            row.addWidget(self.settings_button)
            self.download_button = QPushButton("Download a &model")
            self.download_button.setAccessibleName("Download a model and set it up")
            self.download_button.clicked.connect(self.open_model_download)
            row.addWidget(self.download_button)

            self.updates_button = QPushButton("Check for &updates")
            self.updates_button.setAccessibleName("Check for updates")
            self.updates_button.clicked.connect(self.check_for_updates)
            row.addWidget(self.updates_button)
            self.listen_button = QPushButton("S&tart listening")
            self.listen_button.setAccessibleName("Start or stop listening")
            self.listen_button.clicked.connect(self.toggle_listening)
            row.addWidget(self.listen_button)
            self.quit_button = QPushButton("&Close")
            self.quit_button.setAccessibleName("Close the assistant")
            self.quit_button.clicked.connect(self.close)
            row.addWidget(self.quit_button)
            layout.addLayout(row)
            self.setCentralWidget(central)

            self._build_menu()
            self.command.setFocus()
            self.say(roles.greeting(context.config))
            self._listening = False
            self._stop_listening = None
            self.heard.connect(self.handle_heard)
            self.update_ready.connect(self.finish_update)
            self.update_failed.connect(self.update_went_wrong)
            self._update_thread = None
            if (listening.available()
                    and bool(context.config.get("microphone_enabled", True))
                    and bool(context.config.get("listen_on_start", True))):
                self.start_listening()

        def start_listening(self) -> None:
            """Open the microphone without being asked, as the person wanted."""
            import threading

            if self._listening:
                return
            if not listening.available():
                self.say(listening.describe_step("unavailable"))
                return
            self._listening = True
            self._stop_listening = threading.Event()
            self.listen_button.setText("Stop &listening")
            self.say(listening.describe_step("open"))
            stop = self._stop_listening

            def loop() -> None:
                empty = 0
                while not stop.is_set():
                    heard = listening.listen_once()
                    if stop.is_set():
                        break
                    if not heard:
                        empty += 1
                        if empty >= listening.MAX_EMPTY:
                            self.heard.emit("<silent>")
                            break
                        continue
                    empty = 0
                    if listening.is_stop(heard):
                        self.heard.emit("<stop>")
                        break
                    self.heard.emit(heard)
                self._listening = False

            threading.Thread(target=loop, daemon=True).start()

        def stop_listening(self) -> None:
            """Close the microphone at once, and say so."""
            if self._stop_listening is not None:
                self._stop_listening.set()
            self._listening = False
            self.listen_button.setText("S&tart listening")
            self.say(listening.describe_step("closed"))

        def toggle_listening(self) -> None:
            if self._listening:
                self.stop_listening()
            else:
                self.start_listening()

        def handle_heard(self, words: str) -> None:
            """One phrase from the microphone, handled in the window's own thread."""
            if words == "<stop>":
                self.stop_listening()
                return
            if words == "<silent>":
                self.say(listening.describe_step("silent"))
                self.listen_button.setText("S&tart listening")
                return
            self.show_words(listening.describe_step("heard", words))
            self.context.speaker.say(listening.describe_step("heard", words))
            self.run_command(words)

        # ---------------------------------------------------------------- menu
        def _build_menu(self) -> None:
            file_menu = self.menuBar().addMenu("&File")
            self.action_updates = QAction("Check for &updates", self)
            self.action_updates.setShortcut(QKeySequence("Ctrl+U"))
            self.action_updates.triggered.connect(self.check_for_updates)
            file_menu.addAction(self.action_updates)
            self.action_quit = QAction("&Quit", self)
            self.action_quit.setShortcut(QKeySequence("Ctrl+Q"))
            self.action_quit.triggered.connect(self.close)
            file_menu.addAction(self.action_quit)

            settings_menu = self.menuBar().addMenu("&Settings")
            self.action_settings = QAction("&Settings…", self)
            self.action_settings.setShortcut(QKeySequence("Ctrl+,"))
            self.action_settings.triggered.connect(self.open_settings)
            settings_menu.addAction(self.action_settings)
            self.action_voice = QAction("&Voice on or off", self)
            self.action_voice.setShortcut(QKeySequence("Ctrl+Shift+V"))
            self.action_voice.triggered.connect(self.toggle_voice)
            settings_menu.addAction(self.action_voice)
            self.action_microphone = QAction("&Microphone on or off", self)
            self.action_microphone.setShortcut(QKeySequence("Ctrl+M"))
            self.action_microphone.triggered.connect(self.toggle_microphone)
            settings_menu.addAction(self.action_microphone)
            self.action_read_all = QAction("&Read every setting", self)
            self.action_read_all.setShortcut(QKeySequence("Ctrl+R"))
            self.action_read_all.triggered.connect(self.read_every_setting)
            settings_menu.addAction(self.action_read_all)

            self.action_download = QAction("&Download a model", self)
            self.action_download.setShortcut(QKeySequence("Ctrl+D"))
            self.action_download.setStatusTip("Downloads a model, sets it up, and tries it")
            self.action_download.triggered.connect(self.open_model_download)
            settings_menu.addAction(self.action_download)

            self.action_api = QAction("How to get the &API key", self)
            self.action_api.setShortcut(QKeySequence("Ctrl+K"))
            self.action_api.setStatusTip("Opens the page where this provider makes its API keys")
            self.action_api.triggered.connect(lambda: self.run_command("apikey"))
            settings_menu.addAction(self.action_api)

            help_menu = self.menuBar().addMenu("&Help")
            self.action_help = QAction("&Command list", self)
            self.action_help.setShortcut(QKeySequence("F1"))
            self.action_help.triggered.connect(lambda: self.run_command("help"))
            help_menu.addAction(self.action_help)
            self.action_shortcuts = QAction("&Keyboard shortcuts", self)
            self.action_shortcuts.triggered.connect(lambda: self.run_command("shortcuts"))
            help_menu.addAction(self.action_shortcuts)
            self.action_about = QAction("&About", self)
            self.action_feedback = QAction("Help and &feedback", self)
            self.action_feedback.setShortcut(QKeySequence("Ctrl+H"))
            self.action_feedback.triggered.connect(self.open_feedback)
            help_menu.addAction(self.action_feedback)
            self.action_licence = QAction("&Licence", self)
            self.action_licence.triggered.connect(self.open_licence)
            help_menu.addAction(self.action_licence)
            self.action_privacy = QAction("&Privacy policy", self)
            self.action_privacy.triggered.connect(self.open_privacy)
            help_menu.addAction(self.action_privacy)

            self.action_about.setShortcut(QKeySequence("F9"))
            self.action_about.triggered.connect(lambda: self.run_command("version"))
            help_menu.addAction(self.action_about)

        # ------------------------------------------------------------- actions
        def say(self, words: str) -> None:
            """Show words and speak them."""
            self.show_words(words)
            self.context.speaker.say(words)

        def show_words(self, words: str) -> None:
            self.answers.append(words)

        def run_typed_command(self) -> None:
            line = self.command.text().strip()
            if not line:
                return
            self.command.clear()
            self.run_command(line)

        def run_command(self, line: str) -> Result:
            """Run one line exactly as the console would."""
            from .cli import resolve
            from .registry import ParseError, parse_line

            try:
                name, args, raw = parse_line(line)
            except ParseError as exc:
                self.say("I could not read that line: " + str(exc))
                return Result(text="", speak="")
            if not name:
                return Result(text="", speak="")
            name, args = resolve(name, list(args), raw, self.context)
            from .cli import dispatch

            result = dispatch(name, args, self.context)
            if result.text:
                self.show_words(result.text)
            if result.spoken:
                self.context.speaker.say(result.spoken)
            if result.exit_requested:
                self.close()
            return result

        def stop_speaking(self) -> None:
            self.context.speaker.stop()
            self.show_words("Stopped speaking.")

        def toggle_microphone(self) -> None:
            """Turn the microphone on or off, and remember the choice."""
            on = not bool(self.context.config.get("microphone_enabled", True))
            self.context.config.set("microphone_enabled", on)
            self.context.config.save()
            if on:
                self.start_listening()
            else:
                self.stop_listening()
            self.say("The microphone is " + ("on" if on else "off") + ".")

        def toggle_voice(self) -> None:
            on = not bool(self.context.config.get("speech_enabled"))
            self.context.config.set("speech_enabled", on)
            self.context.config.save()
            self.context.speaker.enabled = on
            self.say("The voice is " + ("on" if on else "off") + ".")

        def read_every_setting(self) -> None:
            lines = [key + " is " + str(self.context.config.get(key))
                     for key in self.context.config.keys()]
            self.say(". ".join(lines))
            QMessageBox.information(self, "Every setting", "\n".join(lines))

        def check_for_updates(self) -> None:
            from .commands.core import cmd_update

            result = cmd_update(self.context, [])
            if result.text:
                self.show_words(result.text)
            if result.spoken:
                self.context.speaker.say(result.spoken)
            QMessageBox.information(self, "Check for updates", result.text or "Done.")

            if "A newer version is available" not in (result.text or ""):
                return
            answer = QMessageBox.question(
                self,
                "Download and install the new version",
                "Download the new version now and install it from here?\n\n"
                "Nothing is downloaded unless you choose Yes. The setup file runs after it "
                "has been downloaded and checked, and this copy closes when it starts.",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                self.say("Nothing was downloaded. The release page has the new version when you want it.")
                return
            self.say("Downloading the new version now. The window stays usable while it "
                     "downloads.")
            self._update_thread = threading.Thread(target=self._fetch_update, daemon=True)
            self._update_thread.start()

        def keyPressEvent(self, event) -> None:
            """Enter presses the focused button, the same as Space does."""
            if event.key() in (Qt.Key_Return, Qt.Key_Enter):
                widget = self.focusWidget()
                if isinstance(widget, QPushButton):
                    widget.click()
                    return
            super().keyPressEvent(event)

        def _fetch_update(self) -> None:
            """Background thread: fetch the setup file and check its size."""
            try:
                tag, name, address, size = updates.installer()
                folder = pathlib.Path(tempfile.mkdtemp(prefix="aio-update-"))
                target = str(folder / name)
                updates.download(address, target, size)
            except Exception as exc:
                self.update_failed.emit(str(exc))
                return
            self.update_ready.emit(target)

        def finish_update(self, setup_path: str) -> None:
            """The setup file is here and complete: run it, then close this copy."""
            try:
                said = updates.install(setup_path)
            except Exception as exc:
                QMessageBox.warning(self, "The update did not finish", str(exc))
                self.say("The update did not finish: " + str(exc) + ". Nothing was replaced.")
                return
            self.say(said)
            QTimer.singleShot(1500, self.close)

        def update_went_wrong(self, reason: str) -> None:
            QMessageBox.warning(self, "The update did not finish", reason)
            self.say("The update did not finish: " + reason + ". Nothing was replaced.")

        def open_feedback(self) -> None:
            """Help and feedback, in the window, with the issues page a button away."""
            from .commands.core import CONTACT_EMAIL, FEEDBACK_URL, PROJECT

            dialog = FeedbackDialog(self, CONTACT_EMAIL, PROJECT, FEEDBACK_URL)
            dialog.exec()
            self.say("Help and feedback: email " + CONTACT_EMAIL + ", or the issues page at "
                     + FEEDBACK_URL + ".")

        def open_licence(self) -> None:
            from .commands.core import _document

            dialog = TextViewDialog(self, "Licence", _document("LICENSE"))
            dialog.exec()

        def open_privacy(self) -> None:
            from .commands.core import _document

            dialog = TextViewDialog(self, "Privacy policy", _document("PRIVACY.md"))
            dialog.exec()

        def open_model_download(self) -> None:
            """Pick a model, download it, and let the assistant set it up."""
            dialog = ModelDownloadDialog(self, self.context)
            dialog.exec()
            self.say(dialog.result_text)

        def open_settings(self) -> None:
            dialog = SettingsDialog(self, self.context)
            if dialog.exec() == QDialog.Accepted:
                problems = dialog.save()
                if not self.context.config.get("microphone_enabled", True):
                    self.stop_listening()
                elif not self._listening:
                    self.start_listening()
                self.setWindowTitle(roles.name_of(self.context.config) + " " + __version__)
                if problems:
                    self.say("Some settings could not be saved: " + "; ".join(problems))
                else:
                    self.say("Settings saved.")

    def build_context_for_window(config: Config, app: "QApplication") -> Context:
        """A context whose questions are asked in a text box, not on a console."""

        def ask(prompt: str) -> str:
            text, accepted = QInputDialog.getText(None, "The assistant asks", prompt)
            return text if accepted else ""

        speaker = speech.Speaker(
            enabled=bool(config.get("speech_enabled")),
            rate=int(config.get("speech_rate")),
            volume=int(config.get("speech_volume")),
            voice=str(config.get("speech_voice") or ""),
            preferred=str(config.get("speech_backend") or ""),
            kokoro_model=str(config.get("kokoro_model") or ""),
            kokoro_voices=str(config.get("kokoro_voices") or ""),
            piper_binary=str(config.get("piper_binary") or ""),
            piper_model=str(config.get("piper_model") or ""),
            coqui_model=str(config.get("coqui_model") or ""),
            f5tts_model=str(config.get("f5tts_model") or ""),
        )
        context = Context(
            config=config,
            speaker=speaker,
            notes=NoteStore(config.path.parent / "notes.json"),
            todos=NoteStore(config.path.parent / "todos.json"),
            timers=TimerManager(lambda message: None),
            out=lambda text: None,
            input_func=ask,
        )
        context.timers = TimerManager(context.emit, config.path.parent / "timers.json")
        return context

    def main(config_path: Optional[str] = None) -> int:
        """Open the window. Returns the exit code."""
        app = QApplication.instance() or QApplication(sys.argv[:1])
        config = Config.load(config_path)
        load_all()
        context = build_context_for_window(config, app)
        window = AssistantWindow(context)
        window.show()
        return app.exec()


def describe() -> str:
    """One line about the window, for `doctor` and the README."""
    if AVAILABLE:
        return "The window is available: standard controls, menus, Tab and arrows, screen-reader labels."
    return why_not_available()
