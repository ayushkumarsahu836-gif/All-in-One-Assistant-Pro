"""Spoken output.

The voice runs on its own thread so the prompt never freezes while the
assistant is talking. If no voice can be found the assistant keeps working
with text only, and says so once in the log.
"""
from __future__ import annotations

import queue
import re
import threading
from typing import Optional

from . import winutil


def clean(text: str) -> str:
    """Collapse whitespace so the voice does not pause on layout."""
    return re.sub(r"\s+", " ", (text or "")).strip()


class Backend:
    """A way of speaking. Subclasses set name and available."""

    name = "none"
    available = False

    def speak(self, text: str) -> None:  # pragma: no cover - overridden
        raise NotImplementedError

    def stop(self) -> None:
        return None


class NullBackend(Backend):
    name = "none"
    available = False


class PowerShellBackend(Backend):
    """The Windows System.Speech voice, used through PowerShell."""

    name = "windows-powershell"

    def __init__(self, rate: int = 0, volume: int = 100) -> None:
        self.rate = rate
        self.volume = volume
        self.available = winutil.is_windows()

    def speak(self, text: str) -> None:
        if not winutil.speak_with_powershell(text, self.rate, self.volume):
            raise RuntimeError("the Windows voice did not finish")


class Pyttsx3Backend(Backend):
    """pyttsx3, if the user installed it."""

    name = "pyttsx3"

    def __init__(self, rate: int = 0, volume: int = 100) -> None:
        self._engine = None
        try:
            import pyttsx3  # type: ignore

            engine = pyttsx3.init()
            engine.setProperty("rate", max(80, 175 + rate * 15))
            engine.setProperty("volume", max(0, min(1.0, volume / 100)))
            self._engine = engine
            self.available = True
        except Exception:
            self.available = False

    def speak(self, text: str) -> None:
        if self._engine is None:
            raise RuntimeError("pyttsx3 is not ready")
        self._engine.say(text)
        self._engine.runAndWait()

    def stop(self) -> None:
        try:
            if self._engine is not None:
                self._engine.stop()
        except Exception:
            pass


def detect_backend(rate: int = 0, volume: int = 100) -> Backend:
    """Pick the best voice this machine offers."""
    if winutil.have_module("win32com"):
        try:
            import win32com.client  # type: ignore  # noqa: F401

            backend = Pywin32Backend(rate, volume)
            if backend.available:
                return backend
        except Exception:
            pass
    if winutil.have_module("pyttsx3"):
        backend = Pyttsx3Backend(rate, volume)
        if backend.available:
            return backend
    if winutil.is_windows():
        backend = PowerShellBackend(rate, volume)
        if backend.available:
            return backend
    return NullBackend()


class Pywin32Backend(Backend):
    """SAPI through pywin32: the fastest option on Windows."""

    name = "windows-sapi"

    def __init__(self, rate: int = 0, volume: int = 100) -> None:
        self._voice = None
        try:
            import win32com.client  # type: ignore

            voice = win32com.client.Dispatch("SAPI.SpVoice")
            voice.Rate = int(rate)
            voice.Volume = int(volume)
            self._voice = voice
            self.available = True
        except Exception:
            self.available = False

    def speak(self, text: str) -> None:
        if self._voice is None:
            raise RuntimeError("SAPI is not ready")
        self._voice.Speak(text)

    def stop(self) -> None:
        try:
            if self._voice is not None:
                self._voice.Speak("", 2)  # 2 = purge queued speech
        except Exception:
            pass


class Speaker:
    """A queue in front of one voice."""

    def __init__(self, backend: Optional[Backend] = None, enabled: bool = True,
                 rate: int = 0, volume: int = 100) -> None:
        self.backend = backend if backend is not None else detect_backend(rate, volume)
        self.enabled = bool(enabled) and self.backend.available
        self._queue: "queue.Queue[Optional[str]]" = queue.Queue()
        self._idle = threading.Event()
        self._idle.set()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._failures = 0
        self.error: Optional[str] = None

    @property
    def voice_name(self) -> str:
        if self.enabled:
            return self.backend.name
        return "none"

    def say(self, text: str) -> None:
        spoken = clean(text)
        if not self.enabled or not spoken:
            return
        self._start()
        self._idle.clear()
        self._queue.put(spoken)

    def _start(self) -> None:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._thread = threading.Thread(target=self._run, name="assistant-speech", daemon=True)
            self._thread.start()

    def _run(self) -> None:
        while True:
            item = self._queue.get()
            try:
                if item is None:
                    return
                self.backend.speak(item)
                self._failures = 0
            except Exception as exc:  # a broken voice must never stop the assistant
                self._failures += 1
                self.error = str(exc)
                if self._failures >= 2:
                    self.enabled = False
                    return
            finally:
                self._queue.task_done()
                if self._queue.unfinished_tasks == 0:
                    self._idle.set()

    def wait(self, timeout: float = 30.0) -> None:
        """Wait until everything queued has been spoken (used before exit)."""
        self._idle.wait(timeout)

    def _busy(self) -> bool:
        thread = self._thread
        return thread is not None and thread.is_alive()

    def close(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            self._queue.put(None)
            self.wait(5.0)
        try:
            self.backend.stop()
        except Exception:
            pass
