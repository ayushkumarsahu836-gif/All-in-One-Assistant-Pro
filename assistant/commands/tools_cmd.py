"""Small everyday tools: counting, arithmetic, folders, processes, the network.

Nothing here changes anything. Every command only reads, counts or opens.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import List, Optional, Tuple

from .. import winutil
from ..registry import registry
from ..result import fail, ok

# --------------------------------------------------------------- counting
@registry.command(
    "count",
    "Counts the words, characters and lines in what you type.",
    "count <text>",
    category="tools",
    aliases=("words", "countwords"),
    example="count this sentence has six words",
)
def cmd_count(ctx, args):
    text = " ".join(args)
    if not text.strip():
        return fail("What should I count? For example: count this sentence has six words")
    words = len(text.split())
    characters = len(text)
    without_spaces = len("".join(text.split()))
    lines = text.count("\n") + 1
    return ok(
        str(words)
        + " word"
        + ("" if words == 1 else "s")
        + ", "
        + str(characters)
        + " characters, "
        + str(without_spaces)
        + " without spaces, "
        + str(lines)
        + " line"
        + ("" if lines == 1 else "s")
        + "."
    )


# ------------------------------------------------------------- arithmetic
TOKEN_RE = re.compile(r"\d+\.?\d*|\*\*|[+\-*/%()]")
ALLOWED_RE = re.compile(r"^[0-9+\-*/%(). ]+$")
MAX_LENGTH = 200
MAX_POWER = 64


class CalcError(ValueError):
    """The expression could not be worked out."""


class _Parser:
    """A tiny arithmetic parser. No names, no calls, nothing to run."""

    def __init__(self, text: str) -> None:
        self.tokens: List[str] = TOKEN_RE.findall(text)
        self.position = 0

    def peek(self) -> str:
        return self.tokens[self.position] if self.position < len(self.tokens) else ""

    def take(self) -> str:
        token = self.peek()
        self.position += 1
        return token

    def parse(self) -> float:
        value = self.expression()
        if self.peek():
            raise CalcError("there is something extra at the end: " + self.peek())
        return value

    def expression(self) -> float:
        value = self.term()
        while self.peek() in {"+", "-"}:
            operator = self.take()
            right = self.term()
            value = value + right if operator == "+" else value - right
        return value

    def term(self) -> float:
        value = self.power()
        while self.peek() in {"*", "/", "%"}:
            operator = self.take()
            right = self.power()
            if operator == "*":
                value = value * right
            elif operator == "/":
                if right == 0:
                    raise CalcError("that divides by zero")
                value = value / right
            else:
                if right == 0:
                    raise CalcError("that divides by zero")
                value = value % right
        return value

    def power(self) -> float:
        value = self.unary()
        if self.peek() == "**":
            self.take()
            exponent = self.power()
            if abs(exponent) > MAX_POWER:
                raise CalcError("that power is too large")
            value = value ** exponent
        return value

    def unary(self) -> float:
        if self.peek() == "-":
            self.take()
            return -self.unary()
        if self.peek() == "+":
            self.take()
            return self.unary()
        return self.atom()

    def atom(self) -> float:
        token = self.peek()
        if token == "(":
            self.take()
            value = self.expression()
            if self.peek() != ")":
                raise CalcError("a bracket was not closed")
            self.take()
            return value
        if not token:
            raise CalcError("the sum ends too early")
        if token[0].isdigit():
            self.take()
            return float(token)
        raise CalcError("I did not expect " + token)


def work_out(text: str) -> float:
    """The value of an arithmetic expression, or CalcError."""
    cleaned = (text or "").strip()
    if not cleaned:
        raise CalcError("there is nothing to work out")
    if len(cleaned) > MAX_LENGTH:
        raise CalcError("that is too long to work out")
    if not ALLOWED_RE.match(cleaned):
        raise CalcError("only numbers and the signs plus, minus, times, divide, percent and brackets work")
    return _Parser(cleaned).parse()


def tidy(number: float) -> str:
    if number == int(number) and abs(number) < 1e15:
        return str(int(number))
    return ("%.6f" % number).rstrip("0").rstrip(".")


@registry.command(
    "calc",
    "Works out a sum: calc 12 * 8 + 3",
    "calc <expression>",
    category="tools",
    aliases=("maths", "calculate", "sum"),
    example="calc (12 + 8) * 3",
)
def cmd_calc(ctx, args):
    expression = " ".join(args)
    if not expression.strip():
        return fail("What should I work out? For example: calc 12 * 8 + 3")
    try:
        value = work_out(expression)
    except CalcError as exc:
        return fail("I could not work that out: " + str(exc) + ". Nothing was changed.")
    except OverflowError:
        return fail("That number is too large to work out.")
    return ok(expression.strip() + " = " + tidy(value))


# ---------------------------------------------------------------- folders
COMMON_FOLDERS = {
    "downloads": "Downloads",
    "documents": "Documents",
    "desktop": "Desktop",
    "pictures": "Pictures",
    "music": "Music",
    "videos": "Videos",
    "home": "",
}


def find_folder(name: str, home: Optional[Path] = None) -> Optional[Path]:
    """The folder the person means, if it is there.

    ``home`` is for the tests, so they do not have to change the environment;
    in use it is the real home folder.
    """
    wanted = (name or "").strip().strip("\"'")
    if not wanted:
        return None
    expanded = Path(os.path.expandvars(os.path.expanduser(wanted)))
    if expanded.is_dir():
        return expanded
    key = wanted.lower()
    home = Path(home) if home is not None else Path.home()
    if key in COMMON_FOLDERS:
        candidate = home / COMMON_FOLDERS[key] if COMMON_FOLDERS[key] else home
        if candidate.is_dir():
            return candidate
    for candidate in (home / wanted, home / wanted.capitalize(), home / wanted.title()):
        if candidate.is_dir():
            return candidate
    return None


@registry.command(
    "folder",
    "Opens a folder you name, or says which folders are there.",
    "folder <name>",
    category="files",
    aliases=("opendir",),
    example="folder downloads",
)
def cmd_folder(ctx, args):
    name = " ".join(args).strip()
    if not name:
        return fail("Which folder? For example: folder downloads. Or type files to see what is there.")
    found = find_folder(name)
    if found is None:
        home = Path.home()
        try:
            names = sorted(entry.name for entry in home.iterdir() if entry.is_dir() and not entry.name.startswith("."))
        except OSError:
            names = []
        message = "There is no folder called " + name + " in your home folder."
        if names:
            message += " These are there: " + ", ".join(names[:20]) + "."
        return fail(message)
    try:
        count = sum(1 for _entry in found.iterdir())
    except OSError:
        count = -1
    worked, message = winutil.open_target(str(found))
    described = str(found) + ("" if count < 0 else " (" + str(count) + " items)")
    if worked:
        return ok("Opening " + described + ".")
    return ok("That folder is " + described + ". It could not be opened: " + message)


# ------------------------------------------------------------- processes
def _processes_with_psutil(limit: int) -> List[Tuple[str, int]]:
    import psutil  # type: ignore

    rows: List[Tuple[str, int]] = []
    for process in psutil.process_iter(["name", "memory_info"]):
        try:
            info = process.info
            memory = info.get("memory_info")
            if memory is None:
                continue
            rows.append((str(info.get("name") or "?"), int(memory.rss)))
        except Exception:
            continue
    rows.sort(key=lambda row: row[1], reverse=True)
    return rows[:limit]


def _processes_from_tasklist(limit: int) -> List[Tuple[str, int]]:
    done = subprocess.run(
        ["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True, timeout=20
    )
    rows: List[Tuple[str, int]] = []
    for line in done.stdout.splitlines():
        parts = [piece.strip('" ') for piece in line.split('","')]
        if len(parts) < 5:
            continue
        name = parts[0].strip('"')
        memory = re.sub(r"[^0-9]", "", parts[4])
        if not name or not memory:
            continue
        rows.append((name, int(memory) * 1024))
    rows.sort(key=lambda row: row[1], reverse=True)
    return rows[:limit]


def _processes_from_ps(limit: int) -> List[Tuple[str, int]]:
    done = subprocess.run(
        ["ps", "-eo", "rss=,comm="], capture_output=True, text=True, timeout=20
    )
    rows: List[Tuple[str, int]] = []
    for line in done.stdout.splitlines():
        parts = line.split(None, 1)
        if len(parts) != 2 or not parts[0].isdigit():
            continue
        rows.append((parts[1].strip(), int(parts[0]) * 1024))
    rows.sort(key=lambda row: row[1], reverse=True)
    return rows[:limit]


def busiest_processes(limit: int = 10) -> Tuple[List[Tuple[str, int]], str]:
    """(name, bytes) for the processes using the most memory, and how it was read."""
    if winutil.have_module("psutil"):
        try:
            return _processes_with_psutil(limit), "psutil"
        except Exception:
            pass
    try:
        if winutil.is_windows():
            return _processes_from_tasklist(limit), "tasklist"
        return _processes_from_ps(limit), "ps"
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        return [], str(exc)


@registry.command(
    "processes",
    "Lists the programs using the most memory right now.",
    "processes",
    category="system",
    aliases=("procs", "running"),
)
def cmd_processes(ctx, args):
    limit = 10
    if args and args[0].isdigit():
        limit = max(1, min(40, int(args[0])))
    rows, source = busiest_processes(limit)
    if not rows:
        return fail("The list of running programs could not be read here: " + source)
    lines = ["The programs using the most memory right now:"]
    for name, memory in rows:
        lines.append("  " + name + "  " + str(round(memory / (1024 * 1024), 1)) + " megabytes")
    lines.append("")
    lines.append("Read with " + source + ". This only looks; nothing is closed.")
    return ok("\n".join(lines))


# --------------------------------------------------------------- network
def wifi_state() -> Optional[str]:
    """The name of the Wi-Fi network in use, or None when it cannot be told."""
    try:
        if winutil.is_windows():
            done = subprocess.run(
                ["netsh", "wlan", "show", "interfaces"], capture_output=True, text=True, timeout=15
            )
            ssid = ""
            state = ""
            for line in done.stdout.splitlines():
                if ":" not in line:
                    continue
                label, _, value = line.partition(":")
                label = label.strip().lower()
                if label == "ssid":
                    ssid = value.strip()
                elif label == "state":
                    state = value.strip()
            if ssid:
                return ssid
            if state:
                return "" if state.lower().startswith("dis") else None
            return None
        for command in (["iwgetid", "-r"], ["nmcli", "-t", "-f", "active,ssid", "dev", "wifi"]):
            if shutil.which(command[0]) is None:
                continue
            done = subprocess.run(command, capture_output=True, text=True, timeout=10)
            for line in done.stdout.splitlines():
                text = line.strip()
                if text.startswith("yes:"):
                    return text.split(":", 1)[1]
                if text and command[0] == "iwgetid":
                    return text
    except (OSError, subprocess.SubprocessError):
        return None
    return None


@registry.command(
    "network",
    "Says whether this computer is on a network, its address, and the Wi-Fi name.",
    "network",
    category="system",
    aliases=("wifi", "net"),
)
def cmd_network(ctx, args):
    address = winutil.local_ip()
    lines = []
    if address:
        lines.append("This computer is on a network, with the address " + address + ".")
    else:
        lines.append("This computer does not seem to be on a network.")
    state = wifi_state()
    if state is None:
        lines.append("The Wi-Fi name could not be read on this machine.")
    elif state == "":
        lines.append("No Wi-Fi network is connected. A cable may be in use.")
    else:
        lines.append("Wi-Fi is connected to " + state + ".")
    return ok("\n".join(lines))
