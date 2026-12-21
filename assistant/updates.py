"""Checking for a newer version, without ever installing anything.

The check reads the project's public GitHub releases, and when there is no
release yet it reads the tags. The newest tag is compared with the version
this copy is running. Nothing is downloaded, nothing is replaced, and when
there is no network the answer is simply that the check could not be done.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any, Callable, Optional, Tuple

from . import __version__

REPO = "ayushkumarsahu836-gif/All-in-One-Assistant-Pro"
PROJECT_URL = "https://github.com/" + REPO
RELEASES_PAGE = PROJECT_URL + "/releases"
RELEASES_URL = "https://api.github.com/repos/" + REPO + "/releases/latest"
TAGS_URL = "https://api.github.com/repos/" + REPO + "/tags"
TIMEOUT = 8

NO_AUTOMATIC = (
    "Automatic updates are not enabled: this assistant never downloads or "
    "installs anything by itself."
)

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

    When there is something newer, the release page is opened for the person,
    and nothing else happens: no download, no replacement, no install.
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
    return message + opened + " " + KEEPS_SETTINGS + " " + NO_AUTOMATIC
