"""Countdown timers that speak when they finish.

A timer that is still running when the assistant is closed is written to a
small file, and picked up again the next time it starts. A timer that finished
while the assistant was closed is reported instead of being forgotten.
"""
from __future__ import annotations

import json
import os
import tempfile
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple


class Timer:
    def __init__(self, number: int, seconds: int, label: str, on_fire: Callable[[int, str], None]) -> None:
        self.number = number
        self.seconds = seconds
        self.label = label
        self.ends_at = datetime.now() + timedelta(seconds=seconds)
        self._on_fire = on_fire
        self._timer = threading.Timer(seconds, self._fire)
        self._timer.daemon = True
        self.fired = False

    def start(self) -> None:
        self._timer.start()

    def cancel(self) -> bool:
        if self.fired:
            return False
        self._timer.cancel()
        return True

    def remaining(self) -> int:
        left = int((self.ends_at - datetime.now()).total_seconds())
        return max(0, left)

    def _fire(self) -> None:
        self.fired = True
        self._on_fire(self.number, self.label)


def describe(seconds: int) -> str:
    """Turn a number of seconds into words a voice can read out."""
    seconds = max(0, int(seconds))
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    parts = []
    if hours:
        parts.append(str(hours) + (" hour" if hours == 1 else " hours"))
    if minutes:
        parts.append(str(minutes) + (" minute" if minutes == 1 else " minutes"))
    if secs and not hours:
        parts.append(str(secs) + (" second" if secs == 1 else " seconds"))
    if not parts:
        return "0 seconds"
    return " ".join(parts)


class TimerManager:
    """Every running timer, and the file that keeps them across a restart."""

    def __init__(self, notify: Callable[[str], None], path: Optional[Path] = None) -> None:
        self._notify = notify
        self.path = Path(path) if path is not None else None
        self._timers: Dict[int, Timer] = {}
        self._next = 1
        self._lock = threading.Lock()

    # -- the file -------------------------------------------------------
    def _load(self) -> List[Dict[str, object]]:
        if self.path is None or not self.path.exists():
            return []
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        if not isinstance(data, list):
            return []
        entries = []
        for item in data:
            if not isinstance(item, dict):
                continue
            try:
                number = int(item["number"])
                ends_at = datetime.fromisoformat(str(item["ends_at"]))
            except (KeyError, TypeError, ValueError):
                continue
            entries.append({"number": number, "ends_at": ends_at, "label": str(item.get("label", ""))})
        return entries

    def _save(self) -> None:
        if self.path is None:
            return
        with self._lock:
            entries = [
                {
                    "number": timer.number,
                    "ends_at": timer.ends_at.isoformat(timespec="seconds"),
                    "label": timer.label,
                }
                for timer in self._timers.values()
            ]
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            handle, temp_path = tempfile.mkstemp(dir=str(self.path.parent), suffix=".tmp")
            try:
                with os.fdopen(handle, "w", encoding="utf-8") as stream:
                    json.dump(entries, stream, indent=2)
                    stream.write("\n")
                os.replace(temp_path, self.path)
            except OSError:
                try:
                    os.unlink(temp_path)
                except OSError:
                    pass
                raise
        except OSError:
            # A timer that cannot be written down still runs in this session.
            return

    # -- timers ---------------------------------------------------------
    def _fired(self, number: int, label: str) -> None:
        with self._lock:
            self._timers.pop(number, None)
        self._save()
        message = "Timer " + str(number) + " finished"
        if label:
            message += ": " + label
        self._notify(message + ".")

    def add(self, seconds: int, label: str = "") -> Timer:
        if seconds <= 0:
            raise ValueError("a timer needs a positive number of seconds")
        with self._lock:
            number = self._next
            self._next += 1
            timer = Timer(number, seconds, label.strip(), self._fired)
            self._timers[number] = timer
        timer.start()
        self._save()
        return timer

    def cancel(self, number: int) -> Optional[Timer]:
        with self._lock:
            timer = self._timers.pop(number, None)
        if timer is None:
            return None
        timer.cancel()
        self._save()
        return timer

    def active(self) -> List[Timer]:
        with self._lock:
            return [self._timers[n] for n in sorted(self._timers)]

    def cancel_all(self) -> int:
        with self._lock:
            timers = list(self._timers.values())
            self._timers.clear()
        for timer in timers:
            timer.cancel()
        self._save()
        return len(timers)

    def restore(self, now: Optional[datetime] = None) -> List[Tuple[int, str, datetime]]:
        """Pick the timers up again. Returns the ones that finished while away."""
        moment = now or datetime.now()
        finished: List[Tuple[int, str, datetime]] = []
        for entry in self._load():
            number = int(entry["number"])
            label = str(entry["label"])
            ends_at = entry["ends_at"]
            assert isinstance(ends_at, datetime)
            left = (ends_at - moment).total_seconds()
            if left <= 0:
                finished.append((number, label, ends_at))
                continue
            # Round up, so a timer with a part second left is not called done.
            remaining = max(1, int(round(left)))
            with self._lock:
                if number in self._timers:
                    continue
                timer = Timer(number, remaining, label, self._fired)
                timer.ends_at = ends_at
                self._timers[number] = timer
                if number >= self._next:
                    self._next = number + 1
            timer.start()
        self._save()
        return sorted(finished)
