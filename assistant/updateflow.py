"""The update flow: check, download, install, and the words for each step.

The window draws this; everything a person reads or hears is decided here, so it
can be tested without opening a window and so the same words are used everywhere.

The flow itself lives here too, not in the window: `check` finds out what is
available and what it would download, and `install` downloads and starts it.
Both take plain arguments and return an `Outcome`, so a test can drive every
state with the network and the installer stubbed, and both buttons in the window
- the one in the main window and the one on the settings screen - call the same
two functions. That is what makes the settings button able to update at all: it
used to have a message box of its own and no way to download anything.

Four states after a check, and they must never be confused with each other:

* no update - the newest version is the one running, so there is nothing to
  download and no button to download it with;
* an update - a newer version exists, and the version number is named;
* cannot install here - a newer version exists, but this copy cannot replace
  itself, so the release page is offered instead;
* error - the check itself did not answer.

Progress is reported as whole percent, and announced at wide steps so a screen
reader says something useful instead of interrupting every second.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional, Tuple

from . import __version__, updates

#: The steps at which the download says how far it has got. Quarters are too few
#: for a slow line and every percent is chatter, so tenths it is.
ANNOUNCE_STEPS = (10, 25, 50, 75, 90)


@dataclass(frozen=True)
class Outcome:
    """What one check found, and what it would download. Nothing about a window."""

    state: str
    sentence: str
    version: str = ""
    url: str = ""
    name: str = ""
    size: int = 0
    detail: str = ""

    @property
    def has_file(self) -> bool:
        """True when there is a file to download and run."""
        return self.state == "available" and bool(self.url)


def check(fetch: Optional[Callable[[str], object]] = None,
          can_install: Optional[bool] = None,
          machine_file: Optional[Callable[..., Tuple[str, str, str, int]]] = None) -> Outcome:
    """Look for a newer version and work out what it would download.

    The answer is decided from what the release says, not from the words of a
    message, and nothing is downloaded here. `fetch`, `can_install` and
    `machine_file` exist so a test can drive every state without a network.
    """
    kind, tag, link, message = updates.result(fetch)
    if kind == "error":
        return Outcome("error", message, detail=str(message))
    if kind in ("none", "newest"):
        return Outcome("none", "No update available. You have the newest version, "
                       + __version__ + ".")
    version = str(tag or "").lstrip("vV") or "the newer version"
    installable = updates.can_install_here() if can_install is None else bool(can_install)
    if not installable:
        return Outcome(
            "page",
            "Version " + version + " is available. This copy cannot install over itself, "
            "so the release page has the file.",
            version=version,
        )
    chooser = machine_file or updates.file_for_this_machine
    try:
        _tag, name, url, size = chooser(fetch)
    except Exception as exc:
        return Outcome(
            "page",
            "Version " + version + " is available, but " + str(exc)
            + ". The release page has the file.",
            version=version,
            detail=str(exc),
        )
    return Outcome("available", "Version " + version + " is available.",
                   version=version, url=str(url or ""), name=str(name or ""),
                   size=int(size or 0))


def install(outcome: Outcome, progress: Optional[Callable[[int, int], None]] = None,
            apply: Optional[Callable[..., str]] = None,
            result_path: str = "") -> Outcome:
    """Download the file an Outcome names and start the installer.

    Every failure comes back as an Outcome rather than an exception, because the
    caller is a window that has to say something either way, and a background
    thread that must not take the window down with it.
    """
    if not outcome.has_file:
        return Outcome("failed", "There is nothing to install.",
                       version=outcome.version, detail="no file to download")
    runner = apply or updates.apply_update
    try:
        if runner is updates.apply_update:
            said = runner(outcome.url, outcome.name, outcome.size, progress=progress,
                          result_path=result_path)
        else:
            said = runner(outcome.url, outcome.name, outcome.size, progress=progress)
    except Exception as exc:
        return Outcome("failed",
                       "The update did not finish: " + str(exc) + ". Nothing was replaced.",
                       version=outcome.version, detail=str(exc))
    return Outcome("installing", str(said or installing_text()), version=outcome.version)


def open_from_settings(window, fallback: Optional[Callable[[], None]] = None) -> bool:
    """What the settings screen's Check for updates button does.

    One flow, two buttons: it hands over to the window's own check, which is the
    one that can download and install. The fallback is only for a copy with no
    window behind the settings screen, so a button that can only report is the
    exception rather than the rule. Returns whether the window took it.
    """
    opener = getattr(window, "check_for_updates", None)
    if callable(opener):
        opener()
        return True
    if callable(fallback):
        fallback()
    return False


def check_state(result_text: str, tag: str, can_install: bool) -> Tuple[str, str]:
    """(state, the sentence to show) from one update check.

    state is "none", "available", "page" or "error".
    """
    text = (result_text or "").strip()
    if not text:
        return "error", "The check did not answer. Try again."
    lowered = text.lower()
    if "could not check" in lowered or "no published release" in lowered:
        return "error", text
    if "newer version is available" in lowered:
        version = tag.lstrip("vV") or "the newer version"
        if not can_install:
            return "page", ("Version " + version + " is available. This copy cannot install "
                            "over itself, so the release page has the file.")
        return "available", "Version " + version + " is available."
    return "none", "No update available. You have the newest version, " + __version__ + "."


def progress_text(written: int, expected: int) -> str:
    """How far the download has got, in words a screen reader can read out."""
    if expected and expected > 0:
        percent = int(max(0, min(100, written * 100 / expected)))
        return "Downloading the update: " + str(percent) + " percent."
    megabytes = int(max(0, written) / (1024 * 1024))
    return "Downloading the update: " + str(megabytes) + " megabytes so far."


def announcement(written: int, expected: int, announced) -> str:
    """The next thing worth saying about the download, or "" for silence.

    announced is the set of steps already said; it is updated here.
    """
    if not expected or expected <= 0:
        return ""
    percent = int(max(0, min(100, written * 100 / expected)))
    for step in ANNOUNCE_STEPS:
        if percent >= step and step not in announced:
            announced.add(step)
            return "Downloading the update, " + str(step) + " percent."
    return ""


def installing_text() -> str:
    return ("The update has downloaded. Installing it now: this window closes and the new "
            "version opens by itself.")


def done_text(version: str = "") -> str:
    """The line the new copy says when it comes back up."""
    if version:
        return "Updated to version " + version.lstrip("vV") + "."
    return "The update is installed."


def _marker_path(config_path) -> Path:
    return Path(config_path).parent / "last-run-version.txt"


def version_before(config_path) -> str:
    """The version that ran last time, or "" when this is the first run."""
    try:
        return _marker_path(config_path).read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def remember_version(config_path, version: str = __version__) -> None:
    """Record the version running now, so the next start can tell it changed."""
    try:
        _marker_path(config_path).write_text((version or "").strip() + "\n", encoding="utf-8")
    except OSError:
        pass


def updated_since_last_run(config_path) -> str:
    """The version this start has just been updated to, or "" when nothing changed.

    This is how the person learns the update worked: the new copy says so on the
    way in, because the copy that downloaded it was closed by the installer and
    could not stay to tell him.
    """
    was = version_before(config_path)
    remember_version(config_path, __version__)
    if not was:
        return ""
    if updates.version_tuple(__version__) <= updates.version_tuple(was):
        return ""
    return __version__


def result_path(config_path) -> str:
    """Where the setup writes what it answered, beside the settings file."""
    return str(Path(config_path).parent / "update-result.txt")


def take_failed_update(config_path) -> str:
    """What to say when the last install did not finish, or "" when it did.

    The copy that downloads the update is closed by the setup, so it cannot stay
    to report. The setup's own answer is written down, and the copy that comes
    back reads it: a failed install says so plainly instead of leaving him on the
    old version with nothing said.
    """
    place = Path(result_path(config_path))
    try:
        answered = place.read_text(encoding="utf-8").strip()
    except OSError:
        return ""
    try:
        place.unlink()
    except OSError:
        pass
    if not answered or answered == "0":
        return ""
    return ("The update did not finish: the installer answered " + answered
            + ", and this is still version " + __version__ + ". Nothing was replaced. "
            "Check for updates can try again.")
