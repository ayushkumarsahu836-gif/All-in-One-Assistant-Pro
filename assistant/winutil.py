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
from typing import List, Optional, Sequence, Tuple

from . import proc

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
    if not (shutil.which("powershell") or shutil.which("pwsh")):
        return 1, "", "PowerShell was not found on this machine."
    try:
        done = proc.powershell(script, timeout=timeout, capture_output=True, text=True)
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, "", str(exc)
    return done.returncode, done.stdout.strip(), done.stderr.strip()


def powershell_speech_script(text: str, rate: int = 0, volume: int = 100,
                             voice: str = "") -> Tuple[str, str]:
    """The PowerShell that speaks *text*, and the temporary file it reads.

    The caller owns the file and removes it. Split out of speak_with_powershell
    so a voice backend can start the sentence as a child process and stop it in
    the middle, which is what makes the microphone usable while the assistant
    might still be talking.
    """
    handle, path = tempfile.mkstemp(suffix=".txt", prefix="assistant-speech-")
    with os.fdopen(handle, "w", encoding="utf-8") as stream:
        stream.write(text)
    safe_path = path.replace("'", "''")
    safe_voice = (voice or "").replace("'", "''")
    script = (
        "Add-Type -AssemblyName System.Speech;"
        "$text = Get-Content -Raw -Encoding UTF8 -LiteralPath '" + safe_path + "';"
        "$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
        + ("try { $voice.SelectVoice('" + safe_voice + "') } catch { };" if safe_voice else "")
        + "$voice.Rate = " + str(int(rate)) + ";"
        "$voice.Volume = " + str(int(volume)) + ";"
        "$voice.Speak($text);"
    )
    return script, path


def speak_with_powershell(text: str, rate: int = 0, volume: int = 100, voice: str = "") -> bool:
    """Speak with the built-in Windows voice. No extra package needed.

    The text is written to a temporary file and PowerShell reads that file,
    so nothing the user types is ever pasted into a command line.
    """
    if not is_windows() or not text.strip():
        return False
    script, path = powershell_speech_script(text, rate, volume, voice)
    try:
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
            done = proc.run(["clip"], input=body, text=True, timeout=15)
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
            done = proc.run(command, input=body, text=True, timeout=15)
        except (OSError, subprocess.SubprocessError):
            continue
        if done.returncode == 0:
            return True, "copied"
    return False, "no clipboard program was found on this machine"


def read_clipboard() -> Tuple[bool, str]:
    """What is on the clipboard now, as text. Returns (worked, the words)."""
    if is_windows():
        try:
            done = proc.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", "Get-Clipboard -Raw"],
                capture_output=True, text=True, timeout=15)
        except (OSError, subprocess.SubprocessError):
            return False, "the clipboard could not be read"
        if done.returncode != 0:
            return False, "the clipboard could not be read"
        return True, (done.stdout or "").rstrip("\r\n")
    for program, args in (("wl-paste", ["--no-newline"]), ("xclip", ["-selection", "clipboard", "-o"]),
                          ("pbpaste", [])):
        found = shutil.which(program)
        if not found:
            continue
        try:
            done = proc.run([found] + args, capture_output=True, text=True, timeout=15)
        except (OSError, subprocess.SubprocessError):
            continue
        if done.returncode == 0:
            return True, (done.stdout or "").rstrip("\r\n")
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
        proc.popen([opener, expanded], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as exc:
        return False, "Could not start the opener: " + str(exc)
    return True, "Opening " + expanded


#: Where Windows keeps the list of programs it knows how to start by name.
_APP_PATHS = r"Software\Microsoft\Windows\CurrentVersion\App Paths"

#: The folders the Start Menu builds from, newest Windows first.
def _start_menu_folders() -> list:
    folders = []
    for variable, tail in (
        ("ProgramData", r"Microsoft\Windows\Start Menu\Programs"),
        ("APPDATA", r"Microsoft\Windows\Start Menu\Programs"),
    ):
        base = os.environ.get(variable, "")
        if base:
            folders.append(os.path.join(base, tail))
    return folders


def _norm(name: str) -> str:
    """A name reduced to what matters: no spaces, no punctuation, no case."""
    keep = [letter for letter in (name or "").casefold() if letter.isalnum()]
    return "".join(keep)


def from_registry(name: str) -> str:
    """The path Windows itself would use for this program, or an empty string.

    App Paths is the list Windows uses when you type a program's name at Run.
    It is where Word, Excel, PowerPoint and most installed programs register
    themselves, and it is right far more often than the PATH is: an installed
    Office puts nothing on the PATH at all.
    """
    if not is_windows():
        return ""
    stem = os.path.splitext(os.path.basename(name))[0]
    wanted = {_norm(stem), _norm(stem + ".exe")}
    try:
        import winreg
    except ImportError:
        return ""
    roots = [winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE]
    for root in roots:
        try:
            key = winreg.OpenKey(root, _APP_PATHS)
        except OSError:
            continue
        index = 0
        while True:
            try:
                sub_name = winreg.EnumKey(key, index)
            except OSError:
                break
            index += 1
            if _norm(sub_name) not in wanted and _norm(os.path.splitext(sub_name)[0]) not in wanted:
                continue
            try:
                sub = winreg.OpenKey(key, sub_name)
                value, _kind = winreg.QueryValueEx(sub, "")
            except OSError:
                continue
            finally:
                try:
                    sub.Close()
                except Exception:
                    pass
            candidate = str(value).strip().strip('"')
            if candidate and os.path.exists(candidate):
                winreg.CloseKey(key)
                return candidate
        winreg.CloseKey(key)
    return ""


def from_start_menu(name: str) -> str:
    """A Start Menu shortcut for this program, or an empty string.

    A shortcut is what a person actually clicks, so it is a fair answer to
    "open Word" even when the program's own folder is somewhere unexpected.
    """
    wanted = _norm(name)
    if not wanted:
        return ""
    best = ""
    for folder in _start_menu_folders():
        if not os.path.isdir(folder):
            continue
        for root, _folders, files in os.walk(folder):
            for filename in files:
                if not filename.lower().endswith(".lnk"):
                    continue
                stem = _norm(os.path.splitext(filename)[0])
                if stem == wanted or stem.startswith(wanted):
                    path = os.path.join(root, filename)
                    # A short name beats a longer one: "Word.lnk" over
                    # "Word 2016 Read Me.lnk".
                    if not best or len(stem) < len(_norm(os.path.basename(best))):
                        best = path
            if best and _norm(os.path.splitext(os.path.basename(best))[0]) == wanted:
                return best
    return best


def from_usual_folders(name: str) -> str:
    """The places a program lands when it is installed the ordinary way."""
    stem = os.path.splitext(os.path.basename(name))[0].lower()
    exe = stem + ".exe"
    roots = [os.environ.get("ProgramFiles", r"C:\Program Files"),
             os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
             os.environ.get("LOCALAPPDATA", "")]
    office = ("WINWORD", "EXCEL", "POWERPNT", "OUTLOOK", "MSACCESS")
    if stem.upper() in office:
        for root in roots:
            if not root:
                continue
            for version in ("Office16", "Office15", "Office14"):
                for base in ("Microsoft Office\\root", "Microsoft Office"):
                    candidate = os.path.join(root, base, version, exe.upper() + ".exe")
                    if os.path.exists(candidate):
                        return candidate
    for root in roots:
        if not root or not os.path.isdir(root):
            continue
        for folder in ("", "Microsoft Office\\root\\Office16"):
            candidate = os.path.join(root, folder, exe)
            if os.path.exists(candidate):
                return candidate
    return ""


def from_windows_folder(name: str) -> str:
    """Programs that live in the Windows folder itself: explorer, notepad, calc.

    Windows puts its own small programs there, and they are found through the
    PATH only while the PATH still carries %SystemRoot%. A program started from
    an installer, or with a shortened environment, can lose that - and then File
    Explorer looked as if it was not installed at all.
    """
    root = (os.environ.get("SystemRoot") or os.environ.get("windir") or r"C:\Windows").strip()
    stem = os.path.splitext(os.path.basename(name))[0]
    if not stem:
        return ""
    for folder in (root, os.path.join(root, "System32")):
        for candidate in (os.path.join(folder, stem + ".exe"), os.path.join(folder, stem)):
            if os.path.exists(candidate):
                return candidate
    return ""


def find_program(name: str) -> str:
    """Everything that could be this program, in the order Windows would try.

    Returns a full path to a program or a shortcut, or an empty string when it
    really is not here. The order is deliberate: an exact path first, then the
    PATH, then the registry Windows itself uses, then the Start Menu shortcut he
    would click, then the folders an installer uses, then the Windows folder
    itself. The old check only looked
    at the PATH, so an installed Microsoft Word was reported as not installed.
    """
    text = (name or "").strip().strip('"')
    if not text:
        return ""
    if os.path.isabs(text) and os.path.exists(text):
        return text
    found = shutil.which(text)
    if found:
        return found
    # Asked in order, one at a time: each one can be slow, and the first that
    # answers is the answer.
    for lookup in (from_registry, from_start_menu, from_usual_folders, from_windows_folder):
        found = lookup(text)
        if found:
            return found
    return ""


def how_it_was_found(name: str) -> str:
    """Where find_program found it, in words a person can act on."""
    text = (name or "").strip().strip('"')
    if not text:
        return ""
    if os.path.isabs(text) and os.path.exists(text):
        return "at the path you gave"
    if shutil.which(text):
        return "on the PATH"
    if from_registry(text):
        return "through the list Windows keeps of installed programs"
    if from_start_menu(text):
        return "from its Start Menu shortcut"
    if from_usual_folders(text):
        return "in the folder it installs to"
    if from_windows_folder(text):
        return "in the Windows folder"
    return ""


def not_found_message(name: str) -> str:
    """What to say when a program cannot be found, without guessing why."""
    return ("I could not find " + str(name) + " on this machine. I looked for it on the PATH, "
            "in the list Windows keeps of installed programs, in the Start Menu shortcuts, "
            "in the folders programs usually install to, and in the Windows folder. If it is "
            "installed, say the full path "
            "to it and I will start that instead.")


def start_process(args: Sequence[str]) -> Tuple[bool, str]:
    """Start a program by its argument list. Never goes through a shell."""
    if not args:
        return False, "No program was named."
    try:
        proc.popen(list(args), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except FileNotFoundError:
        # Not "not installed": this only proves it was not found by that name,
        # which is what the old message got wrong about an installed Word.
        return False, not_found_message(args[0])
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
