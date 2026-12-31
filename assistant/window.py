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
import sys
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
    from PySide6.QtGui import QAction, QColor, QKeySequence, QPainter, QPen
    from PySide6.QtWidgets import (
        QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
        QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem,
        QMainWindow, QMessageBox, QProgressBar, QPushButton, QSpinBox, QTextEdit,
        QVBoxLayout, QWidget,
    )
    QT_MAJOR = 6
    AVAILABLE = True
except Exception:  # no toolkit on this machine: the console still works
    AVAILABLE = False

if not AVAILABLE:
    try:  # Qt5: the only window toolkit with a 32-bit Windows package
        from PySide2.QtCore import Qt, QTimer, Signal
        from PySide2.QtGui import QColor, QKeySequence, QPainter, QPen
        from PySide2.QtWidgets import (
            QAction, QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
            QFormLayout, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget,
            QListWidgetItem, QMainWindow, QMessageBox, QProgressBar, QPushButton,
            QSpinBox, QTextEdit, QVBoxLayout, QWidget,
        )
        QT_MAJOR = 5
        AVAILABLE = True
    except Exception:  # neither toolkit: the console still works
        AVAILABLE = False

from . import (__version__, ai, applog, catalog, dictation, hearing, listening, live,
               place, proc, roles, speech, style, updateflow, updates, watchdog, winutil)
from .config import Config
from .commands import load_all
from .registry import registry

#: The words that mean a phrase changes something. A phrase like one of these is
#: read back and confirmed before it runs, because a misheard word must never
#: delete a file, shut the machine down or send a message.
CHANGING_WORDS = (
    "delete", "remove", "uninstall", "install", "shutdown", "shut down", "restart",
    "reboot", "sleep", "hibernate", "log off", "sign out", "format", "send",
    "type ", "run ", "kill", "empty", "clear", "move ", "rename", "download",
    "settings set", "install model", "install the",
)


#: The hearing engines, as the settings list them, with the value each stores.
HEARING_ENGINES = {
    "Automatic: the best one this computer has": "auto",
    "faster-whisper, on this computer": "faster-whisper",
    "The speech-to-text API": "api",
    "Windows speech recognition, the last resort": "windows",
}

#: The languages a spoken command can be in: every one the engine knows, with
#: automatic detection first, and the field accepts a language code typed by hand.
HEARING_LANGUAGES = {
    ("Automatic: whichever language it hears" if name == "auto" else name.capitalize()): name
    for name in hearing.LANGUAGES
}

#: The faster-whisper models worth offering, smallest first.
HEARING_MODELS = ("tiny", "base", "small", "medium", "large-v3")


def needs_confirmation(words: str) -> bool:
    """Whether this phrase changes something, so it must be confirmed first."""
    said = " ".join((words or "").lower().split())
    if not said:
        return False
    return any(said == word.strip() or said.startswith(word) for word in CHANGING_WORDS)


def exit_process(code: int = 0) -> None:
    """Leave the process for good, so nothing of ours stays behind.

    Qt's own exit stops the event loop, but a thread or a child process that
    outlived it keeps the program in the task list on Windows. Everything is
    stopped before this is called; then the process ends here. The tests set
    AIO_NO_HARD_EXIT, so the test runner itself survives.
    """
    if os.environ.get("AIO_NO_HARD_EXIT"):
        return
    try:
        proc.shutdown_children(2.0)
    except Exception:
        pass
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
    os._exit(int(code) if isinstance(code, int) else 0)
from .context import Context
from .notes import NoteStore
from .result import Result
from .timers import TimerManager


def why_not_available() -> str:
    """A plain sentence for a machine with no window toolkit."""
    return ("This copy has no window toolkit, so it runs in the console instead. "
            "The console does everything the window does; it just looks like text.")


if AVAILABLE:

    class LevelMeter(QWidget):
        """The strip that shows it is hearing him, while he is still talking.

        It is driven by the loudness of the microphone block by block, so what
        moves on the screen is the room and his own voice. Nothing here decides
        anything: the reading is the same reading the phrase uses, shown.
        """

        #: How many blocks the strip has. Twenty is enough to look alive at a
        #: glance and few enough to read as a level rather than a pattern.
        BLOCKS = 20

        def __init__(self, parent=None) -> None:
            super().__init__(parent)
            self.level = 0
            self.setFixedHeight(18)
            self.setMinimumWidth(160)
            self.setAccessibleName("Listening level")
            self.setAccessibleDescription(
                "A strip that fills as the microphone hears sound. It moves while you "
                "speak, so you can see that it is hearing you.")

        def setLevel(self, level: int) -> None:
            """Show one level, nought to a hundred, and redraw only if it changed."""
            try:
                value = max(0, min(100, int(level or 0)))
            except (TypeError, ValueError):
                value = 0
            if value == self.level:
                return
            self.level = value
            self.update()

        def lit(self) -> int:
            """How many blocks are lit at this level, which is what a test checks."""
            return int(round(self.level * self.BLOCKS / 100.0))

        def paintEvent(self, event) -> None:  # noqa: N802 (Qt's own name)
            painter = QPainter(self)
            try:
                width = max(1, self.width())
                height = max(1, self.height())
                gap = 2
                each = max(2, int((width - gap * (self.BLOCKS - 1)) / self.BLOCKS))
                lit = self.lit()
                for index in range(self.BLOCKS):
                    left = index * (each + gap)
                    colour = QColor(70, 140, 235) if index < lit else QColor(190, 190, 190)
                    painter.fillRect(left, 2, each, height - 4, colour)
            finally:
                painter.end()

    class StandbyWindow(QWidget):
        """The small ring the window becomes when it is told to go to sleep.

        One circle, on top, and nothing else: the interface collapses to it and
        the words come after the collapse, which is the order the reel he sent
        uses. It stays out of the task list and out of the way, and saying the
        name brings the window back.
        """

        def __init__(self, title: str = "") -> None:
            super().__init__(None)
            self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
            self.setFixedSize(132, 132)
            self.setAccessibleName((title + " in standby").strip())
            self.setAccessibleDescription(
                "It has gone to standby. Say its name to bring the window back.")

        def paintEvent(self, event) -> None:  # noqa: N802 (Qt's own name)
            painter = QPainter(self)
            try:
                painter.setRenderHint(QPainter.Antialiasing, True)
                painter.setPen(QPen(QColor(70, 140, 235), 6))
                painter.drawEllipse(14, 14, self.width() - 28, self.height() - 28)
                painter.setPen(QPen(QColor(150, 150, 150), 2))
                painter.drawEllipse(52, 52, 28, 28)
            finally:
                painter.end()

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

    class UpdateDialog(QDialog):
        """The update, as three unmistakable states and one honest progress line.

        A screen reader reads the state label and the version, so nobody has to
        look at the window to know whether there is an update. The install button
        exists only when there is something to install.
        """

        def __init__(self, parent, state: str, sentence: str, version: str = "") -> None:
            super().__init__(parent)
            self.setWindowTitle("Check for updates")
            self.state = state
            self.version = version
            self.wants_install = False
            layout = QVBoxLayout(self)
            self.heading = QLabel("Check for updates")
            self.heading.setAccessibleName("Check for updates")
            layout.addWidget(self.heading)
            self.status = QLabel(sentence)
            self.status.setWordWrap(True)
            self.status.setAccessibleName("Update status: " + sentence)
            layout.addWidget(self.status)
            self.progress = QProgressBar()
            self.progress.setRange(0, 100)
            self.progress.setValue(0)
            self.progress.setTextVisible(True)
            self.progress.setAccessibleName("Update progress")
            self.progress.setVisible(False)
            layout.addWidget(self.progress)
            row = QHBoxLayout()
            self.install_button = QPushButton("&Download and install")
            self.install_button.setAccessibleName(
                "Download and install version " + version if version else "Download and install")
            self.install_button.setVisible(state == "available")
            row.addWidget(self.install_button)
            self.page_button = QPushButton("&Open the release page")
            self.page_button.setAccessibleName("Open the release page in the browser")
            self.page_button.setVisible(state == "page")
            row.addWidget(self.page_button)
            self.close_button = QPushButton("&Close")
            self.close_button.setAccessibleName("Close the update window")
            row.addWidget(self.close_button)
            layout.addLayout(row)

        def show_progress(self, text: str, percent: int) -> None:
            """One honest line about the download, and the bar to match."""
            self.progress.setVisible(True)
            if percent >= 0:
                self.progress.setValue(percent)
            self.progress.setAccessibleName("Update progress: " + text)
            self.status.setText(text)
            self.status.setAccessibleName("Update status: " + text)
            self.install_button.setVisible(False)

        def show_installing(self, text: str) -> None:
            self.status.setText(text)
            self.status.setAccessibleName("Update status: " + text)
            self.progress.setValue(100)
            self.progress.setAccessibleName("Update progress: installed, restarting")
            self.install_button.setVisible(False)
            self.close_button.setText("&Close")

        def show_failed(self, reason: str) -> None:
            text = "The update did not finish: " + reason + ". Nothing was replaced."
            self.status.setText(text)
            self.status.setAccessibleName("Update status: " + text)
            self.progress.setVisible(False)
            self.install_button.setVisible(self.state == "available")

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

            self.hearing_engine = QComboBox()
            self.hearing_engine.addItems(list(HEARING_ENGINES))
            chosen_engine = str(self.config.get("stt_engine") or "auto")
            for label, value in HEARING_ENGINES.items():
                if value == chosen_engine:
                    self.hearing_engine.setCurrentText(label)
            self.hearing_engine.setAccessibleName("How the microphone is understood")
            self.hearing_note = QLabel(hearing.describe(self.config) + " "
                                       + hearing.engine_missing_message())
            self.hearing_note.setWordWrap(True)
            form.addRow("Hearing:", self.hearing_engine)
            form.addRow("Hearing now:", self.hearing_note)

            self.hearing_model = QComboBox()
            self.hearing_model.addItems(list(HEARING_MODELS))
            self.hearing_model.setCurrentText(
                str(self.config.get("stt_model") or "small"))
            self.hearing_model.setAccessibleName("faster-whisper model size")
            form.addRow("Hearing model:", self.hearing_model)

            self.hearing_words = QLineEdit(str(self.config.get("stt_words") or ""))
            self.hearing_words.setAccessibleName(
                "Words the microphone should expect, separated by commas")
            self.hearing_words.setToolTip(
                "Names it should know before it listens: programs, screen readers, your own "
                "projects. Separate them with commas. What it hears is put right against this "
                "list.")
            form.addRow("Words it should know:", self.hearing_words)

            self.hearing_device = QComboBox()
            self.hearing_device.setEditable(True)
            self.hearing_device.addItems(hearing.device_choices())
            chosen_device = str(self.config.get("stt_device") or "").strip()
            if chosen_device:
                self.hearing_device.setCurrentText(chosen_device)
            self.hearing_device.setAccessibleName(
                "Which microphone to listen to, or the first real microphone")
            self.hearing_device.setToolTip(
                "A pretend microphone - a cable, a stereo mix, a loopback - hears the "
                "computer, not the room, so the first real one is chosen for you.")
            form.addRow("Microphone:", self.hearing_device)

            self.hearing_seconds = QSpinBox()
            self.hearing_seconds.setRange(1, 30)
            self.hearing_seconds.setValue(int(self.config.get("stt_seconds") or 6))
            self.hearing_seconds.setAccessibleName(
                "Seconds to wait for speech to start before giving up")
            form.addRow("Wait for speech, seconds:", self.hearing_seconds)

            self.stt_url = QLineEdit(str(self.config.get("stt_api_url") or ""))
            self.stt_url.setAccessibleName("Speech-to-text API address")
            form.addRow("Speech-to-text address:", self.stt_url)
            self.stt_key = QLineEdit(str(self.config.get("stt_api_key") or ""))
            self.stt_key.setEchoMode(QLineEdit.Password)
            self.stt_key.setAccessibleName("Speech-to-text API key, hidden")
            form.addRow("Speech-to-text key:", self.stt_key)

            self.openclaw_url = QLineEdit(str(self.config.get("openclaw_hosted_url") or ""))
            self.openclaw_url.setAccessibleName("Provider-hosted OpenClaw address")
            form.addRow("OpenClaw at a provider:", self.openclaw_url)
            self.openclaw_key = QLineEdit(str(self.config.get("openclaw_hosted_key") or ""))
            self.openclaw_key.setEchoMode(QLineEdit.Password)
            self.openclaw_key.setAccessibleName("Provider-hosted OpenClaw key, hidden")
            form.addRow("OpenClaw provider key:", self.openclaw_key)
            self.openclaw_model = QLineEdit(
                str(self.config.get("openclaw_hosted_model") or "openclaw"))
            self.openclaw_model.setAccessibleName("Model name at the OpenClaw provider")
            form.addRow("OpenClaw provider model:", self.openclaw_model)
            self.preview_note = QLabel("")
            self.preview_note.setWordWrap(True)
            self.preview_note.setAccessibleName("What was last previewed")
            form.addRow("", self.preview_note)

            self.place_field = QLineEdit(str(self.config.get("home_place") or
                                             place.DEFAULT_PLACE))
            self.place_field.setAccessibleName("Your place, which the weather uses")
            self.place_field.setToolTip("The town or district the weather reports for you")
            form.addRow("Your place:", self.place_field)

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

            from .commands.core import CONTACT_EMAIL

            self.help_row = QWidget()
            help_row = QHBoxLayout(self.help_row)
            help_row.setContentsMargins(0, 0, 0, 0)
            self.feedback_address = QLabel(CONTACT_EMAIL)
            self.feedback_address.setAccessibleName("Feedback address " + CONTACT_EMAIL)
            self.feedback_address.setTextInteractionFlags(
                Qt.TextSelectableByKeyboard | Qt.TextSelectableByMouse)
            self.feedback_address.setToolTip(
                "Select this with the keyboard and copy it with Control C")
            help_row.addWidget(self.feedback_address, 1)
            self.copy_address = QPushButton("&Copy the address")
            self.copy_address.setAccessibleName("Copy the feedback email address " + CONTACT_EMAIL)
            self.copy_address.clicked.connect(self.copy_feedback_address)
            help_row.addWidget(self.copy_address)
            self.write_button = QPushButton("&Write an email")
            self.write_button.setAccessibleName("Open a new email to " + CONTACT_EMAIL)
            self.write_button.setToolTip("Opens your own mail program, with the address filled in")
            self.write_button.clicked.connect(self.write_feedback_email)
            help_row.addWidget(self.write_button)
            form.addRow("Help and feedback:", self.help_row)

            self.privacy_row = QWidget()
            privacy_row = QHBoxLayout(self.privacy_row)
            privacy_row.setContentsMargins(0, 0, 0, 0)
            self.privacy_note = QLabel("What stays on this computer, and what is sent away.")
            self.privacy_note.setWordWrap(True)
            self.privacy_note.setAccessibleName("About the privacy policy")
            privacy_row.addWidget(self.privacy_note, 1)
            self.privacy_button = QPushButton("&Read the privacy policy")
            self.privacy_button.setAccessibleName("Read the privacy policy")
            self.privacy_button.setToolTip("Opens the whole policy here in the app")
            self.privacy_button.clicked.connect(self.show_privacy)
            privacy_row.addWidget(self.privacy_button)
            form.addRow("Privacy policy:", self.privacy_row)

            self.help_note = QLabel("")
            self.help_note.setWordWrap(True)
            self.help_note.setAccessibleName("What just happened")
            form.addRow("", self.help_note)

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
            self.setTabOrder(self.model, self.provider)
            self.setTabOrder(self.provider, self.name)
            self.setTabOrder(self.name, self.role)
            self.setTabOrder(self.role, self.copy_address)
            self.setTabOrder(self.copy_address, self.write_button)
            self.setTabOrder(self.write_button, self.privacy_button)
            self.setTabOrder(self.privacy_button, self.updates)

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

        def copy_feedback_address(self) -> str:
            """Put the feedback address on the clipboard, and say so on the screen."""
            from .commands.core import CONTACT_EMAIL

            worked, said = winutil.copy_text(CONTACT_EMAIL)
            if worked:
                line = "The address is on the clipboard: " + CONTACT_EMAIL
            else:
                line = ("The address could not be copied: " + said + ". It is " + CONTACT_EMAIL
                        + ", and you can select it here with the keyboard.")
            self.help_note.setText(line)
            self.context.emit(line)
            return line

        def write_feedback_email(self) -> str:
            """Ask the desktop to open a new email to the feedback address."""
            from .commands.core import CONTACT_EMAIL

            worked, said = winutil.open_target("mailto:" + CONTACT_EMAIL)
            if worked:
                line = "A new email to " + CONTACT_EMAIL + " is open in your mail program."
            else:
                line = ("No mail program answered, so nothing opened. Write to " + CONTACT_EMAIL
                        + " yourself; the address is above and can be copied.")
            self.help_note.setText(line)
            self.context.emit(line)
            return line

        def show_privacy(self) -> str:
            """The whole policy, inside the window, readable by a screen reader."""
            from .commands.core import _document

            body = _document("PRIVACY.md")
            if not body:
                body = ("The privacy policy text is missing from this copy. Write to the address "
                        "under Help and feedback and it will be sent to you.")
            dialog = TextViewDialog(self, "Privacy policy", body)
            dialog.exec()
            return body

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
            """The same flow as the main window's button, not a message box of its own.

            This button used to say a newer version existed and stop there, with no
            way to get it from the screen he pressed it on, which is the one thing
            he asked not to happen. It now hands over to the window's own check,
            which is the one that can download and install.
            """

            def report_only() -> None:
                # No window behind this screen, so all that can be done is to say
                # what the check found.
                from .commands.core import cmd_update

                result = cmd_update(self.context, [])
                self.context.emit(result.text)
                QMessageBox.information(self, "Check for updates", result.text or "Done.")

            updateflow.open_from_settings(self.parent(), fallback=report_only)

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
                "home_place": self.place_field.text().strip(),
                "role": self.role.currentText().strip(),
                "listen_on_start": self.listen_on_start.isChecked(),
                "microphone_enabled": self.microphone.isChecked(),
                "ai_fallback_provider": ("" if self.fallback.currentText() == "none"
                                         else self.fallback.currentText().strip()),
                "ai_fallback_model": self.fallback_model.text().strip(),
                "stt_engine": HEARING_ENGINES.get(self.hearing_engine.currentText(), "auto"),
                "stt_model": self.hearing_model.currentText().strip() or "small",
                "stt_words": self.hearing_words.text().strip(),
                "stt_device": ("" if self.hearing_device.currentText().strip()
                               == hearing.FIRST_REAL_MICROPHONE
                               else self.hearing_device.currentText().strip()),
                "stt_seconds": int(self.hearing_seconds.value()),
                "stt_api_url": self.stt_url.text().strip(),
                "stt_api_key": self.stt_key.text().strip(),
                "openclaw_hosted_url": self.openclaw_url.text().strip(),
                "openclaw_hosted_key": self.openclaw_key.text().strip(),
                "openclaw_hosted_model": self.openclaw_model.text().strip() or "openclaw",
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
        audio = Signal(object)
        dictated = Signal(object)
        live_words = Signal(str)
        #: The loudness of the room, block by block, coming from the listening
        #: thread to the strip on the window. A signal, because a widget is only
        #: ever touched on the window's own thread.
        live_level = Signal(int)
        #: The sentence as it is being recognised, shown while he is still
        #: speaking so a wrong word is visible before anything is done with it.
        live_partial = Signal(str)
        #: A phrase that was not a command, coming to the window to be answered.
        live_question = Signal(str)
        #: A line spoken from a listening thread: the voice is asked for on that
        #: thread, and only the screen is touched here, where the window lives.
        saying = Signal(str)
        dictated_done = Signal(str)
        #: A command that was run off the window's thread, coming back with its
        #: result so the window can show it.
        answered = Signal(object)
        hearing_said = Signal(str)
        update_ready = Signal(str)
        update_failed = Signal(str)
        update_progress = Signal(str, int)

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

            self.level_label = QLabel("Microphone level: not listening")
            self.level_label.setAccessibleName("Microphone level")
            self.level_label.setAccessibleDescription(
                "How loud the microphone is, from 0 to 100, and the words that were heard.")
            layout.addWidget(self.level_label)

            # The strip that moves with his voice. It is the visible half of the
            # same level the phrase is read from, so it cannot say "hearing you"
            # when the microphone is deaf.
            self.meter = LevelMeter()
            layout.addWidget(self.meter)

            self.hearing_label = QLabel("")
            self.hearing_label.setAccessibleName("Words heard so far")
            self.hearing_label.setAccessibleDescription(
                "The sentence as it is being recognised, before anything is done with it.")
            layout.addWidget(self.hearing_label)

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
            self.dictate_button = QPushButton("D&ictate")
            self.dictate_button.setAccessibleName("Dictate a command")
            self.dictate_button.setAccessibleDescription(
                "Listens once and puts the words in the command field, ready to send when "
                "you are. It says dictated when the words are in, then whether they read "
                "as a command.")
            self.dictate_button.clicked.connect(self.dictate)
            row.addWidget(self.dictate_button)
            self.live_button = QPushButton()
            self.live_button.setCheckable(True)
            self.live_button.setChecked(bool(context.config.get("live_listening", True)))
            self.live_button.clicked.connect(self.toggle_live_listening)
            row.addWidget(self.live_button)
            self.show_live_state("on" if self.live_button.isChecked() else "off")
            self.stop_capture = QPushButton("Sto&p")
            self.stop_capture.setAccessibleName("Stop listening")
            self.stop_capture.setAccessibleDescription(
                "Stops the microphone. What was already heard stays in the command field, "
                "or, in live listening, ends the turn so the next thing you say starts with the name again.")
            self.stop_capture.clicked.connect(self.stop_listening)
            row.addWidget(self.stop_capture)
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

            self.hearing_button = QPushButton("Install &hearing")
            self.hearing_button.setAccessibleName("Install hearing")
            self.hearing_button.setAccessibleDescription(
                "Downloads the speech engine's model so hearing works on this computer "
                "without the Windows recogniser. Says when it is ready.")
            self.hearing_button.clicked.connect(self.install_hearing)
            row.addWidget(self.hearing_button)
            self.updates_button = QPushButton("Check for &updates")
            self.updates_button.setAccessibleName("Check for updates")
            self.updates_button.clicked.connect(self.check_for_updates)
            row.addWidget(self.updates_button)
            self.listen_button = QPushButton("&Microphone off")
            self.listen_button.setAccessibleName("Microphone, on or off")
            self.listen_button.setAccessibleDescription(
                "Switches the microphone on and off. While it is on, what you say is put "
                "in the command field; press Send to run it, or Stop to stop listening.")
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
            # If the microphone is about to open by itself, nothing is said here:
            # he may already be speaking, and the greeting would talk over him.
            # The greeting is shown in the window either way, and spoken when the
            # microphone is not opening by itself.
            opens_by_itself = (hearing.can_listen(context.config)
                               and bool(context.config.get("microphone_enabled", True))
                               and bool(context.config.get("listen_on_start", True)))
            updated = updateflow.updated_since_last_run(context.config.path)
            greeting = (updateflow.done_text(updated) if updated
                        else roles.greeting(context.config))
            if opens_by_itself:
                # Nothing at all is spoken while the microphone is opening by
                # itself, not even the line about the update: he may already be
                # speaking.
                self.show_words(greeting)
            elif updated:
                # One short line, said before the microphone opens, so he learns
                # the update worked without having to look at anything.
                self.say(greeting)
            elif opens_by_itself:
                self.show_words(greeting)
            else:
                self.say(greeting)
                gap = speech.voice_gap(str(context.config.get("speech_voice_language") or ""))
                if gap:
                    self.say(gap)
            # A setup that could not finish leaves its answer beside the settings
            # file, because the copy that started it is gone by then. Saying it
            # here is the difference between a failed update and silence.
            unfinished = updateflow.take_failed_update(context.config.path)
            if unfinished:
                self.show_words(unfinished)
                self.say(unfinished)
            self._listening = False
            self._stop_listening = None
            self._live_on = False
            self._live_stop = None
            self._live_listener = None
            self._live_thread = None
            self.standby_window = None
            self._listen_thread = None
            self._pending = ""
            self._unsure_send = False
            self._pending_line = ""
            self._dictating = False
            self._mic_open = False
            self._last_phrase = ("", 0.0)
            self._busy = ""
            self._blocked_since = 0.0
            self._shutting_down = False
            self.heard.connect(self.handle_heard)
            self.live_words.connect(self.handle_live_words)
            self.live_question.connect(self.handle_live_question)
            self.live_level.connect(self.show_listening_level)
            self.live_partial.connect(self.show_hearing)
            self.saying.connect(self.show_words)
            self.audio.connect(self.handle_audio)
            self.dictated.connect(self.handle_dictated)
            self.answered.connect(self.handle_answered)
            self.hearing_said.connect(self.say)
            self._warned_fallback = False
            self.update_ready.connect(self.finish_update)
            self.update_failed.connect(self.update_went_wrong)
            self.update_progress.connect(self.show_update_progress)
            self._update_thread = None
            # "An answer is being spoken": set while the voice is talking and
            # cleared once it has finished. It is made here, unset, and every
            # microphone loop reads this one object, so no loop can ever wait on
            # an event that nothing sets.
            self._answering = threading.Event()
            self._announced = set()
            # A record of any freeze: a window that stops answering is
            # written down with what was running, so the next report is a fact
            # and not a guess.
            self._watchdog = watchdog.Watchdog(
                path_of=lambda: applog.log_path(applog.folder_for(self.context.config)),
                what=lambda: self._busy)
            self._watchdog.start()
            self._beat = QTimer(self)
            self._beat.timeout.connect(self._watchdog.beat)
            self._beat.start(500)
            try:
                from . import applog

                applog.started(applog.folder_for(self.context.config), __version__)
            except Exception:
                pass
            live_wanted = (bool(context.config.get("live_listening", True))
                           and hearing.can_listen(context.config)
                           and not self._shutting_down)
            # One loop owns the microphone, never two. When live listening is on it
            # is the live loop; the press-to-talk loop would hear the same words and
            # answer them a second way.
            if opens_by_itself and not live_wanted:
                self.start_listening(quiet=True)
            # Last, once everything it touches exists: this is how it works now,
            # so it is already listening when the window opens. It waits for the
            # name, so the microphone is not open yet and one short line about it
            # cannot talk over him.
            # The button says what is actually true here, which is not always what
            # the setting says: a machine that cannot listen is not listening.
            self.show_live_state("on" if self._live_on else "off")
            if live_wanted:
                self.start_live_listening(announce=False)
                if not opens_by_itself:
                    self.say("Live listening is on. Say a command when you want me.")

        def start_listening(self, quiet: bool = False) -> None:
            """Open the microphone, with the best engine this machine has.

            quiet means it opened by itself, so nothing is said about it: he may
            already be talking, and an announcement would talk over him.
            """
            import threading

            if self._listening or self._shutting_down:
                return
            if getattr(self, "_live_on", False):
                # Live listening owns the microphone. A second loop hears the same
                # words and does the other thing with them: it puts them in the
                # command field and asks him to press Enter, and it speaks its
                # "not sure" line over him while he is still talking.
                return
            self._listening = True
            self._stop_listening = threading.Event()
            self.listen_button.setText("Microphone &on")
            self.level_label.setText("Microphone level: listening")
            # Nothing is said here, whether he pressed the button or it opened
            # by itself: he presses the button in order to speak, so a line
            # spoken now is a line spoken over him.
            self.show_words(listening.describe_step("open"))
            if not quiet:
                self.show_words(hearing.describe(self.context.config))
            stop = self._stop_listening

            def loop() -> None:
                empty = 0
                while not stop.is_set():
                    # Never open the microphone while it is speaking: an open
                    # microphone during the answer records the assistant's own
                    # voice, and the next turn would be its words, not his.
                    self.wait_for_the_answer(60.0)
                    if stop.is_set():
                        break
                    self._mic_open = True
                    try:
                        result = hearing.hear(self.context.config)
                    finally:
                        # Converted, so the microphone is closed again before
                        # anything is said or done with the words.
                        self._mic_open = False
                    if stop.is_set():
                        break
                    if result.error:
                        self.audio.emit(result)
                        break
                    if not result.ok:
                        # Silence is not a fault: the microphone stays open and
                        # nothing is said about it, because a quiet room needs no
                        # announcement. A microphone that is really gone answers
                        # with an error above, not with silence.
                        empty += 1
                        if empty >= listening.MAX_EMPTY:
                            self.heard.emit("<silent>")
                            break
                        continue
                    empty = 0
                    if listening.is_stop(result.text):
                        self.heard.emit("<stop>")
                        break
                    if getattr(self, "_unsure_send", False) and listening.is_yes(result.text):
                        # He answered the doubtful phrase out loud. The words are
                        # already in the field; a yes from the microphone runs
                        # them, so no Enter is needed to confirm.
                        self.heard.emit("<yes>")
                        continue
                    self.audio.emit(result)
                self._listening = False

            self._listen_thread = threading.Thread(target=loop, daemon=True)
            self._listen_thread.start()

        def wait_for_the_answer(self, seconds: float = 60.0) -> None:
            """Wait only while an answer is actually being spoken.

            The event means "the voice is talking", so it is set while the answer
            plays and cleared once it has finished. Waiting on it while it is
            clear is waiting for something that is never coming: that is what
            kept the microphone shut - for ever in the press-to-talk loop, and
            for a minute at a time in live listening. Bounded, so an answer that
            never arrives still lets the microphone open.
            """
            event = getattr(self, "_answering", None)
            if event is not None and event.is_set():
                event.wait(seconds)

        def hold_the_microphone(self) -> None:
            """Keep the microphone closed while the answer and the invitation are said."""
            if self._answering is not None:
                self._answering.set()

        def let_the_microphone_open_again(self) -> None:
            """Open it again only once the voice has finished, never before."""
            import threading

            def afterwards() -> None:
                self.context.speaker.wait(30.0)
                if self._answering is not None:
                    self._answering.clear()

            threading.Thread(target=afterwards, name="assistant-mic-again", daemon=True).start()

        def confirm_unsure(self) -> None:
            """A spoken yes for a doubtful phrase: run what is in the field.

            The same work Send does with the same words, so the two answers to
            "I am not sure of that one" behave alike.
            """
            if not self._unsure_send or self._shutting_down:
                return
            line = (getattr(self, "_pending_line", "") or "").strip()
            self._unsure_send = False
            self._pending_line = ""
            if not line:
                return
            self.show_words("Running it: " + line)
            self.hold_the_microphone()
            self.start_command(line)
            self.let_the_microphone_open_again()

        def stop_listening(self) -> None:
            """Close the microphone at once, release it, and say so.

            In live listening this ends the turn that is open: the microphone
            shuts and the mode goes back to waiting for the name, still on.
            """
            listener = getattr(self, "_live_listener", None)
            if listener is not None and self._live_on:
                listener.stop_turn()
            if self._stop_listening is not None:
                self._stop_listening.set()
            self._listening = False
            thread = self._listen_thread
            if (thread is not None and thread.is_alive()
                    and thread is not threading.current_thread()):
                thread.join(3.0)
            self._listen_thread = None
            if not self._shutting_down:
                self.listen_button.setText("&Microphone off")
                self.level_label.setText("Microphone level: not listening")
                self.show_words(listening.describe_step("closed"))

        def toggle_listening(self) -> None:
            if self._listening:
                self.stop_listening()
            else:
                self.start_listening()

        def _same_phrase_again(self, words: str) -> bool:
            """Whether these are the same words again, said seconds apart.

            A phrase is run once. The same words arriving again within a few
            seconds are the microphone picking up the assistant's own voice, or
            the same capture arriving twice, and running them again is how
            "open Word" once became Word, Word, Word.
            """
            import time

            text = " ".join((words or "").split()).lower()
            if not text:
                return False
            now = time.monotonic()
            last_text, last_at = getattr(self, "_last_phrase", ("", 0.0))
            if text == last_text and (now - last_at) < 3.0:
                return True
            self._last_phrase = (text, now)
            return False

        def toggle_live_listening(self, on: bool = False) -> None:
            """The switch for live listening: off by default, and his to turn on."""
            if self._shutting_down:
                return
            if on and not self._live_on:
                self.start_live_listening()
            elif not on and (self._live_on or self.action_live.isChecked()):
                # Turning it off must work even when the loop never started here,
                # so the switch and the setting agree with what is on screen.
                self.stop_live_listening()

        def start_live_listening(self, announce: bool = True) -> None:
            """Wait for the name, then listen: it answers when he stops, and goes on.

            This is how the assistant works now, not a mode he has to find: the
            name opens it, he speaks, it answers as soon as he stops, and the
            microphone opens again by itself with the one word Listening. It ends
            on the word stop or the Stop button, and the mode goes back to
            waiting for the name.
            """
            import threading

            from . import listening as listening_module

            if self._live_on or self._shutting_down:
                return
            self._live_on = True
            self._live_stop = threading.Event()
            self.action_live.setChecked(True)
            self.show_live_state("on")
            self.context.config.set("live_listening", True)
            self.context.config.save()
            if announce:
                self.say("Live listening is on. Say a command, or the name and then a "
                         "question. It answers as soon as you stop, and keeps listening "
                         "until you say stop.")
            stop = self._live_stop

            def hear():
                # Listen over the answer rather than waiting for it to finish:
                # that is what lets him interrupt it. What keeps the answer out
                # of the microphone is the same test that keeps the screen reader
                # out of it, block by block, while the answer plays.
                if stop.is_set():
                    return None
                try:
                    return hearing.hear(
                        self.context.config,
                        interrupt=self.stop_the_answer,
                        # Live listening reads the sentence as it arrives: the
                        # phrase ends when the reading stops changing, the strip
                        # on the window shows the room, and the words appear on
                        # the screen while he is still speaking.
                        quick=True,
                        on_level=lambda level: self.live_level.emit(int(level)),
                        on_partial=lambda words: self.live_partial.emit(words),
                        # Closing the window stops the recording at once, so the
                        # loop cannot start another voice after the voice has
                        # been shut down.
                        should_stop=lambda: stop.is_set() or self._shutting_down)
                finally:
                    self._mic_open = False

            def act(words: str) -> None:
                # Hold the microphone here, on the listening thread, before the
                # words cross to the window: the window answers as soon as it
                # gets them, and the loop must already be waiting by then.
                self.live_turn_answering()
                self.note_live_turn(words)
                self.live_words.emit(words)

            def answer(words: str) -> None:
                # A phrase that is not a command is a question, and the model
                # answers it. The hold is the same: the microphone stays shut
                # until the answer has been said.
                self.live_turn_answering()
                self.note_live_turn(words)
                self.live_question.emit(words)

            self._live_listener = live.LiveListener(
                name=str(self.context.config.get("assistant_name") or ""),
                # The door stays open after an answer, which is the whole point of
                # live listening: he talks, it answers, he talks again.
                keep_listening=True)
            self._live_listener.start()
            session = live.LiveSession(
                self._live_listener, hear=hear, act=act, answer=answer,
                stop=lambda: stop.is_set() or self._shutting_down,
                # Without this the line was built and then never given to anything
                # that speaks: the tests passed because they hand in their own.
                say=self.say_from_a_thread,
                wake_line=style.wake_line(self.context.config),
                # The microphone waits for the line to finish, so it never talks
                # over the command it has just asked for.
                after_say=lambda: self.context.speaker.wait(6.0),
                # Nothing is said as the microphone opens again: in a
                # conversation it would cost a second of every turn and talk
                # over the answer he is still thinking about.
                cue="",
                is_stop=listening_module.is_stop,
                # The sleep phrase: the window goes away first, and the words
                # come after it. Saying the name brings it back.
                sleep=self.go_to_standby,
                woke=self.come_back)
            self._live_thread = threading.Thread(target=session.run, daemon=True,
                                                 name="AIO live listening")
            self._live_thread.start()
            self.ensure_streaming_hearing()
            self.warm_the_hearing()

        def warm_the_hearing(self) -> None:
            """Read both ears in now, so the first sentence is not the slow one.

            A model is read from disk the first time it is used, and on a cold
            start that reading is longer than the sentence it would otherwise
            happen during. It runs in the background: nothing waits for it, and a
            machine with neither ear carries on exactly as before.
            """
            import os

            if os.environ.get("AIO_NO_MODEL_DOWNLOAD"):
                return
            config = self.context.config

            def warm() -> None:
                try:
                    hearing.prewarm(config)
                except Exception:
                    pass

            threading.Thread(target=warm, name="assistant-hearing-warm",
                             daemon=True).start()

        def note_live_turn(self, words: str) -> None:
            """One line in the log: the time from the end of his sentence to the act.

            That is the delay he feels, written down rather than argued about, so
            the next build can be measured against this one on his own machine.
            """
            import time

            ended = getattr(hearing, "LAST_PHRASE_ENDED", None)
            if ended is None:
                return
            try:
                applog.record(applog.folder_for(self.context.config), "live_turn",
                              to_action=round(time.monotonic() - float(ended), 3),
                              words=words[:80])
            except Exception:
                pass

        def ensure_streaming_hearing(self) -> None:
            """Fetch the streaming Hindi model once, in the background.

            It is about 28 MB, and until it is here the app hears exactly as it
            did before, so nothing waits for it and nothing fails without it.
            """
            import os

            from . import streaming

            if os.environ.get("AIO_NO_MODEL_DOWNLOAD"):
                # The tests never reach the network, and a test that started a
                # 28 MB download would be slow and would leave a thread behind.
                return
            ready, _why = streaming.available()
            if not ready or streaming.installed(self.context.config):
                return

            def fetch() -> None:
                line = streaming.download(self.context.config)
                if "ready" not in line.lower():
                    # A failure is worth a line he can find; success changes
                    # nothing he has to do, so it says nothing.
                    self.saying.emit(line)

            threading.Thread(target=fetch, name="assistant-streaming-model",
                             daemon=True).start()

        def stop_live_listening(self, quiet: bool = False) -> None:
            if not self._live_on and not self.action_live.isChecked():
                return
            self._live_on = False
            if self._live_stop is not None:
                self._live_stop.set()
            if self._live_listener is not None:
                self._live_listener.stop()
            self.action_live.setChecked(False)
            self.show_live_state("off")
            try:
                self.context.config.set("live_listening", False)
                self.context.config.save()
            except Exception:
                pass
            if not quiet:
                self.say("Live listening is off.")

        def _microphone_is_open(self) -> None:
            self._mic_open = True

        def _microphone_is_shut(self) -> None:
            self._mic_open = False

        def handle_live_words(self, words: str) -> None:
            """One command that came through the door: run it as if he had typed it.

            It is run, not put in the field: the end of his speech is the Send.
            """
            if self._shutting_down or not words.strip():
                return
            self.live_turn_answering()
            self.start_command(words)

        def handle_live_question(self, words: str) -> None:
            """A phrase that is not a command: the model answers it, out loud.

            It goes through the chat command, which keeps the conversation, so a
            question can follow on from the last one - "and the second one?" -
            the way a conversation does. It is the same model, the same store and
            the same spoken answer as a typed chat, so there is one way for a
            question to be answered, not two.
            """
            if self._shutting_down or not words.strip():
                return
            self.live_turn_answering()
            if not str(self.context.config.get("ai_model") or "").strip():
                # One short line, said aloud. The catalogue of models is right in
                # a typed answer and unlistenable in a spoken one.
                self.answered.emit(Result(
                    ok=False,
                    text="No AI model is set up yet, so there is no answer to give.",
                    speak="No AI model is set up yet, so I cannot answer questions. "
                          "Say settings to choose one."))
                return
            self.start_command("chat " + words)

        def show_listening_level(self, level: int) -> None:
            """One block of the microphone, as the strip and the line show it."""
            try:
                value = max(0, min(100, int(level or 0)))
            except (TypeError, ValueError):
                value = 0
            self.meter.setLevel(value)
            # A level only arrives while something is listening, so there is
            # nothing to guard here: what the strip shows is the microphone.
            if value >= 12:
                self.level_label.setText("Microphone level: " + str(value)
                                         + " out of 100, hearing you")
            else:
                self.level_label.setText("Microphone level: " + str(value)
                                         + " out of 100, listening")

        def show_live_state(self, state: str = "") -> None:
            """Say, in words, whether live listening is on - on the button itself.

            The state is in the button's own name, not in its colour: a screen
            reader reads "Live listening, on" or "Live listening, off", so it is
            the same answer whether he looks or listens. The words on the button
            change with it, so it is obvious without a screen reader too. It is
            set from one place, so the button cannot disagree with the mode -
            including when the app changes it by itself, going to standby or
            coming back.
            """
            wanted = (state or ("on" if self._live_on else "off")).strip().lower()
            if wanted == "asleep":
                words = "Live listening: on, asleep"
                spoken = "Live listening, on, asleep"
            elif wanted == "on":
                words = "Live listening: on"
                spoken = "Live listening, on"
            else:
                words = "Live listening: off"
                spoken = "Live listening, off"
            self.live_button.setChecked(wanted != "off")
            self.live_button.setText(words)
            self.live_button.setAccessibleName(spoken)
            self.live_button.setToolTip(words)
            self.live_button.setAccessibleDescription(
                words + ". " + ("Say a command and it answers as soon as you stop talking. "
                                "Press this to turn live listening off."
                                if wanted != "off" else
                                "Nothing is listening. Press this to turn live listening on."))

        def show_hearing(self, words: str) -> None:
            """The sentence as it is being recognised, before anything is done."""
            line = " ".join((words or "").split())
            self.hearing_label.setText("Hearing: " + line if line else "")

        def go_to_standby(self) -> None:
            """Away first, then the words: the interface collapses to a ring.

            The order is the whole point of the fast path he asked for: the
            window is gone before anything is said about it, so what he hears is
            a thing that has already happened rather than a promise.
            """
            if self._shutting_down:
                return
            try:
                if self.standby_window is None:
                    self.standby_window = StandbyWindow(roles.name_of(self.context.config))
                self.standby_window.show()
                self.standby_window.raise_()
                self.hide()
            except Exception:
                pass
            self.hearing_label.setText("")
            self.meter.setLevel(0)
            self.level_label.setText("Microphone level: in standby")
            self.show_live_state("asleep")
            self.say("Going into standby mode. Say the name to bring me back.")

        def come_back(self) -> None:
            """The name was said while it was asleep: the window comes back."""
            asleep = self.standby_window is not None and self.standby_window.isVisible()
            try:
                if self.standby_window is not None:
                    self.standby_window.hide()
                if asleep or not self.isVisible():
                    self.show()
                    self.raise_()
                    self.activateWindow()
            except Exception:
                pass
            if asleep:
                self.level_label.setText("Microphone level: listening")
                self.show_live_state("on")
                self.say("I am here.")

        def stop_the_answer(self) -> None:
            """He talked over the answer: stop the voice where it is, and listen.

            This is the whole of barge-in on this side. The answer is a child
            process reading a sentence, so stopping it is stopping that process:
            it stops mid-word, not at the end of the sentence. Then the
            microphone is his, and what he said is the next turn.
            """
            from . import speech

            try:
                speech.stop_sound()
            except Exception:
                pass
            try:
                self.context.speaker.stop()
            except Exception:
                pass
            # The answer is no longer being spoken, so nothing is holding the
            # microphone shut, and the app must not speak again until he is done.
            self._mic_open = True
            event = getattr(self, "_answering", None)
            if event is not None:
                event.clear()

        def live_turn_answering(self) -> None:
            """Hold the microphone shut while the answer to a live turn is spoken."""
            self._answering.set()
            # The sentence has been read: the line that showed it being worked
            # out has done its job, and leaving it there would read as though it
            # were still hearing the same thing.
            self.hearing_label.setText("")

        def live_turn_answered(self) -> None:
            """The answer has been said: let the listening loop open the microphone again."""
            import threading

            event = getattr(self, "_answering", None)
            if event is None:
                return

            def afterwards() -> None:
                self.context.speaker.wait(30.0)
                event.clear()

            threading.Thread(target=afterwards, name="assistant-live-again",
                             daemon=True).start()

        def handle_heard(self, words: str) -> None:
            """One phrase from the microphone, handled in the window's own thread."""
            if self._shutting_down:
                return
            if words == "<stop>":
                self.stop_listening()
                return
            if words == "<yes>":
                self.confirm_unsure()
                return
            if words == "<silent>":
                self.show_words(listening.describe_step("silent"))
                self.listen_button.setText("S&tart listening")
                self.level_label.setText("Microphone level: not listening")
                return
            # His words are shown, not spoken back to him: saying "I heard: ..."
            # before every answer doubles what he has to listen to. The words
            # are spoken only when the app is unsure of them.
            if self._same_phrase_again(words):
                self.show_words("Those were the same words again, so nothing was run twice.")
                return
            self.show_words(listening.describe_step("heard", words))
            self.start_command(words)

        def handle_audio(self, result) -> None:
            """One measured phrase: the level, the words, and whether to act on them."""
            if self._shutting_down:
                return
            self.level_label.setText("Microphone level: " + str(int(result.level))
                                     + " out of 100")
            if not result.ok:
                # Nothing is said about a phrase that did not come through:
                # he is in the middle of speaking, and a line here is the
                # "I do not hear that" that talks over him.
                line = "That phrase did not come through."
                if result.error:
                    line += " " + result.error
                self.show_words(line)
                self.listen_button.setText("S&tart listening")
                self.level_label.setText("Microphone level: not listening")
                return
            words = result.text.strip()
            self._unsure_send = bool(result.unsure)
            self._pending_line = words if result.unsure else ""
            self.show_words(result.describe())
            if result.unsure:
                # A doubtful phrase is read back and asked about, and nothing
                # runs until he says yes. It is held here, in memory, and it is
                # deliberately not put in the command field: words sitting in
                # that field look to him like the app heard him and then ignored
                # him, which is the worst thing it can do to someone who cannot
                # see the screen. Saying nothing else makes it discard the doubt.
                self.show_words("I am not sure of that one, so it was not run: " + words)
                self.say("I heard: " + words + ". I am not sure of that one, so I have not "
                         "run it. Say yes to run it, or say it again.")
                return
            self.command.clear()
            if self._same_phrase_again(words):
                self.show_words("Those were the same words again, so nothing was run twice.")
                return
            self.show_words("I heard: " + words)
            announcement = getattr(result, "announcement", "") or ""
            if isinstance(announcement, str) and announcement:
                # A word was put right before acting. He hears which command it
                # took, so a correction is never silent.
                self.show_words(announcement)
                self.say(announcement)
            self.hold_the_microphone()
            self.start_command(words)
            # The words have run, so the field is emptied: pressing Send would
            # otherwise run the same phrase a second time.
            self.command.clear()
            # The microphone is held closed until the answer has finished
            # being said, then it opens again by itself. Nothing is said about
            # that between turns: it opens in silence, which is what he asked
            # for twice.
            self.let_the_microphone_open_again()

        def dictate(self) -> None:
            """Listen once, put the words in the command field, and let him send them.

            The live turn is live listening itself now, so this stays the one
            press that puts words in the field where he can check them.
            """
            if self._dictating or self._shutting_down:
                return
            if getattr(self, "_live_on", False):
                # Two captures on one microphone is exactly the fault that made
                # it answer twice and talk over him. Live listening is already
                # listening, so this button says how to use it instead.
                self.say("Live listening is already listening. Say the command, and I "
                         "will run it.")
                return
            if self._listening:
                self.stop_listening()
            self._dictating = True
            self.dictate_button.setEnabled(False)
            self.level_label.setText("Microphone level: listening for one command")
            # Nothing is spoken here: the voice is stopped and switched off for
            # as long as the microphone is open, so it cannot talk over him.
            self.show_words("Listening for one command. Nothing will be spoken until "
                            "your words are in the command field.")

            def work() -> None:
                # Hold, hear, convert, hold the words: the microphone is closed
                # again before the text goes anywhere near a command. While it
                # is open the voice says nothing, by the same rule as the
                # listening loop.
                self._mic_open = True
                try:
                    result = dictation.capture(self.context, mic=self)
                finally:
                    self._mic_open = False
                self.dictated.emit(result)

            threading.Thread(target=work, daemon=True).start()

        def handle_dictated(self, result) -> None:
            """The words from one Dictate press, in the command field, ready to check."""
            self._dictating = False
            self.dictate_button.setEnabled(True)
            self.level_label.setText("Microphone level: " + str(int(result.level))
                                     + " out of 100")
            if not result.ok:
                self.show_words(result.describe())
                self.say(dictation.NOTHING_HEARD)
                return
            words = result.text.strip()
            self.command.setText(words)
            self.command.setFocus()
            self.command.selectAll()
            # The pane says the words and, when the engine was unsure, that it was
            # unsure: in words, not as a sureness figure.
            self.show_words(dictation.pane_line(words, result.unsure))
            # The beep already said the words arrived. One word says where they
            # are, and then one line: "corrected" when they read as a command,
            # the doubt when the engine was not sure of them, and the one thing
            # that is wrong when they read as nothing. Nothing tells him to press
            # Enter, because he sends when he is ready.
            self.say(dictation.DICTATED)
            self.say(dictation.self_check(words, unsure=result.unsure))

        def install_hearing(self) -> None:
            """Download the hearing engine's model, without a command line."""
            if self._shutting_down:
                return
            if hearing.engine_present() and hearing.microphone_present():
                self.say("The hearing engine is already installed. "
                         + hearing.describe(self.context.config))
                return
            self.say(hearing.engine_missing_message()
                     or "Downloading the hearing engine's model now.")
            self.hearing_button.setEnabled(False)
            config = self.context.config

            def report(line: str) -> None:
                self.hearing_said.emit(line)

            def work() -> None:
                try:
                    said = hearing.install_engine(config, progress=report)
                except Exception as exc:
                    said = "The hearing engine could not be installed: " + str(exc)
                self.hearing_said.emit(said)
                self.hearing_button.setEnabled(True)

            threading.Thread(target=work, daemon=True).start()

        def shutdown(self) -> None:
            """Stop everything this window started, so nothing of ours is left."""
            if self._shutting_down:
                return
            self._shutting_down = True
            try:
                self.stop_listening()
            except Exception:
                pass
            thread = self._listen_thread
            if (thread is not None and thread.is_alive()
                    and thread is not threading.current_thread()):
                thread.join(3.0)
            self._listen_thread = None
            try:
                self.stop_live_listening(quiet=True)
            except Exception:
                pass
            live_thread = getattr(self, "_live_thread", None)
            if (live_thread is not None and live_thread.is_alive()
                    and live_thread is not threading.current_thread()):
                # The live turn may be inside a hearing call right now. Wait for
                # it to come back before the children are stopped, or it starts
                # another one after they are.
                live_thread.join(3.0)
            try:
                self.context.speaker.stop()
                self.context.speaker.close()
            except Exception:
                pass
            try:
                self.context.timers.cancel_all()
            except Exception:
                pass
            update_thread = self._update_thread
            if (update_thread is not None and update_thread.is_alive()
                    and update_thread is not threading.current_thread()):
                update_thread.join(2.0)
            try:
                proc.shutdown_children(3.0)
            except Exception:
                pass

        def closeEvent(self, event) -> None:
            """Close means gone: no listening, no voice, no child process, no window."""
            self.shutdown()
            event.accept()
            app = QApplication.instance()
            if app is not None:
                app.quit()

        # ---------------------------------------------------------------- menu
        def _build_menu(self) -> None:
            # The three menus are kept on the window: PySide6 6.5 deletes a menu
            # whose only reference is a local variable, and the menu bar then
            # loses it. Keeping them makes every Qt version behave the same.
            self.file_menu = self.menuBar().addMenu("&File")
            file_menu = self.file_menu
            self.action_updates = QAction("Check for &updates", self)
            self.action_updates.setShortcut(QKeySequence("Ctrl+U"))
            self.action_updates.triggered.connect(self.check_for_updates)
            file_menu.addAction(self.action_updates)
            self.action_quit = QAction("&Quit", self)
            self.action_quit.setShortcut(QKeySequence("Ctrl+Q"))
            self.action_quit.triggered.connect(self.close)
            file_menu.addAction(self.action_quit)

            self.settings_menu = self.menuBar().addMenu("&Settings")
            settings_menu = self.settings_menu
            self.action_settings = QAction("&Settings…", self)
            self.action_settings.setShortcut(QKeySequence("Ctrl+,"))
            self.action_settings.triggered.connect(self.open_settings)
            settings_menu.addAction(self.action_settings)
            self.action_voice = QAction("&Voice on or off", self)
            self.action_voice.setShortcut(QKeySequence("Ctrl+Shift+V"))
            self.action_voice.triggered.connect(self.toggle_voice)
            settings_menu.addAction(self.action_voice)
            self.action_dictate = QAction("&Dictate a command", self)
            self.action_dictate.setShortcut(QKeySequence("Ctrl+Shift+D"))
            self.action_dictate.triggered.connect(self.dictate)
            settings_menu.addAction(self.action_dictate)
            self.action_microphone = QAction("&Microphone on or off", self)
            self.action_microphone.setShortcut(QKeySequence("Ctrl+M"))
            self.action_microphone.triggered.connect(self.toggle_microphone)
            settings_menu.addAction(self.action_microphone)
            self.action_read_all = QAction("&Read every setting", self)
            self.action_read_all.setShortcut(QKeySequence("Ctrl+R"))
            self.action_read_all.triggered.connect(self.read_every_setting)
            settings_menu.addAction(self.action_read_all)

            self.action_live = QAction("&Live listening", self)
            self.action_live.setCheckable(True)
            self.action_live.setChecked(bool(self.context.config.get("live_listening")))
            self.action_live.setStatusTip("Waits for the name, then listens: it answers as "
                                          "soon as you stop and keeps listening until you "
                                          "say stop. On by default.")
            self.action_live.triggered.connect(self.toggle_live_listening)
            settings_menu.addAction(self.action_live)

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

            self.help_menu = self.menuBar().addMenu("&Help")
            help_menu = self.help_menu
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
            """Show words, and speak them only when the microphone is closed.

            One rule, in one place: while the microphone is open nothing is
            spoken at all. A person cannot hear the assistant over their own
            voice, and every line spoken while it listens is a line that talks
            over him. So the words always go on the screen, and the voice waits
            until the microphone is closed.
            """
            self.show_words(words)
            if getattr(self, "_mic_open", False):
                return
            self.context.speaker.say(words)

        def say_from_a_thread(self, words: str) -> None:
            """Say one line from a listening thread, and put it on the screen.

            The voice is safe to ask from any thread; a widget is not, so the
            screen gets the words through a signal instead of being touched here.
            """
            self.context.speaker.say(words)
            self.saying.emit(words)

        def show_words(self, words: str) -> None:
            self.answers.append(words)

        def run_typed_command(self) -> None:
            """Run what is in the command field. Send also ends a capture in progress."""
            line = self.command.text().strip()
            if not line:
                return
            if self._listening:
                self.stop_listening()
            if self._unsure_send:
                self._unsure_send = False
                pending = (getattr(self, "_pending_line", "") or "").strip()
                self._pending_line = ""
                if pending and pending.lower() == line.lower():
                    self.say("I am not sure I heard that correctly. Press Send again to run it, "
                             "or correct the words first.")
                    return
            self.command.clear()
            # Through the runner, so a command that talks to the network cannot
            # stop the window drawing and leave him with "not responding".
            self.start_command(line)

        def start_command(self, line: str) -> None:
            """Run one line without ever blocking the window for long.

            A command that talks to the network or a model can take seconds, and
            a window that stops drawing for that long is a window Windows calls
            "not responding", which a person who cannot see it has no way to
            read as merely busy. So those commands run on their own thread and
            come back through a signal; everything else runs here, where it can
            still ask him a question.
            """
            import threading
            import time

            from .registry import parse_line

            name = ""
            try:
                name, _args, _raw = parse_line(line)
            except Exception:
                name = ""
            command = registry.get(name) if name else None
            slow = bool(getattr(command, "slow", False))
            self.show_words("Working on it: " + line)
            self.setWindowTitle(self.windowTitle().split(" - ")[0] + " - working")
            self._busy = line
            self._blocked_since = time.monotonic()
            self.repaint()
            if not slow:
                try:
                    self.run_command(line)
                finally:
                    self._busy = ""
                    self.setWindowTitle(self.windowTitle().split(" - ")[0])
                # A command that answers on this thread never goes through
                # handle_answered, so the live turn is finished here. Without
                # this the microphone stays shut for ever after the first quick
                # command, which is what "open word" is.
                event = getattr(self, "_answering", None)
                if getattr(self, "_live_on", False) and event is not None and event.is_set():
                    self.live_turn_answered()
                return

            def work() -> None:
                from .cli import run_line

                try:
                    result = run_line(line, self.context)
                except Exception as exc:  # a command must never kill the window
                    result = Result(ok=False, text="That could not be run: " + str(exc))
                self.answered.emit(result)

            threading.Thread(target=work, name="assistant-command", daemon=True).start()

        def handle_answered(self, result) -> None:
            """A command that ran off this thread has come back."""
            self._busy = ""
            self.setWindowTitle(self.windowTitle().split(" - ")[0])
            if getattr(result, "text", ""):
                self.show_words(result.text)
            if getattr(result, "spoken", ""):
                # Through say(), so nothing is spoken while the microphone is
                # open: silence from the app while he talks is the rule.
                self.say(result.spoken)
            if getattr(result, "exit_requested", False):
                self.close()
            # The microphone, if it was open, is opened again by its own path.
            if self._listening and self._stop_listening is not None \
                    and not self._stop_listening.is_set():
                self.let_the_microphone_open_again()
            if getattr(self, "_live_on", False):
                self.live_turn_answered()

        def run_command(self, line: str) -> Result:
            """Run one line exactly as the console would.

            It goes through the console's own run_line, so the two spoken
            announcements and the slow-command line are the same in the window
            as they are in the console: one way of speaking, not two.
            """
            from .cli import run_line

            result = run_line(line, self.context)
            if result.text:
                self.show_words(result.text)
            if result.spoken and not getattr(self, "_mic_open", False):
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
            if on and getattr(self, "_live_on", False):
                # Live listening already owns the microphone; starting the other
                # loop would hear the same words and answer them twice.
                self.say("Live listening is on, so the microphone is already listening.")
                return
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
            """Check, then say one of four things plainly: none, an update, the page, or a failure.

            The check itself is in the flow, not here: this only decides how to show
            what the flow found, so the settings screen can use the same flow.
            """
            outcome = updateflow.check()
            self._update_outcome = outcome
            if outcome.sentence:
                self.show_words(outcome.sentence)
            self.update_dialog = UpdateDialog(self, outcome.state, outcome.sentence,
                                              outcome.version)
            self.update_dialog.install_button.clicked.connect(self._install_from_dialog)
            self.update_dialog.page_button.clicked.connect(self._open_release_page)
            self.update_dialog.close_button.clicked.connect(self.update_dialog.close)
            self.update_dialog.show()
            self.context.speaker.say(outcome.sentence)

            if outcome.state == "none":
                return
            if outcome.state in ("page", "error"):
                # A Mac or a Linux copy cannot swap itself out from inside the
                # window, so the page is offered instead of a download that could
                # never be run from here. A failed check has nothing to offer either.
                self.say(outcome.sentence)
                return
            self.say(outcome.sentence + " Press Download and install to get it, or Close to leave it "
                                       "for later.")

        def keyPressEvent(self, event) -> None:
            """Enter presses the focused button, the same as Space does."""
            if event.key() in (Qt.Key_Return, Qt.Key_Enter):
                widget = self.focusWidget()
                if isinstance(widget, QPushButton):
                    widget.click()
                    return
            super().keyPressEvent(event)

        def _install_from_dialog(self) -> None:
            """The person asked for the update: download it, showing real progress."""
            import threading

            self.say("Downloading the new version now. The window stays usable while it "
                     "downloads.")
            self._announced = set()
            self._update_thread = threading.Thread(target=self._fetch_update, daemon=True)
            self._update_thread.start()

        def _open_release_page(self) -> None:
            opened, said = winutil.open_target(updates.RELEASES_PAGE)
            self.say(said if opened else "The page did not open: " + said
                     + ". The address is " + updates.RELEASES_PAGE)

        def _update_progress(self, written: int, expected: int) -> None:
            """Show how far the download has got, and say it at wide steps.

            This runs on the download's own thread, so it only sends a signal
            and never touches the window: a window is drawn by the thread that
            made it, and a dialog changed from here is how a download turns
            into a window that stops answering and never finishes.
            """
            percent = int(written * 100 / expected) if expected else -1
            text = updateflow.progress_text(written, expected)
            self.update_progress.emit(text, percent)
            said = updateflow.announcement(written, expected, self._announced)
            if said:
                self.hearing_said.emit(said)

        def show_update_progress(self, text: str, percent: int) -> None:
            """The window's own thread: put one progress line on the dialog."""
            dialog = getattr(self, "update_dialog", None)
            if dialog is not None:
                dialog.show_progress(text, percent)

        def _fetch_update(self) -> None:
            """Background thread: download this computer's file and install it.

            The work is the flow's, so this thread only turns the answer into one
            of the two signals the window already knows how to show.
            """
            planned = getattr(self, "_update_outcome", None)
            if planned is None:
                self.update_failed.emit("there is nothing to install")
                return
            done = updateflow.install(planned, progress=self._update_progress,
                                      result_path=updateflow.result_path(
                                          self.context.config.path))
            if done.state == "failed":
                self.update_failed.emit(done.detail or done.sentence)
                return
            self.update_ready.emit(done.sentence)

        def finish_update(self, said: str) -> None:
            """The setup is running: say so, then close so it can replace this copy."""
            text = updateflow.installing_text()
            dialog = getattr(self, "update_dialog", None)
            if dialog is not None:
                dialog.show_installing(text)
            self.say(text)
            # The installer replaces this copy's own file, so this copy has to be
            # gone for that to happen; it starts the new one as it finishes.
            QTimer.singleShot(2500, self.close)

        def update_went_wrong(self, reason: str) -> None:
            dialog = getattr(self, "update_dialog", None)
            if dialog is not None:
                dialog.show_failed(reason)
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
                # The name he just gave it is the name it answers to now, without
                # closing and opening the window: the listening loop holds its own
                # copy, and a stale copy is a name he would have to say twice.
                if getattr(self, "_live_listener", None) is not None:
                    self._live_listener.name = str(
                        self.context.config.get("assistant_name") or "").strip()
                if problems:
                    self.say("Some settings could not be saved: " + "; ".join(problems))
                else:
                    self.say("Settings saved.")

    def build_context_for_window(config: Config, app: "QApplication") -> Context:
        """A context whose questions are asked in a text box, not on a console."""

        def ask(prompt: str) -> str:
            text, accepted = QInputDialog.getText(None, "The assistant asks", prompt)
            return text if accepted else ""

        chosen_voice = str(config.get("speech_voice") or "").strip()
        if not chosen_voice:
            # A named language with no named voice used to mean an English voice
            # reading Hindi words. Pick a voice that speaks that language.
            chosen_voice = speech.voice_for_language(
                str(config.get("speech_voice_language") or "english"))
        speaker = speech.Speaker(
            enabled=bool(config.get("speech_enabled")),
            rate=int(config.get("speech_rate")),
            volume=int(config.get("speech_volume")),
            voice=chosen_voice,
            preferred=str(config.get("speech_backend") or ""),
            kokoro_model=str(config.get("kokoro_model") or ""),
            kokoro_voices=str(config.get("kokoro_voices") or ""),
            piper_binary=str(config.get("piper_binary") or ""),
            piper_model=str(config.get("piper_model") or ""),
            coqui_model=str(config.get("coqui_model") or ""),
            f5tts_model=str(config.get("f5tts_model") or ""),
            chatterbox_model=str(config.get("chatterbox_model") or ""),
            chatterbox_language=str(config.get("chatterbox_language") or "en"),
            chatterbox_t3=str(config.get("chatterbox_t3") or "v3"),
            chatterbox_api_key=str(config.get("chatterbox_api_key") or ""),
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
        code = app.exec()
        window.shutdown()
        exit_process(code)
        return code


def describe() -> str:
    """One line about the window, for `doctor` and the README."""
    if AVAILABLE:
        return "The window is available: standard controls, menus, Tab and arrows, screen-reader labels."
    return why_not_available()
