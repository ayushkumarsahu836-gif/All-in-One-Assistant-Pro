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
from typing import Any, Dict, Optional, Sequence, Union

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


def popen(command: Command, **kwargs: Any) -> subprocess.Popen:
    """subprocess.Popen, with the window hidden on Windows."""
    merged = hidden_window_kwargs()
    merged.update(kwargs)
    return subprocess.Popen(command, **merged)


def powershell(script: str, timeout: float = 30.0, **kwargs: Any) -> subprocess.CompletedProcess:
    """PowerShell, silent and non-interactive, with no profile loaded."""
    exe = _powershell_path()
    if not exe:
        raise OSError("PowerShell was not found on this machine")
    arguments = [exe, "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden",
                 "-Command", script]
    return run(arguments, timeout=timeout, **kwargs)


def _powershell_path() -> Optional[str]:
    import shutil

    return shutil.which("powershell") or shutil.which("pwsh")
