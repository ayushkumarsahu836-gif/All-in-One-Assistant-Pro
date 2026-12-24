"""The command registry.

Every command is declared once, here, together with the words a screen
reader user needs: a short summary, a usage line and an example. Adding a
command means writing one function and putting a decorator on it; no other
file has to change.
"""
from __future__ import annotations

import difflib
import shlex
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple


class ParseError(ValueError):
    """The typed line could not be split into words."""


@dataclass(frozen=True)
class Command:
    name: str
    summary: str
    usage: str
    handler: Callable[..., object]
    category: str = "general"
    aliases: Tuple[str, ...] = ()
    danger: bool = False
    example: str = ""
    #: True when the command talks to the network or a model, so it can take
    #: seconds and must never be run on the thread that draws the window.
    slow: bool = False

    def matches(self, word: str) -> bool:
        word = (word or "").strip().lower()
        return word == self.name or word in self.aliases


class Registry:
    """Every command, looked up by name or alias."""

    def __init__(self) -> None:
        self._commands: Dict[str, Command] = {}

    def command(
        self,
        name: str,
        summary: str,
        usage: str,
        category: str = "general",
        aliases: Tuple[str, ...] = (),
        danger: bool = False,
        example: str = "",
        slow: bool = False,
    ) -> Callable[[Callable[..., object]], Callable[..., object]]:
        """Decorator that registers the function it wraps."""

        def decorator(func: Callable[..., object]) -> Callable[..., object]:
            self.add(
                Command(
                    name=name.strip().lower(),
                    summary=summary,
                    usage=usage,
                    handler=func,
                    category=category,
                    aliases=tuple(a.strip().lower() for a in aliases),
                    danger=danger,
                    example=example,
                    slow=slow,
                )
            )
            return func

        return decorator

    def add(self, command: Command) -> None:
        if not command.name:
            raise ValueError("a command needs a name")
        if command.name in self._commands:
            raise ValueError("duplicate command name: " + command.name)
        for alias in command.aliases:
            existing = self.get(alias)
            if existing is not None:
                raise ValueError("alias '" + alias + "' already belongs to '" + existing.name + "'")
        self._commands[command.name] = command

    def remove(self, name: str) -> Optional[Command]:
        """Take a command out, for a skill that has just been removed."""
        key = (name or "").strip().lower()
        command = self._commands.pop(key, None)
        if command is None:
            return None
        for other in list(self._commands.values()):
            if key in other.aliases:
                return None
        return command

    def get(self, name: str) -> Optional[Command]:
        key = (name or "").strip().lower()
        if not key:
            return None
        direct = self._commands.get(key)
        if direct is not None:
            return direct
        for command in self._commands.values():
            if key in command.aliases:
                return command
        return None

    def names(self) -> List[str]:
        return sorted(self._commands)

    def all(self) -> List[Command]:
        return [self._commands[name] for name in self.names()]

    def by_category(self) -> Dict[str, List[Command]]:
        grouped: Dict[str, List[Command]] = {}
        for command in self.all():
            grouped.setdefault(command.category, []).append(command)
        return dict(sorted(grouped.items()))

    def suggest(self, name: str, limit: int = 3) -> List[str]:
        return difflib.get_close_matches((name or "").lower(), self.names(), n=limit, cutoff=0.55)

    def __len__(self) -> int:
        return len(self._commands)

    def __contains__(self, name: object) -> bool:
        return isinstance(name, str) and self.get(name) is not None


registry = Registry()


def parse_line(line: str) -> Tuple[Optional[str], List[str], str]:
    """Split one typed line into (command name, arguments, raw line).

    Windows paths keep their backslashes: shlex runs in non-POSIX mode and
    surrounding quotes are removed by hand afterwards.
    """
    raw = (line or "").strip()
    if not raw:
        return None, [], ""
    try:
        parts = shlex.split(raw, posix=False)
    except ValueError as exc:
        raise ParseError(str(exc)) from exc
    words: List[str] = []
    for part in parts:
        if len(part) >= 2 and part[0] == part[-1] and part[0] in "\"'":
            part = part[1:-1]
        words.append(part)
    if not words:
        return None, [], ""
    return words[0], words[1:], raw
