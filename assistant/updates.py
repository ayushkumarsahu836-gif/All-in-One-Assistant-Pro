"""Checking for a newer version, without ever installing anything.

The check reads the project's public GitHub releases, and when there is no
release yet it reads the tags. The newest tag is compared with the version
this copy is running. Nothing is downloaded, nothing is replaced, and when
there is no network the answer is simply that the check could not be done.
"""
from __future__ import annotations

import json
import os
import platform as platform_module
import re
import sys
import tempfile
import urllib.error
import urllib.request
from typing import Any, Callable, Optional, Tuple

from . import proc
from . import __version__

REPO = "ayushkumarsahu836-gif/All-in-One-Assistant-Pro"
PROJECT_URL = "https://github.com/" + REPO
RELEASES_PAGE = PROJECT_URL + "/releases"
RELEASES_URL = "https://api.github.com/repos/" + REPO + "/releases/latest"
TAGS_URL = "https://api.github.com/repos/" + REPO + "/tags"
TIMEOUT = 8

NO_AUTOMATIC = (
    "Nothing is downloaded or installed until you say yes: this assistant never "
    "does either by itself."
)

INSTALLER_SUFFIX = "-x64-setup.exe"

#: The end of the file name each platform downloads from a release.
PLATFORM_FILES = {
    "windows": "-x64-setup.exe",
    "macos": "-macos-arm64",
    "linux": "-linux-x64",
    "android": "-android.apk",
}

#: What to call each platform when talking to the person using it.
PLATFORM_NAMES = {"windows": "Windows", "macos": "Mac", "linux": "Linux",
                  "android": "Android"}

KEEPS_SETTINGS = (
    "Installing the newer setup over the old one keeps your settings: they live "
    "in your own user folder, not in the program folder."
)


class UpdateError(Exception):
    """The check could not be done. The message is written for the user."""


class NoRelease(UpdateError):
    """The project is published, but it has no release and no tag yet."""


def fetch_json(url: str, timeout: float = TIMEOUT) -> Any:
    """Read one public JSON document. Raises UpdateError with plain words."""
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "All-in-One-Assistant-Pro/" + __version__,
            "Accept": "application/vnd.github+json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise UpdateError("the project has no published release yet") from exc
        raise UpdateError("GitHub answered with code " + str(exc.code)) from exc
    except (urllib.error.URLError, OSError, ValueError):
        raise UpdateError("the network could not be reached") from None
    try:
        return json.loads(body)
    except ValueError:
        raise UpdateError("GitHub sent something that could not be read") from None


def version_tuple(text: str) -> Tuple[int, int, int]:
    """1.2.0, v1.2 and 1.2.0-beta all become (1, 2, 0)."""
    cleaned = (text or "").strip().lower()
    if cleaned.startswith("v"):
        cleaned = cleaned[1:]
    parts = []
    for piece in re.split(r"[.\-+ ]", cleaned):
        digits = re.match(r"\d+", piece)
        if digits:
            parts.append(int(digits.group()))
    while len(parts) < 3:
        parts.append(0)
    return parts[0], parts[1], parts[2]


def is_newer(candidate: str, current: str = __version__) -> bool:
    return version_tuple(candidate) > version_tuple(current)


def latest(fetch: Optional[Callable[[str], Any]] = None) -> Tuple[str, str]:
    """The newest published tag, and the page to get it from."""
    reader = fetch or fetch_json
    data: Any = None
    try:
        data = reader(RELEASES_URL)
    except UpdateError:
        data = None
    if isinstance(data, dict) and data.get("tag_name"):
        return str(data["tag_name"]), str(data.get("html_url") or RELEASES_PAGE)

    tags = reader(TAGS_URL)
    if not isinstance(tags, list):
        raise UpdateError("the answer from GitHub could not be understood")
    best = ""
    for entry in tags:
        name = str(entry.get("name", "")) if isinstance(entry, dict) else ""
        if name and (not best or version_tuple(name) > version_tuple(best)):
            best = name
    if not best:
        raise NoRelease("the project has no published release or tag yet")
    return best, RELEASES_PAGE


def result(fetch: Optional[Callable[[str], Any]] = None):
    """(kind, tag, link, message). kind is newer, newest, none or error."""
    try:
        tag, link = latest(fetch)
    except NoRelease:
        return (
            "none",
            "",
            PROJECT_URL,
            "There is no published release yet, so there is nothing newer to offer. "
            "You are on version " + __version__ + ". The project page is "
            + PROJECT_URL + ". " + NO_AUTOMATIC,
        )
    except UpdateError as exc:
        return (
            "error",
            "",
            RELEASES_PAGE,
            "I could not check for a new version: " + str(exc)
            + ". You are on version " + __version__ + ". Nothing was downloaded. "
            + NO_AUTOMATIC,
        )
    if is_newer(tag):
        return (
            "newer",
            tag,
            link,
            "A newer version is available: " + tag.lstrip("vV")
            + ". You are on version " + __version__ + ". Get it here: " + link + ".",
        )
    return (
        "newest",
        tag,
        PROJECT_URL,
        "You have the newest version, " + __version__ + ". The project page is "
        + PROJECT_URL + ". " + NO_AUTOMATIC,
    )


def check(fetch: Optional[Callable[[str], Any]] = None,
          open_page: Optional[Callable[[str], Tuple[bool, str]]] = None) -> str:
    """One answer for the user: newer, newest, or could not check.

    This is the plain check with no download in it. The window adds the
    download and the install after a yes; the console offers the same, so the
    words here stay true for both: nothing happens until the person says yes.
    """
    kind, _tag, link, message = result(fetch)
    if kind != "newer":
        return message
    opened = ""
    if open_page is not None:
        try:
            did_open, said = open_page(link)
        except Exception:
            did_open, said = False, ""
        if did_open:
            opened = " The release page is open in your browser."
        elif said:
            opened = " The browser did not open it: " + said + "."
    return (message + opened + " " + KEEPS_SETTINGS + " In the window, Check for updates can "
            "download and install it for you after you say yes. " + NO_AUTOMATIC)


class NoInstaller(UpdateError):
    """The newer release has no setup file for this machine."""


def release(fetch: Optional[Callable[[str], Any]] = None) -> dict:
    """The newest release, with its tag, page and assets."""
    reader = fetch or fetch_json
    data = reader(RELEASES_URL)
    if not isinstance(data, dict) or not data.get("tag_name"):
        raise NoRelease("the project has no published release yet")
    return data


def installer(fetch: Optional[Callable[[str], Any]] = None) -> Tuple[str, str, str, int]:
    """(tag, file name, download address, size in bytes) for the Windows setup."""
    data = release(fetch)
    tag = str(data.get("tag_name") or "")
    for asset in data.get("assets") or []:
        if not isinstance(asset, dict):
            continue
        name = str(asset.get("name") or "")
        if name.endswith(INSTALLER_SUFFIX):
            url = str(asset.get("browser_download_url") or "")
            size = int(asset.get("size") or 0)
            if url:
                return tag, name, url, size
    raise NoInstaller("the newer release has no Windows setup file attached to it")


def is_android() -> bool:
    """True when this copy is the Android app.

    The Python inside the phone app runs on Linux, so sys.platform alone says
    "linux" there and would hand a phone a desktop Linux program to run. Three
    signals are checked: the phone app names itself, a Python built for Android
    answers the second, and the Android system folders answer the third.
    """
    chosen = os.environ.get("ALLINONE_PLATFORM", "").strip().lower()
    if chosen:
        return chosen == "android"
    if hasattr(sys, "getandroidapilevel"):
        return True
    return bool(os.environ.get("ANDROID_DATA") or os.environ.get("ANDROID_ROOT"))


def this_platform(name: str = "") -> str:
    """windows, macos, linux or android, worked out from the machine we are on."""
    if not name and is_android():
        return "android"
    name = name or sys.platform
    if name.startswith("win"):
        return "windows"
    if name == "darwin":
        return "macos"
    if name in ("android", "linux-android", "linux_android"):
        return "android"
    return "linux"


def platform_of_asset(name: str) -> str:
    """Which machine a release file is for, or "" when it is for none of them.

    Every download the updater can see goes through this, so a file can only be
    handed to the machine it was built for. A phone build is named android and
    is never offered to a computer.
    """
    low = (name or "").lower()
    if low.endswith("-setup.exe") or low.endswith(".msi") or low.endswith("-win32.exe"):
        return "windows"
    if "-macos" in low:
        return "macos"
    if "-linux-" in low or low.endswith(".deb") or low.endswith(".appimage"):
        return "linux"
    if low.endswith(".apk"):
        return "android"
    return ""


def can_install_here(name: str = "") -> bool:
    """True when the download for this machine can replace this copy itself.

    Only the Windows copy can: its download is a setup program that installs
    over the old one. On a Mac or on Linux the download is the program itself,
    and a running program cannot swap itself out from inside the window, so
    the person is pointed at the file instead of being promised an install. The
    phone is the same: Android replaces an app by installing the newer APK, so
    the app opens the file and Android asks before the app is replaced.
    """
    return this_platform(name) == "windows"


def file_for_this_machine(fetch: Optional[Callable[[str], Any]] = None,
                          name: str = "",
                          machine: str = "",
                          bits: Optional[int] = None) -> Tuple[str, str, str, int]:
    """(tag, file name, download address, size) for this computer.

    The Windows copy gets the setup file, a Mac gets the macOS build and Linux
    gets the Linux build, so nobody is handed a file their machine cannot run.
    """
    here = this_platform(name)
    intel_mac = False
    if here == "macos":
        chip = machine or platform_module.machine()
        intel_mac = chip not in ("arm64", "aarch64")
    data = release(fetch)
    tag = str(data.get("tag_name") or "")
    wanted = []
    for asset in data.get("assets") or []:
        if not isinstance(asset, dict):
            continue
        asset_name = str(asset.get("name") or "")
        if platform_of_asset(asset_name) != here:
            continue
        if here == "macos":
            # One universal file runs on both kinds of Mac, so it is offered to
            # both. A release with separate files only offers the one this Mac
            # can run: arm64 for Apple silicon, x64 for Intel.
            low = asset_name.lower()
            if "-macos-universal" in low:
                pass
            elif intel_mac and "-macos-x64" in low:
                pass
            elif not intel_mac and "-macos-arm64" in low:
                pass
            else:
                continue
        if str(asset.get("browser_download_url") or ""):
            wanted.append(asset)
    if here == "windows":
        # A 32-bit Windows machine must never be handed the 64-bit setup, and the
        # slim setup is the one without the hearing engine, so neither is picked
        # by accident: the plain setup for a 64-bit machine, the 32-bit program
        # for a 32-bit one.
        wide = 64 if bits is None else bits
        if wide >= 64:
            full = [a for a in wanted
                    if str(a.get("name") or "").lower().endswith("-setup.exe")]
            wanted = full or wanted
        else:
            small = [a for a in wanted
                     if str(a.get("name") or "").lower().endswith("-win32.exe")]
            wanted = small or wanted
    if here == "macos":
        # The universal file first when there is one: it is the only file that
        # runs on an Intel Mac and an Apple silicon Mac alike.
        whole = [a for a in wanted
                 if "-macos-universal" in str(a.get("name") or "").lower()]
        wanted = whole or wanted
    if here == "linux":
        # The plain build is the one a person can just run; the package is
        # there for anyone who wants to install it properly.
        plain = [a for a in wanted if not str(a.get("name") or "").lower().endswith(".deb")]
        wanted = plain or wanted
    if not wanted:
        if here == "macos" and intel_mac:
            raise NoInstaller(
                "the newer release has no file for an Intel Mac, only for Apple silicon")
        raise NoInstaller("the newer release has no file for "
                           + PLATFORM_NAMES[here] + " attached to it")
    chosen = wanted[0]
    return (tag, str(chosen.get("name") or ""),
            str(chosen.get("browser_download_url") or ""),
            int(chosen.get("size") or 0))


def download(url: str, destination: str, expected_size: int = 0,
             timeout: float = 120.0, progress: Optional[Callable[[int, int], None]] = None) -> str:
    """Fetch the setup file to destination, and check it is all there.

    progress is called with (bytes so far, bytes expected) as it goes, so the
    window can say how far along it is instead of leaving the person guessing.
    """
    import os

    request = urllib.request.Request(
        url, headers={"User-Agent": "All-in-One-Assistant-Pro/" + __version__})
    partial = destination + ".part"
    written = 0
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response, \
                open(partial, "wb") as handle:
            while True:
                chunk = response.read(65536)
                if not chunk:
                    break
                handle.write(chunk)
                written += len(chunk)
                if progress is not None:
                    try:
                        progress(written, expected_size)
                    except Exception:
                        pass
    except (urllib.error.URLError, OSError) as exc:
        try:
            os.remove(partial)
        except OSError:
            pass
        raise UpdateError("the download did not finish: " + str(exc)) from None
    if expected_size and written != expected_size:
        try:
            os.remove(partial)
        except OSError:
            pass
        raise UpdateError("the download was " + str(written) + " bytes but should have been "
                          + str(expected_size) + ", so it was thrown away")
    os.replace(partial, destination)
    return destination


def restart_target() -> str:
    """The program to start again after the update, or "" when there is none.

    A packaged copy knows the file it was started from, and that is the file the
    setup replaces, so that is the one to start again. A copy run from source
    has nothing to restart, and says so rather than pretending.
    """
    if getattr(sys, "frozen", False):
        return str(sys.executable or "")
    return ""


def apply_update(url: str, name: str, size: int = 0,
                 progress: Optional[Callable[[int, int], None]] = None,
                 launcher: Optional[Callable[[str], None]] = None,
                 downloader: Optional[Callable[..., str]] = None,
                 result_path: str = "") -> str:
    """Download, check, install without a question, and come back on the new copy.

    The setup runs with its silent switches, waits for this copy to close, and
    then starts the new copy again, so the person ends up back in the app on the
    new version. Every failure is one short sentence saying which step failed.
    """
    if not can_install_here():
        which = PLATFORM_NAMES[this_platform()]
        raise UpdateError("this is the " + which + " copy, and it updates from the "
                          "release page instead of installing over itself")
    again = restart_target()
    if not again:
        raise UpdateError("this copy was not started from the installed program, so it "
                          "cannot start the new one again")
    folder = tempfile.mkdtemp(prefix="aio-update-")
    target = os.path.join(folder, name or "setup.exe")
    fetch = downloader or download
    try:
        fetch(url, target, size, progress=progress)
    except UpdateError:
        raise
    except Exception as exc:
        raise UpdateError("the download failed: " + str(exc)) from None
    if not os.path.exists(target):
        raise UpdateError("the download failed: the file was not written")
    if not is_windows_program(target):
        raise UpdateError("the download was not a Windows setup file, so it was not run")
    script = write_update_script(folder, target, again, result_path=result_path)
    runner = launcher or _launch_detached
    try:
        runner(script)
    except Exception as exc:
        raise UpdateError("the install could not start: " + str(exc)) from None
    return ("The update is installing now, and the app will come back on the new "
            "version by itself.")


def is_windows_program(path: str) -> bool:
    """True when the file starts with MZ, as every Windows program does.

    A download that is really an error page, or one that stopped early, is
    refused here, where it can be said out loud, instead of being handed to
    Windows and failing with nothing to show for it.
    """
    try:
        with open(path, "rb") as handle:
            return handle.read(2) == b"MZ"
    except OSError:
        return False


def write_update_script(folder: str, setup: str, again: str,
                        result_path: str = "") -> str:
    """Write the short command file that installs, then comes back.

    One long command line carrying several quoted paths is what Windows gets
    wrong: `cmd /c` drops the outer pair of quotes, so the setup is started with
    a stray quote in its path and nothing runs at all. A command file puts one
    path on each line, where no quote can be misread, and `start /wait` holds
    the file open until the setup has finished, so the app comes back only once
    the new copy is in place.

    `/FORCECLOSEAPPLICATIONS`, not `/CLOSEAPPLICATIONS`. The polite one asks
    Restart Manager to close the running copy, and a packaged copy of this
    program does not answer that request: the setup then stops on a message box
    saying it could not close every application, and in a silent install nobody
    sees that box, so nothing is replaced and the old version stays open. The
    forced close does close it, and the setup finishes in seconds. Proven on a
    Windows machine with Inno Setup's own log.
    """
    script = os.path.join(folder, "finish-update.cmd")
    lines = [
        "@echo off",
        'start "" /wait "' + setup + '" /SILENT /FORCECLOSEAPPLICATIONS /NORESTART',
    ]
    if result_path:
        # What the setup answered, written down where the copy that comes back
        # can read it. Without this a setup that could not replace a locked file
        # leaves the old copy running and says nothing at all about it.
        lines.append('> "' + result_path + '" echo %ERRORLEVEL%')
    lines.append('start "" "' + again + '"')
    with open(script, "w", encoding="utf-8", newline="") as handle:
        handle.write("\r\n".join(lines) + "\r\n")
    return script


def _launch_detached(script: str) -> None:
    """Start the command file so it outlives this copy, then come back on the new one."""
    import subprocess

    flags = 0
    if sys.platform.startswith("win"):
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
            subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    proc.popen(["cmd", "/c", "call", script] if sys.platform.startswith("win") else ["sh", script],
               creationflags=flags)


def install(setup_path: str) -> str:
    """Run the setup file that was just downloaded. Only ever after a yes."""
    if not can_install_here():
        which = PLATFORM_NAMES[this_platform()]
        raise UpdateError(
            "this is the " + which + " copy, and it cannot install over itself. "
            "The new version is on the release page: " + RELEASES_PAGE)
    try:
        proc.popen([setup_path, "/SILENT", "/FORCECLOSEAPPLICATIONS", "/NORESTART"])
    except OSError as exc:
        raise UpdateError("the setup file could not be started: " + str(exc)) from None
    return "The new version is installing itself now. This copy can be closed."
