"""Running an installer that the person names, with the command shown first.

The assistant never fetches an installer and never guesses which one to run. It
takes a path the person typed, says exactly what it would run, and waits for
the word INSTALL every single time. Nothing about a yes is remembered.
"""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Tuple

from .. import proc
from .. import skills, winutil
from ..registry import registry
from ..result import fail, ok


class InstallError(Exception):
    """Something about this file means it will not be run."""


#: suffix -> (what it is, how it is started)
WINDOWS_TYPES = {
    ".exe": "a Windows program or installer",
    ".msi": "a Windows installer package",
    ".msix": "a Windows app package",
    ".appx": "a Windows app package",
    ".bat": "a Windows batch file",
    ".cmd": "a Windows batch file",
    ".ps1": "a PowerShell script",
}

LINUX_TYPES = {
    ".sh": "a shell script",
    ".deb": "a Debian package",
    ".rpm": "a Red Hat package",
    ".appimage": "an AppImage program",
}

MAC_TYPES = {
    ".pkg": "a macOS installer package",
    ".command": "a macOS shell script",
}

#: Types that exist but that this command will not run, with the reason.
REFUSED = {
    ".dmg": "a disk image. Open it yourself: it has to be mounted, and that is interactive.",
    ".zip": "an archive, not an installer. Unpack it first.",
    ".iso": "a disk image, not an installer.",
}


def known_types() -> List[str]:
    names = list(WINDOWS_TYPES) + list(LINUX_TYPES) + list(MAC_TYPES)
    return sorted(set(names))


def human_size(count: int) -> str:
    size = float(count)
    for unit in ("bytes", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            if unit == "bytes":
                return str(int(size)) + " bytes"
            return ("%.1f " % size) + unit
        size /= 1024.0
    return str(count) + " bytes"


def fingerprint(path: Path) -> str:
    """The SHA-256 of the file, so the person can compare it with the publisher."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def plan(path_text: str, windows: Optional[bool] = None,
         config_path=None) -> Tuple[List[str], str]:
    """Work out exactly what would be run, without running anything.

    Returns the command as a list of words, and a sentence describing it.
    Raises InstallError when this file will not be run, with the reason.
    """
    if not (path_text or "").strip():
        raise InstallError(
            "Which installer? Give the full path of a file you already have, "
            "for example: install C:\\Users\\you\\Downloads\\thing-setup.exe"
        )
    path = Path(os.path.expanduser(path_text.strip())).resolve()
    if not path.exists():
        raise InstallError("There is no file at " + str(path) + ".")
    if path.is_dir():
        raise InstallError(str(path) + " is a folder, not an installer.")
    if config_path is not None:
        staging = skills.staging_dir(config_path).resolve()
        try:
            path.relative_to(staging)
        except ValueError:
            pass
        else:
            raise InstallError(
                "That file is in the skills staging folder, which is where a model's "
                "writing waits for review. The assistant will not run anything from there."
            )
    size = path.stat().st_size
    if size == 0:
        raise InstallError(str(path) + " is empty, so there is nothing to run.")

    suffix = path.suffix.lower()
    if suffix in REFUSED:
        raise InstallError(str(path) + " is " + REFUSED[suffix])
    here_windows = winutil.is_windows() if windows is None else bool(windows)
    here_mac = sys.platform == "darwin"

    if suffix in WINDOWS_TYPES:
        if not here_windows:
            raise InstallError(
                str(path) + " is " + WINDOWS_TYPES[suffix] + ", and this is not Windows."
            )
        if suffix == ".msi":
            return ["msiexec", "/i", str(path)], "Windows Installer will run this package."
        if suffix in {".msix", ".appx"}:
            return (
                ["powershell", "-NoProfile", "-Command",
                 "Add-AppxPackage -Path " + _quote(path)],
                "PowerShell will add this app package.",
            )
        if suffix in {".bat", ".cmd"}:
            return ["cmd", "/c", str(path)], "The Windows command processor will run this file."
        if suffix == ".ps1":
            return (
                ["powershell", "-NoProfile", "-File", str(path)],
                "PowerShell will run this script. If your policy blocks scripts, it will say so.",
            )
        return [str(path)], "This program will be started, and the assistant will wait for it."

    if suffix in LINUX_TYPES:
        if here_windows:
            raise InstallError(str(path) + " is " + LINUX_TYPES[suffix] + ", and this is Windows.")
        if suffix == ".deb":
            return ["dpkg", "-i", str(path)], "The Debian package manager will install this. It usually needs root."
        if suffix == ".rpm":
            return ["rpm", "-U", str(path)], "The RPM package manager will install this. It usually needs root."
        if suffix == ".appimage":
            return [str(path)], "This AppImage will be started. It needs to be allowed to run first."
        return ["/bin/sh", str(path)], "The shell will run this script."

    if suffix in MAC_TYPES:
        if not here_mac:
            raise InstallError(str(path) + " is " + MAC_TYPES[suffix] + ", and this is not macOS.")
        if suffix == ".pkg":
            return ["installer", "-pkg", str(path), "-target", "/"], "The macOS installer will install this. It usually needs an administrator."
        return ["/bin/sh", str(path)], "The shell will run this script."

    raise InstallError(
        "The assistant does not know how to run " + (suffix or "a file with no extension") + ". "
        "It can run: " + ", ".join(known_types()) + "."
    )


def _quote(path: Path) -> str:
    """One argument for PowerShell, with single quotes doubled."""
    return "'" + str(path).replace("'", "''") + "'"


def describe(path_text: str, command: List[str], sentence: str) -> str:
    path = Path(os.path.expanduser(path_text.strip())).resolve()
    lines = [
        "File: " + str(path),
        "Size: " + human_size(path.stat().st_size),
        "SHA-256: " + fingerprint(path),
        "It will run: " + " ".join(command),
        sentence,
        "This runs once, now. Nothing is undone afterwards: an installer can change this computer.",
    ]
    return "\n".join(lines)


def run(command: List[str], timeout: float = 1800.0) -> Tuple[int, str]:
    """Run the command with no shell, and return the exit code and its output."""
    try:
        done = proc.run(command, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        return 127, "The program " + command[0] + " was not found on this computer."
    except subprocess.TimeoutExpired:
        return 124, "It was still running after " + str(int(timeout)) + " seconds, so it was stopped."
    except OSError as exc:
        return 1, "It could not be started: " + str(exc)
    output = ((done.stdout or "") + (done.stderr or "")).strip()
    return done.returncode, output


@registry.command(
    "install",
    "Runs an installer file you name, after showing exactly what it will run and asking each time.",
    "install <path to the installer>",
    category="apps",
    aliases=("installer",),
    example="install C:\\Users\\you\\Downloads\\thing-setup.exe",
)
def cmd_install(ctx, args):
    path_text = " ".join(args).strip()
    if not path_text:
        return fail(
            "Which installer? Type the full path of a file you already have. "
            "For example: install C:\\Users\\you\\Downloads\\thing-setup.exe"
        )
    try:
        command, sentence = plan(path_text, config_path=ctx.config.path)
    except InstallError as exc:
        return fail(str(exc))

    ctx.emit(describe(path_text, command, sentence))
    if not ctx.typed_confirm(
        "INSTALL",
        "Nothing has been run yet. The assistant will run exactly the line above, once.",
    ):
        return ok("Nothing was run.")

    if command[0].lower().endswith(".appimage"):
        try:
            os.chmod(command[0], 0o755)
        except OSError as exc:
            return fail("The AppImage could not be made runnable: " + str(exc))

    code, output = run(command)
    tail = "\n".join(output.splitlines()[-20:]) if output else ""
    if code == 0:
        message = "The installer finished and reported success."
    else:
        message = "The installer finished with code " + str(code) + "."
    if tail:
        message += "\nLast lines of its output:\n" + tail
    return ok(message) if code == 0 else fail(message)
