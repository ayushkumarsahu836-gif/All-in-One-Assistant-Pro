"""A few headlines, from a feed that needs no key.

Off unless he turns it on. When it is on, the answer is three short headlines
and nothing else; when it is off the answer says how to turn it on, so the
command is never a dead end.
"""
from __future__ import annotations

import urllib.error
import urllib.request
import xml.etree.ElementTree as ElementTree
from typing import Callable, List, Optional

FEED = "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en"
TIMEOUT = 8


class NewsError(Exception):
    """The headlines could not be read. The message is written for the person."""


def fetch_text(url: str, timeout: float = TIMEOUT) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "All-in-One-Assistant-Pro"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as reply:
            return reply.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        raise NewsError("the news feed answered with code " + str(exc.code)) from None
    except (urllib.error.URLError, OSError):
        raise NewsError("the network could not be reached") from None


def headlines(reader: Optional[Callable[[str], str]] = None, count: int = 3) -> List[str]:
    """The first few headline titles, without their source suffix."""
    text = (reader or fetch_text)(FEED)
    try:
        root = ElementTree.fromstring(text)
    except ElementTree.ParseError:
        raise NewsError("the news feed sent something that could not be read") from None
    titles: List[str] = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        if not title:
            continue
        # Google's titles end with " - Source"; drop that so it reads aloud well.
        if " - " in title:
            title = title.rsplit(" - ", 1)[0].strip()
        titles.append(title)
        if len(titles) >= max(1, count):
            break
    if not titles:
        raise NewsError("the news feed had no headlines")
    return titles


def say(reader: Optional[Callable[[str], str]] = None, count: int = 3) -> str:
    """One short sentence with the headlines."""
    titles = headlines(reader=reader, count=count)
    if len(titles) == 1:
        return "One headline: " + titles[0] + "."
    return "Headlines. " + ". ".join(titles) + "."
