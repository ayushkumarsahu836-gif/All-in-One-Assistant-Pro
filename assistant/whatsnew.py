"""What is new in a newer version, read from this project's own CHANGELOG.

The words shown here come from the CHANGELOG.md of the release that was found,
fetched from the repository at that tag, so the notice matches the release and
is not written a second time by hand. When the file cannot be read, the notice
says so and gives the release page instead of inventing a summary.

Nothing here downloads or installs anything. The three choices offered with a
notice are: copy the notes, close the notice, or open the download page.
"""
from __future__ import annotations

import re
import urllib.error
import urllib.request
from typing import Callable, List, Optional

from . import __version__, updates

RAW = "https://raw.githubusercontent.com/" + updates.REPO

#: The tags whose notice was closed in this session, so it is not repeated.
_dismissed: List[str] = []


def changelog_url(tag: str = "") -> str:
    """The CHANGELOG of that exact release, or of the main branch."""
    tag = (tag or "").strip()
    if tag:
        return RAW + "/" + tag + "/CHANGELOG.md"
    return RAW + "/main/CHANGELOG.md"


def fetch_text(url: str, timeout: float = updates.TIMEOUT) -> str:
    """Read one public text file. Raises updates.UpdateError in plain words."""
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "All-in-One-Assistant-Pro/" + __version__,
            "Accept": "text/plain",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        raise updates.UpdateError("the notes for that version could not be read (code "
                                  + str(exc.code) + ")") from exc
    except (urllib.error.URLError, OSError, ValueError):
        raise updates.UpdateError("the network could not be reached") from None


def _plain(line: str) -> str:
    """One line of Markdown, as words a voice can read."""
    text = line.strip()
    text = re.sub(r"^#+\s*", "", text)
    text = re.sub(r"^[-*]\s+", "", text)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return " ".join(text.split())


def section(text: str, version: str) -> List[str]:
    """The lines under the version's heading in a changelog, heading left out."""
    wanted = (version or "").strip().lstrip("vV")
    lines = (text or "").splitlines()
    start = -1
    for index, line in enumerate(lines):
        if not line.startswith("## "):
            continue
        heading = line[3:].strip().split()
        if heading and heading[0].lstrip("vV") == wanted:
            start = index + 1
            break
    if start < 0:
        return []
    found: List[str] = []
    for line in lines[start:]:
        if line.startswith("## "):
            break
        found.append(line)
    return found


def notes(text: str, version: str, limit: int = 8) -> List[str]:
    """A short list of what changed: the version's own words, trimmed."""
    kept: List[str] = []
    for line in section(text, version):
        if line.strip().startswith("### "):
            continue
        plain = _plain(line)
        if not plain:
            continue
        kept.append(plain)
        if len(kept) >= limit:
            kept.append("and more, in the changelog on the release page.")
            break
    return kept


def notes_for(tag: str, version: str,
              reader: Optional[Callable[[str], str]] = None) -> str:
    """The notice for one version: its changelog words, or why there are none."""
    read = reader or fetch_text
    try:
        text = read(changelog_url(tag))
    except updates.UpdateError as exc:
        return ("What changed could not be read: " + str(exc)
                + ". The release page lists it.")
    except Exception:
        return "What changed could not be read. The release page lists it."
    lines = notes(text, version)
    if not lines:
        return ("This release has no changelog entry this copy can find. "
                "The release page lists what changed.")
    return "What is new in " + version + ":\n" + "\n".join("  - " + line for line in lines)


def dismiss(tag: str) -> None:
    """Remember, for this session only, that this notice was closed."""
    tag = (tag or "").strip()
    if tag and tag not in _dismissed:
        _dismissed.append(tag)


def was_dismissed(tag: str) -> bool:
    return (tag or "").strip() in _dismissed


def forget() -> None:
    """Forget every dismissal: used by `update notes`, and by the tests."""
    del _dismissed[:]
