"""Countdown timers that speak when they finish."""
from __future__ import annotations

import threading
from datetime import datetime, timedelta
from typing import Callable, Dict, List, Optional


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
    def __init__(self, notify: Callable[[str], None]) -> None:
        self._notify = notify
        self._timers: Dict[int, Timer] = {}
        self._next = 1
        self._lock = threading.Lock()

    def _fired(self, number: int, label: str) -> None:
        with self._lock:
            self._timers.pop(number, None)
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
        return timer

    def cancel(self, number: int) -> Optional[Timer]:
        with self._lock:
            timer = self._timers.pop(number, None)
        if timer is None:
            return None
        timer.cancel()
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
        return len(timers)
