"""Looking through folders, and careful deletion."""
from __future__ import annotations

import fnmatch
import os
from pathlib import Path
from typing import List, Optional

from .. import winutil
from ..registry import registry
from ..result import fail, ok

MAX_LISTED = 40
MAX_FOUND = 40


def resolve(path_text: str) -> Path:
    expanded = os.path.expandvars(os.path.expanduser(path_text.strip()))
    return Path(expanded)


def _protected(path: Path) -> Optional[str]:
    """A reason this path must never be deleted, or None."""
    text = str(path).lower()
    if path == Path(path.anchor):
        return "that is the top of a drive"
    if len(path.parts) <= 2:
        return "that is too close to the top of a drive"
    guarded = ("windows", "program files", "program files (x86)", "programdata", "system32")
    lowered_parts = [part.lower() for part in path.parts]
    for name in guarded:
        if name in lowered_parts:
            return "that is a Windows system folder"
    if "appdata" in lowered_parts and len(path.parts) <= 5:
        return "that is a shared settings folder"
    if text.endswith(".exe") and "downloads" not in text:
        return "programs are not deleted by this assistant"
    return None


@registry.command(
    "files",
    "Lists what is in a folder, or in your home folder.",
    "files [folder]",
    category="files",
    aliases=("dir", "ls"),
    example="files Downloads",
)
def cmd_files(ctx, args):
    target = resolve(" ".join(args)) if args else Path.home()
    if not target.exists():
        return fail("That folder does not exist: " + str(target))
    if not target.is_dir():
        return fail(str(target) + " is a file, not a folder. Use open to open it.")
    try:
        entries = sorted(target.iterdir(), key=lambda item: (not item.is_dir(), item.name.lower()))
    except OSError as exc:
        return fail("That folder could not be read: " + str(exc))
    if not entries:
        return ok("The folder " + str(target) + " is empty.")
    lines = ["In " + str(target) + ":"]
    shown = 0
    for entry in entries[:MAX_LISTED]:
        try:
            size = entry.stat().st_size
        except OSError:
            size = 0
        if entry.is_dir():
            lines.append("  folder  " + entry.name)
        else:
            lines.append("  file    " + entry.name + "  " + str(size) + " bytes")
        shown += 1
    if len(entries) > shown:
        lines.append("  and " + str(len(entries) - shown) + " more.")
    return ok("\n".join(lines))


@registry.command(
    "find",
    "Finds files by part of their name.",
    "find <part of the name> [folder]",
    category="files",
    aliases=("khojo",),
    example="find invoice Documents",
)
def cmd_find(ctx, args):
    if not args:
        return fail("What name should I look for? For example: find invoice")
    pattern = args[0]
    start = resolve(" ".join(args[1:])) if len(args) > 1 else Path.home()
    if not start.is_dir():
        return fail("That is not a folder: " + str(start))
    found: List[Path] = []
    try:
        for root, dirs, names in os.walk(start):
            dirs[:] = [name for name in dirs if not name.startswith(".")]
            for name in names:
                if fnmatch.fnmatch(name.lower(), "*" + pattern.lower() + "*"):
                    found.append(Path(root) / name)
                    if len(found) >= MAX_FOUND:
                        raise StopIteration
    except StopIteration:
        pass
    except OSError as exc:
        return fail("The search stopped early: " + str(exc))
    if not found:
        return ok("No file with " + pattern + " in its name was found in " + str(start) + ".")
    lines = ["Found " + str(len(found)) + " matching files:"]
    for path in found:
        lines.append("  " + str(path))
    return ok("\n".join(lines))


@registry.command(
    "delete",
    "Moves one file to the Recycle Bin. Off by default.",
    "delete <path to one file>",
    category="files",
    danger=True,
    aliases=("remove",),
    example='delete "C:\\Users\\Me\\Downloads\\old.txt"',
)
def cmd_delete(ctx, args):
    # On the phone this cannot work at all, so say that first: sending him to
    # turn on a setting, or to install a package, would be worse than useless.
    from .. import updates

    if updates.is_android():
        return fail("Deleting files is not something this phone can do yet. Nothing was changed.")
    if not ctx.config.get("allow_file_delete"):
        return fail(
            "Deleting files is turned off by default, so nothing happened. "
            "It stays off until you turn it on with: settings set allow_file_delete yes"
        )
    if not args:
        return fail("Which file? Give the full path of one file.")
    path = resolve(" ".join(args))
    if not path.exists():
        return fail("That path does not exist: " + str(path))
    if path.is_dir():
        return fail("That is a folder. This assistant only deletes one file at a time, and never a folder.")
    reason = _protected(path)
    if reason:
        return fail("I will not delete that file, because " + reason + ".")
    if not winutil.have_module("send2trash"):
        return fail(
            "Deleting needs the send2trash package so files go to the Recycle Bin instead of vanishing. "
            "Install it with: pip install send2trash"
        )
    if not ctx.typed_confirm("DELETE", "This moves " + str(path) + " to the Recycle Bin."):
        return ok("Cancelled. The file is still there.")
    try:
        from send2trash import send2trash  # type: ignore

        send2trash(str(path))
    except Exception as exc:
        return fail("The file could not be moved to the Recycle Bin: " + str(exc))
    return ok("Moved to the Recycle Bin: " + str(path))
