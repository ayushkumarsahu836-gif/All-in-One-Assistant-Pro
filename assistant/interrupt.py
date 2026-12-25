"""Escape twice stops everything, real input pauses, and one agent acts at a time.

Adapted from the Freefall project (MIT, see third_party/freefall/NOTICE.md):
``safety/killswitch.py``, ``act/interrupt.py`` and ``safety/acting.py``. Freefall
watches an agent that acts continuously; here the only thing that runs several
actions in a row is a plan, so this watches a plan.

Three pieces, and they are deliberately separate:

* ``KillSwitch`` is the rule itself: Escape twice within a second means stop.
  It is pure logic, so it is tested on every machine.
* ``InputMonitor`` watches the keyboard and the mouse while the assistant is
  acting. It polls the keys rather than installing a hook, so it cannot
  interfere with any other program, and it cannot be left behind if this
  program crashes. Real input pauses the plan at the next step, never in the
  middle of one: a stop halfway through a click is worse than finishing it.
* ``acting`` is the lock: one assistant at a time may drive this screen. Two
  copies typing into the same window fight over it, and a model that types the
  assistant's own name into a terminal must not be able to start a second one
  behind the first one's back (Freefall, public issue #63).

The monitor only works on Windows, because that is where the assistant drives
the screen at all. Everywhere else ``start()`` says no and the plan runs as it
did before; nothing here ever stops the assistant from starting.
"""
from __future__ import annotations

import os
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional


class KillSwitch:
    """Escape twice within *window_s* stops everything. Pure logic."""

    def __init__(self, window_s: float = 1.0) -> None:
        self.window_s = float(window_s)
        self._last_escape: Optional[float] = None
        self._stopped = False
        self.reason = ""
        #: Re-entrant because on_escape calls trigger while it holds the lock.
        self._lock = threading.RLock()

    def on_escape(self, now: float) -> bool:
        """Feed one Escape press. True when this one is the second of a pair."""
        with self._lock:
            if self._last_escape is not None and 0 <= now - self._last_escape <= self.window_s:
                self._last_escape = None
                self.trigger("Escape was pressed twice")
                return True
            self._last_escape = float(now)
            return False

    def trigger(self, reason: str) -> None:
        with self._lock:
            if not self._stopped:
                self.reason = reason
                self._stopped = True

    @property
    def stopped(self) -> bool:
        return self._stopped

    def reset(self) -> None:
        with self._lock:
            self._last_escape = None
            self._stopped = False
            self.reason = ""


#: The keys that count as "he touched the keyboard". Not every virtual key is
#: polled: a key nobody presses is a wasted call fifty times a second.
_KEYS = (
    list(range(0x30, 0x3A))          # 0-9
    + list(range(0x41, 0x5B))        # A-Z
    + list(range(0x60, 0x6A))        # the number pad
    + list(range(0x70, 0x88))        # F1-F24
    + [0x08, 0x09, 0x0D, 0x10, 0x11, 0x12, 0x13, 0x14, 0x1B,
       0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E,
       0x5B, 0x5C, 0x5D, 0x90, 0x91, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5]
)
_MOUSE_BUTTONS = (0x01, 0x02, 0x04)  # left, right, middle
_ESCAPE = 0x1B
_POLL_SECONDS = 0.02


class InputMonitor:
    """Real keyboard or mouse use while the assistant is acting. Windows only."""

    def __init__(self, kill: Optional[KillSwitch] = None) -> None:
        self.kill = kill or KillSwitch()
        self.paused = False
        self.reason = ""
        self._thread: Optional[threading.Thread] = None
        self._running = threading.Event()
        self._injecting = False

    # -- what the plan asks -------------------------------------------------
    def should_stop(self) -> bool:
        return self.kill.stopped or self.paused

    def why(self) -> str:
        """One plain sentence about why it stopped, or "" when it did not."""
        if self.kill.stopped:
            return self.kill.reason + ", so it stopped."
        if self.paused:
            return ("Stopped because " + (self.reason or "the keyboard or mouse was used")
                    + ". Nothing else was done.")
        return ""

    # -- our own input ------------------------------------------------------
    @contextmanager
    def injecting(self) -> Iterator[None]:
        """Mark the moment this assistant sends its own keys or clicks.

        The keys are sent by PowerShell, so there is no way to tag them the way
        Freefall tags its own events. The flag covers the call and a short tail
        after it, which is long enough for the keys to arrive and short enough
        that a real press a moment later is still noticed.
        """
        self._injecting = True
        try:
            yield
        finally:
            time.sleep(0.08)
            self._injecting = False

    # -- start and stop -----------------------------------------------------
    def start(self) -> bool:
        """Begin watching. False when this machine cannot be watched."""
        if self._thread is not None and self._thread.is_alive():
            return True
        if not sys.platform.startswith("win"):
            return False
        try:
            import ctypes  # noqa: F401  (proves the module can be loaded here)
        except Exception:
            return False
        self._running.set()
        self._thread = threading.Thread(target=self._loop, name="assistant-input-watch",
                                        daemon=True)
        self._thread.start()
        return True

    def stop(self) -> None:
        self._running.clear()
        thread, self._thread = self._thread, None
        if thread is not None and thread.is_alive():
            thread.join(timeout=0.3)

    # -- the watch itself ---------------------------------------------------
    def _loop(self) -> None:
        try:
            import ctypes

            user32 = ctypes.WinDLL("user32", use_last_error=True)
            get_state = user32.GetAsyncKeyState
            get_state.restype = ctypes.c_short
            get_state.argtypes = [ctypes.c_int]
        except Exception:
            return
        # Whatever is held down when the plan starts is not a new press.
        self._consume(get_state)
        while self._running.is_set():
            if not self._injecting:
                self._poll(get_state)
            time.sleep(_POLL_SECONDS)

    @staticmethod
    def _consume(get_state) -> None:
        for key in list(_KEYS) + list(_MOUSE_BUTTONS):
            try:
                get_state(key)
            except Exception:
                return

    def _poll(self, get_state) -> None:
        try:
            if get_state(_ESCAPE) & 0x0001:
                self.kill.on_escape(time.monotonic())
                if self.kill.stopped:
                    return
            for button in _MOUSE_BUTTONS:
                if get_state(button) & 0x0001:
                    self.paused = True
                    self.reason = "the mouse was clicked"
                    return
            for key in _KEYS:
                if key == _ESCAPE:
                    continue
                if get_state(key) & 0x0001:
                    self.paused = True
                    self.reason = "the keyboard was used"
                    return
        except Exception:
            return


class ActorBusy(Exception):
    """Another copy of the assistant is already acting on this screen."""


class ActorLock:
    """One assistant acts on this screen at a time.

    A lock on an open file, so a copy that crashes or is killed lets go at once:
    the operating system closes the file for it.

    The note saying which copy is acting lives in its own file beside the lock,
    and it has to. On Windows the lock is a byte range held on that handle, and
    a file locked that way cannot be read through any other handle until the
    lock goes - which is exactly what a lock should do, and useless for a note.
    Keeping the two apart makes the same two things true on every platform: the
    lock is the truth about who may act, and the note can be read while it is
    held. The note can also be left behind by a crash; the lock cannot, so the
    lock is what is trusted and the note is only a lead.
    """

    def __init__(self, path) -> None:
        self.path = Path(path)
        self.note_path = self.path.with_suffix(".pid")
        self._handle = None

    def acquire(self) -> bool:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            # A folder that cannot be made must not stop the assistant working.
            return True
        try:
            handle = open(self.path, "a+")
        except OSError:
            # A lock that cannot be made must not stop the assistant working.
            return True
        try:
            if os.name == "nt":
                import msvcrt

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                try:
                    import fcntl
                except ImportError:
                    # No file locking on this platform (Android, for one). The lock is a
                    # guard against two copies fighting, so without it the work goes ahead.
                    handle.close()
                    return True

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except (OSError, ImportError):
            try:
                handle.close()
            except OSError:
                pass
            return False
        self._handle = handle
        self._write_note()
        return True

    def _write_note(self) -> None:
        """Say which copy is acting, in a file that can be read while it acts."""
        try:
            self.note_path.write_text(str(os.getpid()) + "\n", encoding="utf-8")
        except OSError:
            pass

    def _clear_note(self) -> None:
        try:
            self.note_path.unlink()
        except OSError:
            pass

    def who(self) -> str:
        """The process id of the copy holding the lock, or "" when there is none."""
        try:
            return self.note_path.read_text(encoding="utf-8").strip()
        except OSError:
            return ""

    def release(self) -> None:
        handle, self._handle = self._handle, None
        if handle is None:
            return
        try:
            if os.name == "nt":
                import msvcrt

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        except (OSError, ImportError):
            pass
        try:
            handle.close()
        except OSError:
            pass
        self._clear_note()


class Watch:
    """Everything a plan needs to be interruptible: the lock, the keys, Escape.

    Used as a context manager around the run. ``ready`` is False when another
    copy is already acting; ``should_stop`` is what the plan asks between steps.
    """

    def __init__(self, lock_path, extra_stop=None) -> None:
        self.lock = ActorLock(lock_path)
        self.monitor = InputMonitor()
        self.ready = False
        self.watching = False
        self._extra_stop = extra_stop

    def __enter__(self) -> "Watch":
        self.ready = self.lock.acquire()
        if not self.ready:
            return self
        self.watching = self.monitor.start()
        return self

    def __exit__(self, *exc_info) -> None:
        self.monitor.stop()
        self.lock.release()

    def should_stop(self) -> bool:
        if self._extra_stop is not None:
            try:
                if self._extra_stop():
                    return True
            except Exception:
                pass
        return self.monitor.should_stop()

    def why(self) -> str:
        return self.monitor.why()

    def describe_watching(self) -> str:
        """What is being watched, so the person knows how to stop it."""
        if self.watching:
            return ("Press Escape twice to stop, or use the keyboard or the mouse and it "
                    "stops by itself at the next step.")
        return ("Press Escape twice to stop. Watching the keyboard and the mouse needs "
                "Windows, so this machine cannot pause it that way.")


@contextmanager
def acting(lock_path) -> Iterator[bool]:
    """Take the acting lock for a block of work, and give it back afterwards."""
    lock = ActorLock(lock_path)
    got = lock.acquire()
    try:
        yield got
    finally:
        lock.release()
