"""Every child process this program starts, in one place, and silent on Windows.

A console program started from a windowed program on Windows gets a console
window of its own unless it is told not to. PowerShell does that every time it
is run, which is why the microphone used to flash a black window at the person
using it. Nothing here may ever open a window.

Two rules, applied to every call:

- ``creationflags`` carries CREATE_NO_WINDOW, and CREATE_NEW_PROCESS_GROUP so a
  stray Control-C in a parent console does not reach the child;
- ``startupinfo`` carries STARTF_USESHOWWINDOW with SW_HIDE, which is the belt
  to CREATE_NO_WINDOW's braces: some programs check the startup info first.

On Linux and macOS none of that exists, so the flags are simply not passed.
Every subprocess in this project goes through run() or popen() here, and a test
fails if a call to subprocess appears anywhere else.
"""
from __future__ import annotations

import subprocess
import sys
import threading
import time
from typing import Any, Dict, List, Optional, Sequence, Union

Command = Union[str, Sequence[str]]


def hidden_window_kwargs() -> Dict[str, Any]:
    """The flags that keep Windows from opening a console for a child process."""
    if not sys.platform.startswith("win"):
        return {}
    flags = 0
    for name in ("CREATE_NO_WINDOW", "CREATE_NEW_PROCESS_GROUP"):
        flags |= int(getattr(subprocess, name, 0))
    kwargs: Dict[str, Any] = {}
    if flags:
        kwargs["creationflags"] = flags
    startup = getattr(subprocess, "STARTUPINFO", None)
    if startup is not None:
        info = startup()
        info.dwFlags |= getattr(subprocess, "STARTF_USESHOWWINDOW", 0)
        info.wShowWindow = getattr(subprocess, "SW_HIDE", 0)
        kwargs["startupinfo"] = info
    return kwargs


def run(command: Command, **kwargs: Any) -> subprocess.CompletedProcess:
    """subprocess.run, with the window hidden on Windows."""
    merged = hidden_window_kwargs()
    merged.update(kwargs)
    return subprocess.run(command, **merged)


#: Every child this program started and has not reaped, so that closing the
#: window can stop them all. A child that is left running keeps the process
#: alive on Windows even after the window is gone.
_LIVE: List[subprocess.Popen] = []
_LIVE_LOCK = threading.Lock()


def popen(command: Command, **kwargs: Any) -> subprocess.Popen:
    """subprocess.Popen, with the window hidden on Windows."""
    merged = hidden_window_kwargs()
    merged.update(kwargs)
    child = subprocess.Popen(command, **merged)
    with _LIVE_LOCK:
        _LIVE[:] = [one for one in _LIVE if one.poll() is None]
        _LIVE.append(child)
    return child


def live_children() -> List[subprocess.Popen]:
    """The child processes still running, newest last."""
    with _LIVE_LOCK:
        return [one for one in _LIVE if one.poll() is None]


def shutdown_children(timeout: float = 3.0) -> int:
    """Stop every child process this program started. Returns how many there were.

    Terminate first, so a child can shut itself down; then kill whatever is
    still there when the time is up. Nothing of ours is left running, and the
    list is read again after every pass: a voice that starts one last process
    while the window is closing is caught by the next pass instead of being
    left behind.
    """
    deadline = time.monotonic() + max(0.0, timeout)
    stopped = 0
    while True:
        children = live_children()
        if not children:
            return stopped
        for child in children:
            try:
                child.terminate()
            except Exception:
                pass
        for child in children:
            left = deadline - time.monotonic()
            try:
                child.wait(timeout=max(0.01, left))
            except Exception:
                try:
                    child.kill()
                    child.wait(timeout=2.0)
                except Exception:
                    pass
        stopped += len(children)
        with _LIVE_LOCK:
            _LIVE[:] = [one for one in _LIVE if one.poll() is None]
        if time.monotonic() >= deadline:
            return stopped


def powershell(script: str, timeout: float = 30.0, **kwargs: Any) -> subprocess.CompletedProcess:
    """PowerShell, silent and non-interactive, with no profile loaded."""
    return run(powershell_argv(script), timeout=timeout, **kwargs)


def powershell_argv(script: str) -> List[str]:
    """The command line for a PowerShell script, so a caller can start it itself.

    A voice that can be stopped in the middle needs the child process, and the
    child process needs the same silent flags as every other one here.
    """
    exe = _powershell_path()
    if not exe:
        raise OSError("PowerShell was not found on this machine")
    return [exe, "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden",
            "-Command", script]


def _powershell_path() -> Optional[str]:
    import shutil

    return shutil.which("powershell") or shutil.which("pwsh")
