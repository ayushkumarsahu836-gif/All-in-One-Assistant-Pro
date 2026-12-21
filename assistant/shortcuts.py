"""Keyboard shortcuts for the prompt, chosen not to fight a screen reader.

A console program that a blind person drives with NVDA or JAWS cannot take
letters for commands: those are needed for typing, and NVDA's own commands use
its modifier key with a letter. What is left is the unmodified function keys,
which neither NVDA nor JAWS claims for itself.

The keys are read one at a time, so a function key can act the moment it is
pressed. Where a key cannot be read (a pipe, a redirected file, a terminal that
does not answer), the assistant falls back to the plain line prompt, so nothing
here can stop it working.
"""
from __future__ import annotations

import os
import sys
from typing import Callable, Dict, List, Optional, Tuple

#: key -> (what it does, the words said when it fires)
KEYS: Dict[str, Tuple[str, str]] = {
    "F1": ("help", "Help."),
    "F2": ("repeat", "Repeating the last answer."),
    "F3": ("stop", "Stopped speaking."),
    "F4": ("apikey", "Opening the page where this provider makes API keys."),
    "F5": ("clear", "Screen cleared."),
    "F6": ("voices", "Listing the voices on this machine."),
    "F7": ("menu", "Opening the settings screen."),
    "F8": ("update", "Checking for updates."),
    "F9": ("version", "Reading the version."),
    "F10": ("quit", "Closing."),
    "F11": ("download", "Choosing a model to download."),
}

#: One plain line each, for the `shortcuts` command and the help.
DESCRIPTIONS = {
    "F1": "help: lists every command, or explains the one you name",
    "F2": "repeat: says the last answer again",
    "F3": "stop: stops the voice at once",
    "F4": "apikey: opens the page where the chosen provider makes API keys",
    "F6": "voices: lists the voices on this machine and which engines are ready",
    "F5": "clear: clears the screen and says so",
    "F7": "menu: opens the settings screen, the same as typing menu",
    "F8": "update: checks for a newer version and says what it found",
    "F9": "version: reads the version, the voice in use and where the settings live",
    "F10": "quit: closes the assistant, the same as typing exit",
    "F11": "download: picks a model, downloads it, sets it up and tries it",
}

#: The combinations a screen reader already owns, so nobody wonders why they
#: are not used here.
SCREEN_READER_KEYS = (
    "NVDA plus a letter or a function key belongs to NVDA",
    "JAWS uses Insert plus a key",
    "Windows uses Alt and Control with the function keys",
)


def describe() -> str:
    """The whole list, in words, for reading aloud."""
    lines = ["Keyboard shortcuts, in the prompt:"]
    for key, text in DESCRIPTIONS.items():
        lines.append("  " + key + " - " + text)
    lines.append("")
    lines.append("Every shortcut has a command that does the same thing, so nothing "
                 "here is the only way to do it.")
    lines.append("These keys are unmodified on purpose: " + "; ".join(SCREEN_READER_KEYS) + ".")
    return "\n".join(lines)


#: The second byte of a Windows function key, after the 0x00 prefix.
WINDOWS_FUNCTION_KEYS = {
    ";": "F1", "<": "F2", "=": "F3", ">": "F4", "?": "F5",
    "@": "F6", "A": "F7", "B": "F8", "C": "F9", "D": "F10",
    "\x85": "F11", "\x86": "F12",
}

#: The second byte of a Windows arrow or editing key, after the 0xE0 prefix.
WINDOWS_ARROW_KEYS = {
    "A": "UP", "B": "DOWN", "C": "RIGHT", "D": "LEFT",
    "G": "HOME", "H": "END", "S": "DELETE",
}

#: The final byte of a terminal escape sequence, after ESC [.
POSIX_FUNCTION_KEYS = {
    "11": "F1", "12": "F2", "13": "F3", "14": "F4", "15": "F5",
    "17": "F6", "18": "F7", "19": "F8", "20": "F9", "21": "F10",
    "23": "F11", "24": "F12",
}


def command_for(key: str) -> str:
    """The command a key stands for, or an empty string."""
    return KEYS.get((key or "").strip().upper(), ("", ""))[0]


# --------------------------------------------------------------- reading keys
def _read_windows(prompt: str) -> Optional[str]:
    """Read a line, acting on function keys. None when it cannot be done."""
    try:
        import msvcrt  # type: ignore
    except Exception:
        return None
    # Without a real terminal there is nothing to read: msvcrt would block
    # forever waiting for a keypress that never comes. A pipe, a redirected file
    # and a test runner all land here.
    try:
        if not sys.stdin.isatty():
            return None
    except Exception:
        return None
    sys.stdout.write(prompt)
    sys.stdout.flush()
    buffer: List[str] = []
    while True:
        char = msvcrt.getwch()
        if char in ("\r", "\n"):
            sys.stdout.write("\n")
            sys.stdout.flush()
            return "".join(buffer)
        if char == "\x1b":
            return "\x1b"
        if char in ("\x00", "\xe0"):
            code = msvcrt.getwch()
            if char == "\x00":
                # A function key. F7 to F10 share their codes with the arrows,
                # and the prefix is what tells them apart.
                name = WINDOWS_FUNCTION_KEYS.get(code, "")
                if name:
                    return "<" + name + ">"
                continue
            name = WINDOWS_ARROW_KEYS.get(code, "")
            if name == "LEFT":
                buffer = []
                sys.stdout.write("\r" + prompt + " " * 60 + "\r" + prompt)
                sys.stdout.flush()
                continue
            if name:
                return "<" + name + ">"
            continue
        if char == "\x08":
            if buffer:
                buffer.pop()
                sys.stdout.write("\b \b")
                sys.stdout.flush()
            continue
        if char == "\x03":
            raise KeyboardInterrupt
        buffer.append(char)
        sys.stdout.write(char)
        sys.stdout.flush()


def _read_posix(prompt: str) -> Optional[str]:
    """Read a line on a terminal, acting on function keys."""
    try:
        import termios
        import tty
    except Exception:
        return None
    if not sys.stdin.isatty():
        return None
    handle = sys.stdin.fileno()
    saved = termios.tcgetattr(handle)
    sys.stdout.write(prompt)
    sys.stdout.flush()
    buffer: List[str] = []
    try:
        tty.setcbreak(handle)
        while True:
            char = sys.stdin.read(1)
            if char in ("\r", "\n"):
                sys.stdout.write("\n")
                sys.stdout.flush()
                return "".join(buffer)
            if char == "\x1b":
                rest = ""
                if _wait_for_input(0.05):
                    rest = sys.stdin.read(2)
                if rest.startswith("["):
                    name = POSIX_FUNCTION_KEYS.get(rest[1:], "")
                    if name:
                        return "<" + name + ">"
                    continue
                return "\x1b"
            if char in ("\x7f", "\x08"):
                if buffer:
                    buffer.pop()
                    sys.stdout.write("\b \b")
                    sys.stdout.flush()
                continue
            if char == "\x03":
                raise KeyboardInterrupt
            if char == "\x0c":
                return "<CLEAR>"
            buffer.append(char)
            sys.stdout.write(char)
            sys.stdout.flush()
    finally:
        termios.tcsetattr(handle, termios.TCSADRAIN, saved)


def _wait_for_input(seconds: float) -> bool:
    try:
        import select

        ready, _w, _x = select.select([sys.stdin], [], [], seconds)
        return bool(ready)
    except Exception:
        return False


def read_line(prompt: str) -> Optional[str]:
    """Read one line, or return a key name such as '<F2>'.

    Returns None when keys cannot be read here, so the caller can fall back to
    the ordinary prompt.
    """
    try:
        if os.name == "nt":
            return _read_windows(prompt)
        return _read_posix(prompt)
    except (KeyboardInterrupt, EOFError):
        raise
    except Exception:
        return None
