"""Allow, ask or deny, before a command runs.

Adapted from the Freefall project's safety gate (MIT, see
third_party/freefall/NOTICE.md). Freefall checks a stream of screen commands a
model writes, one line at a time; this checks the commands this assistant
already has, and it does it in one place - ``assistant.cli.dispatch`` - so a
typed line, a step of a plan and a model's tool call all pass through it before
anything runs.

Three answers, and only three:

* deny, with no way around it. Text that would run something which deletes or
  reformats a disk, stops the computer, turns Windows Defender off, clears an
  event log, or starts this assistant a second time. In this program that text
  can only arrive through the ``type`` command (typing into another window) and
  the ``install`` command, so those are the two it is checked on.
* ask, where nothing else would. A click on a control whose own name says
  Delete, Send, Pay, Sign in or the like, and a key combination that closes a
  window or deletes a file for good. Those ask for a typed word rather than a
  yes, because a reflex yes is how a stray Delete gets pressed.
* allow everything else.

A command that asks its own question is left to ask it: the gate never asks
twice. When the gate does ask, it marks the context (``Context.gate_asked``), so
a command that would have asked the same thing stays quiet. That is why the
``click`` command checks that flag before its own question.

The deny list is Freefall's, cut down to what this program can reach. The words
that make a control name risky are Freefall's idea too, with his own Hindi and
Hinglish words added, because those are the words he says.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional, Sequence


@dataclass(frozen=True)
class Verdict:
    """What the gate decided, and the words to say if it asks."""

    decision: str  # "allow", "ask" or "deny"
    why: str = ""
    question: str = ""
    #: The word the person must type to go ahead. Empty means a plain yes.
    word: str = ""


ALLOW = Verdict("allow")


def deny(why: str) -> Verdict:
    return Verdict("deny", why=why)


def ask(question: str, why: str = "", word: str = "") -> Verdict:
    return Verdict("ask", why=why, question=question, word=word)


#: Where a shell word counts as a command rather than as part of a sentence.
#: After one of these, the next word is a command.
_BREAKS = ";|&(){}\n\r"


def _at_command_position(text: str, start: int) -> bool:
    """True when the match at *start* begins a command, not prose.

    "remember to delete the old file" is a sentence; "delete old.txt" typed into
    a terminal is a command. Only the second is refused, so the check looks at
    what comes before the word: nothing, or the end of a command.
    """
    before = text[:start].rstrip()
    if not before:
        return True
    if before[-1] in _BREAKS:
        return True
    # A shell that is being started with the rest of the line as its command.
    return bool(re.search(r"(?:^|[;&|(])\s*(?:cmd(?:\.exe)?|powershell(?:\.exe)?|pwsh|call|start|bash|sh"
                          r"|python(?:\.exe)?|py|pythonw|wscript|cscript)\b"
                          r"[^;&|]*$", before, re.I))


def _find(pattern: re.Pattern, text: str) -> bool:
    for match in pattern.finditer(text):
        if _at_command_position(text, match.start()):
            return True
    return False


#: Commands that delete, reformat or stop something, in the shape Windows,
#: PowerShell and a POSIX shell spell them.
_VERBS_WITH_ARGUMENT = (
    (re.compile(r"\b(?:del|erase|rd|rmdir|deltree)\b(?=\s+\S)", re.I), "deletes files"),
    (re.compile(r"\brm\b(?=\s+-|\s+\S)", re.I), "deletes files"),
    (re.compile(r"\b(?:format|format-volume)\b(?=\s+[a-z]:|\s+/)", re.I), "formats a disk"),
    (re.compile(r"\b(?:mkfs(?:\.\w+)?|shred|truncate)\b(?=\s+\S)", re.I), "destroys a disk or a file"),
    (re.compile(r"\bdd\b(?=[^;&|]*\bif=)", re.I), "writes over a disk"),
    (re.compile(r"\bremove-item\b(?=\s+\S)", re.I), "deletes files"),
    (re.compile(r"\b(?:clear-disk|initialize-disk|remove-partition|remove-volume)\b", re.I),
     "destroys a disk"),
    (re.compile(r"\b(?:stop-computer|restart-computer)\b", re.I), "stops the computer"),
    (re.compile(r"\b(?:stop-process|taskkill)\b(?=\s+\S)", re.I), "stops a program by force"),
    (re.compile(r"\bcipher\b(?=[^;&|]*\s/w\b)", re.I), "wipes free space on a disk"),
    (re.compile(r"\bwevtutil\b(?=[^;&|]*\bcl\b)", re.I), "clears an event log"),
    (re.compile(r"\bnetsh\b(?=[^;&|]*\badvfirewall\b[^;&|]*\boff\b)", re.I), "turns the firewall off"),
    (re.compile(r"\b(?:set-mppreference|add-mppreference)\b(?=[^;&|]*-[a-z]*(?:disable|exclusion))", re.I),
     "turns Windows Defender off or opens a hole in it"),
)

#: Commands that are dangerous on their own, with no argument needed.
_BARE = (
    (re.compile(r"\b(?:diskpart|bcdedit)\b", re.I), "changes how the computer starts"),
    (re.compile(r"\b(?:shutdown|reboot|halt|poweroff)\b", re.I), "stops the computer"),
    (re.compile(r"\bsc\b(?=[^;&|]*\bdelete\b)", re.I), "deletes a Windows service"),
    (re.compile(r"\breg\b(?=[^;&|]*\b(?:delete|import|restore)\b)", re.I), "changes the registry"),
    (re.compile(r"\bvssadmin\b(?=[^;&|]*\bdelete\b)", re.I), "deletes the backup copies of files"),
    (re.compile(r"\bwmic\b(?=[^;&|]*\bshadowcopy\b[^;&|]*\bdelete\b)", re.I),
     "deletes the backup copies of files"),
    (re.compile(r"\b(?:invoke-expression|iex)\b", re.I), "runs text as a command"),
    (re.compile(r"\b(?:powershell|pwsh)(?:\.exe)?\b[^;&|]*\s-(?:e|en|enc|encodedcommand)\b", re.I),
     "runs a hidden command"),
)

#: Starting this assistant a second time, behind the first one's back. Freefall
#: refuses this too (public issue #63): two copies fight over one screen.
_SELF_START = re.compile(
    r"\b(?:main\.py|run\.bat|aio\.exe|assistant\.exe|all-in-one-assistant-pro(?:\.exe)?)\b",
    re.I,
)


def dangerous(text: str) -> str:
    """Why this text must not be run or typed, or "" when it is fine."""
    body = (text or "").strip()
    if not body:
        return ""
    for pattern, why in _VERBS_WITH_ARGUMENT:
        if _find(pattern, body):
            return "this text runs a command that " + why
    for pattern, why in _BARE:
        if _find(pattern, body):
            return "this text runs a command that " + why
    if _find(_SELF_START, body):
        return "this text would start a second copy of this assistant"
    return ""


def has_line_break(text: str) -> bool:
    """True when typing this text would press Return in the middle of it.

    In a message or an email, that sends it. Freefall refuses to treat that as
    an ordinary typing action, and so does this.
    """
    return any(character in (text or "") for character in ("\n", "\r", "\u2028", "\u2029"))


#: The words that make a control worth asking about, grouped the way a person
#: would say them. His own words are here because they are the ones he uses.
RISKY_NAMES = (
    ("delete", ("delete", "delete all", "delete selected", "remove", "erase", "discard",
                "clear all", "empty", "hatao", "hata do", "mitao")),
    ("send", ("send", "send now", "submit", "post", "publish", "share", "bhejo", "bhej do")),
    ("pay", ("pay", "pay now", "buy", "buy now", "purchase", "checkout", "place order",
             "order now", "subscribe", "donate", "payment", "khareed", "khareedo")),
    ("sign in", ("sign in", "signin", "log in", "login", "unlock", "verify",
                 "password", "passcode", "pin")),
    ("sign", ("sign", "signature", "sign now")),
    ("reset", ("reset", "uninstall", "remove account", "delete account", "deactivate")),
)

#: Key combinations that close a window, quit a program or delete for good.
CLOSE_COMBOS = frozenset({
    "alt f4", "alt+f4", "control w", "ctrl w", "control+w", "ctrl+w",
    "control q", "ctrl q", "control+q", "ctrl+q", "shift delete", "shift+delete",
    "control shift w", "ctrl shift w",
})


def _normalise_keys(text: str) -> str:
    return " ".join((text or "").replace("+", " ").replace("-", " ").split()).lower()


def risky_name(name: str) -> str:
    """The category a control's own name falls in, or "" when it is ordinary."""
    wanted = " ".join((name or "").lower().split())
    if not wanted:
        return ""
    for category, words in RISKY_NAMES:
        for word in words:
            if wanted == word:
                return category
            if re.search(r"(?:^|\W)" + re.escape(word) + r"(?:\W|$)", wanted):
                return category
    return ""


def _name_of_number(number: str) -> str:
    """The name of a control that was listed by ``numbers``, when it is known."""
    try:
        from . import uia

        return uia.name_of(int(number)) or ""
    except Exception:
        return ""


def check(name: str, args: Sequence[str], control_name: Optional[str] = None) -> Verdict:
    """The verdict for one command, before it runs."""
    command = (name or "").strip().lower()
    words = [str(word) for word in (args or [])]
    joined = " ".join(words).strip()

    if command == "type":
        reason = dangerous(joined)
        if reason:
            return deny(reason + ", so it was not typed. Say it another way if it is meant for a person.")
        # The command asks its own question, and adds the typed word SEND when
        # the text carries a line break.
        return ALLOW

    if command == "install":
        reason = dangerous(joined)
        if reason:
            return deny(reason + ", so it was not run.")
        return ALLOW

    if command in ("click", "doubleclick", "rightclick"):
        target = joined
        if target.isdigit():
            target = control_name or _name_of_number(target)
        category = risky_name(target)
        if category:
            return ask(
                "The thing being clicked is called \"" + target + "\", and that is a "
                + category + " control. Clicking it " + _consequence(category) + ".",
                why="a control named " + category,
                word=category.upper(),
            )
        return ALLOW

    if command == "press":
        combo = _normalise_keys(joined)
        if combo in {_normalise_keys(item) for item in CLOSE_COMBOS}:
            return ask(
                "That combination closes the window or deletes for good, and anything "
                "unsaved in it is lost.",
                why="a combination that closes or deletes",
            )
        return ALLOW

    return ALLOW


def _consequence(category: str) -> str:
    """What pressing that kind of control does, in plain words."""
    return {
        "delete": "deletes something, and it may not come back",
        "send": "sends what is there, and a message cannot be unsent",
        "pay": "spends money",
        "sign in": "signs in or unlocks something",
        "sign": "puts a signature on a document",
        "reset": "resets or removes something for good",
    }.get(category, "changes something that may not be undoable")


def describe() -> str:
    """What the gate does, for the help and for `doctor`."""
    return ("Before anything runs, it is checked: dangerous commands are refused, and a click on "
            "Delete, Send, Pay or Sign in, or a key that closes a window, asks first.")
