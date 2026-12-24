"""A record of a window that stopped answering, written down as it happens.

Windows shows "not responding" after a few seconds of a program that does not
draw. A person who cannot see the screen has no way to tell that apart from a
crash, so the least this program can do is keep a record: what was running, and
where the thread that draws the window was standing when it stopped drawing.

The window beats once a tick. A separate thread watches the beats, and when one
is overdue it writes a line to the same log the errors go to. Nothing here
touches the window or the command: it only reads.
"""
from __future__ import annotations

import sys
import threading
import time
import traceback
from datetime import datetime
from typing import Callable, List, Optional


class Watchdog:
    """Notices a window that has stopped beating, and writes down why."""

    def __init__(self, path_of: Callable[[], Optional[object]],
                 what: Callable[[], str] = lambda: "",
                 beat_seconds: float = 0.5,
                 blocked_seconds: float = 2.0) -> None:
        self._path_of = path_of
        self._what = what
        self._beat_seconds = max(0.05, float(beat_seconds))
        self._blocked_seconds = max(0.5, float(blocked_seconds))
        self._last = time.monotonic()
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._reported = 0.0
        self.written: List[str] = []

    def beat(self) -> None:
        """Called from the thread that draws the window, once a tick."""
        self._last = time.monotonic()

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._watch, name="assistant-watchdog",
                                        daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False

    def _watch(self) -> None:
        while self._running:
            time.sleep(self._beat_seconds)
            late = time.monotonic() - self._last
            if late < self._blocked_seconds:
                continue
            # One report per block, not one every tick: the point is a record,
            # not a flood.
            if time.monotonic() - self._reported < self._blocked_seconds:
                continue
            self._reported = time.monotonic()
            self._write(late)

    def _write(self, late: float) -> None:
        doing = ""
        try:
            doing = str(self._what() or "").strip()
        except Exception:
            doing = ""
        # The stack of the thread that draws the window: it is the one that was
        # meant to be beating, so its stack says what held it.
        stack = ""
        try:
            frame = sys._current_frames().get(threading.main_thread().ident or 0)
            if frame is not None:
                stack = "".join(traceback.format_stack(frame))
        except Exception:
            stack = ""
        line = ("[" + datetime.now().isoformat() + "] the window did not answer for "
                + str(round(late, 1)) + " seconds"
                + (": " + doing if doing else "") + "\n")
        if stack:
            line += stack + "\n"
        self.written.append(line)
        path = None
        try:
            path = self._path_of()
        except Exception:
            path = None
        if not path:
            return
        try:
            import pathlib

            target = pathlib.Path(str(path))
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("a", encoding="utf-8") as stream:
                stream.write(line + "\n")
        except OSError:
            return
