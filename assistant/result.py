"""What a command hands back to the command loop."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class Result:
    """Text for the screen reader, optional separate text for the voice, flags."""

    text: str = ""
    speak: Optional[str] = None
    ok: bool = True
    exit_requested: bool = False
    #: This answer repeats an earlier one, so it must not replace it.
    echo: bool = False

    @property
    def spoken(self) -> str:
        return self.speak if self.speak is not None else self.text


def ok(text: str, speak: Optional[str] = None) -> Result:
    return Result(text=text, speak=speak, ok=True)


def fail(text: str, speak: Optional[str] = None) -> Result:
    return Result(text=text, speak=speak, ok=False)


def leave(text: str = "Goodbye.", speak: Optional[str] = None) -> Result:
    return Result(text=text, speak=speak, ok=True, exit_requested=True)
