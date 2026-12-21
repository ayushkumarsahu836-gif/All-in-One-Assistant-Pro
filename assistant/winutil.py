"""Thin, safe wrappers around the operating system.

Nothing here imports a Windows-only module at import time, so the assistant
starts and runs (with fewer commands) on any machine.
"""
from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import webbrowser
from typing import Optional, Sequence, Tuple

URL_PREFIXES = ("http://", "https://", "mailto:", "www.")


def is_windows() -> bool:
    return sys.platform.startswith("win")


def have_module(name: str) -> bool:
    """True when an optional dependency can be imported."""
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def run_powershell(script: str, timeout: int = 30) -> Tuple[int, str, str]:
    """Run a fixed PowerShell script. Returns (return code, stdout, stderr)."""
    if not is_windows():
        return 1, "", "PowerShell is only available on Windows."
    exe = shutil.which("powershell") or shutil.which("pwsh")
    if not exe:
        return 1, "", "PowerShell was not found on this machine."
    try:
        done = subprocess.run(
            [exe, "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, "", str(exc)
    return done.returncode, done.stdout.strip(), done.stderr.strip()


def speak_with_powershell(text: str, rate: int = 0, volume: int = 100, voice: str = "") -> bool:
    """Speak with the built-in Windows voice. No extra package needed.

    The text is written to a temporary file and PowerShell reads that file,
    so nothing the user types is ever pasted into a command line.
    """
    if not is_windows() or not text.strip():
        return False
    handle, path = tempfile.mkstemp(suffix=".txt", prefix="assistant-speech-")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(text)
        safe_path = path.replace("'", "''")
        safe_voice = (voice or "").replace("'", "''")
        script = (
            "Add-Type -AssemblyName System.Speech;"
            "$text = Get-Content -Raw -LiteralPath '" + safe_path + "';"
            "$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
            + ("try { $voice.SelectVoice('" + safe_voice + "') } catch { };" if safe_voice else "")
            + "$voice.Rate = " + str(int(rate)) + ";"
            "$voice.Volume = " + str(int(volume)) + ";"
            "$voice.Speak($text);"
        )
        code, _out, _err = run_powershell(script, timeout=180)
        return code == 0
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass


def looks_like_url(target: str) -> bool:
    return (target or "").strip().lower().startswith(URL_PREFIXES)


def copy_text(text: str) -> Tuple[bool, str]:
    """Put words on the clipboard. Returns (worked, what to say)."""
    body = text or ""
    if not body.strip():
        return False, "there was nothing to copy"
    if is_windows():
        try:
            done = subprocess.run(["clip"], input=body, text=True, timeout=15)
        except (OSError, subprocess.SubprocessError):
            return False, "the clipboard program could not be started"
        if done.returncode == 0:
            return True, "copied"
        return False, "the clipboard program answered with code " + str(done.returncode)
    for program in ("wl-copy", "xclip", "pbcopy"):
        found = shutil.which(program)
        if not found:
            continue
        command = [found, "-selection", "clipboard"] if program == "xclip" else [found]
        try:
            done = subprocess.run(command, input=body, text=True, timeout=15)
        except (OSError, subprocess.SubprocessError):
            continue
        if done.returncode == 0:
            return True, "copied"
    return False, "no clipboard program was found on this machine"


def open_target(target: str) -> Tuple[bool, str]:
    """Open a file, folder or web address with the desktop default handler."""
    target = (target or "").strip()
    if not target:
        return False, "No path or web address was given."
    if looks_like_url(target):
        url = target if not target.lower().startswith("www.") else "https://" + target
        try:
            opened = webbrowser.open(url)
        except Exception as exc:  # webbrowser can raise on a broken setup
            return False, "Could not open the browser: " + str(exc)
        if opened:
            return True, "Opening " + url
        return False, "The browser did not open " + url
    expanded = os.path.expandvars(os.path.expanduser(target))
    if not os.path.exists(expanded):
        return False, "That path does not exist: " + expanded
    if is_windows():
        try:
            os.startfile(expanded)  # type: ignore[attr-defined]
            return True, "Opening " + expanded
        except (AttributeError, OSError) as exc:
            return False, "Windows could not open it: " + str(exc)
    opener = shutil.which("xdg-open") or shutil.which("open")
    if not opener:
        return False, "No file opener is available on this machine."
    try:
        subprocess.Popen([opener, expanded], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as exc:
        return False, "Could not start the opener: " + str(exc)
    return True, "Opening " + expanded


def start_process(args: Sequence[str]) -> Tuple[bool, str]:
    """Start a program by its argument list. Never goes through a shell."""
    if not args:
        return False, "No program was named."
    try:
        subprocess.Popen(list(args), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except FileNotFoundError:
        return False, "That program is not installed on this machine: " + args[0]
    except OSError as exc:
        return False, "Could not start " + args[0] + ": " + str(exc)
    return True, "Started " + args[0]


def local_ip() -> Optional[str]:
    """The address of this machine on the local network, without sending data."""
    import socket

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))  # a UDP connect sends no packets
        return sock.getsockname()[0]
    except OSError:
        pass
    finally:
        sock.close()
    try:
        return socket.gethostbyname(socket.gethostname())
    except OSError:
        return None
