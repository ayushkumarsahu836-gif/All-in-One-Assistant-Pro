"""The update flow, as words and states rather than widgets.

The window draws this; everything a person reads or hears is decided here, so it
can be tested without opening a window and so the same words are used everywhere.

Three states after a check, and they must never be confused with each other:

* no update - the newest version is the one running, so there is nothing to
  download and no button to download it with;
* an update - a newer version exists, and the version number is named;
* cannot install here - a newer version exists, but this copy cannot replace
  itself, so the release page is offered instead.

Progress is reported as whole percent, and announced at wide steps so a screen
reader says something useful instead of interrupting every second.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional, Tuple

from . import __version__, updates

#: The steps at which the download says how far it has got. Quarters are too few
#: for a slow line and every percent is chatter, so tenths it is.
ANNOUNCE_STEPS = (10, 25, 50, 75, 90)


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
