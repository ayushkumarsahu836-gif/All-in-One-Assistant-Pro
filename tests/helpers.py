"""Shared helpers for the test suite."""
from __future__ import annotations

import os
import unittest
from pathlib import Path
from typing import List, Optional

from assistant.cli import build_context
from assistant.commands import load_all
from assistant.config import Config
from assistant.registry import registry
from assistant.speech import Backend, Speaker
from assistant.updates import UpdateError

load_all()

#: True where a shell and small shell scripts are available. The tests that put
#: fake programs on the path need that, so they are skipped on Windows.
POSIX_ONLY = os.name != "nt"
needs_posix = unittest.skipUnless(POSIX_ONLY, "needs a shell and small shell scripts")

#: The commands that ship. Taken before any test registers one of its own, so
#: the documentation tests check the real command list, not the test extras.
SHIPPED_COMMANDS = tuple(registry.all())


class RecordingBackend(Backend):
    """A voice that writes down what it was asked to say."""

    name = "recording"
    available = True

    def __init__(self) -> None:
        self.spoken: List[str] = []

    def speak(self, text: str) -> None:
        self.spoken.append(text)


class ScriptedInput:
    """Answers prompts from a list, then behaves like Control Z."""

    def __init__(self, answers: Optional[List[str]] = None) -> None:
        self.answers = list(answers or [])
        self.prompts: List[str] = []

    def __call__(self, prompt: str = "") -> str:
        self.prompts.append(prompt)
        if not self.answers:
            raise EOFError
        return self.answers.pop(0)


def offline(url: str, timeout: float = 1.0):
    """Stand-in for the update check: there is never a network in the tests."""
    raise UpdateError("the network could not be reached")


def offline_text(url: str, timeout: float = 1.0) -> str:
    """Stand-in for reading the changelog: there is never a network in the tests."""
    raise UpdateError("the network could not be reached")


def make_context(tmpdir, answers=None, speech=True, fetch=None, fetch_text=None):
    """A context that writes to a list instead of the screen."""
    config = Config.load(str(Path(tmpdir) / "config.json"))
    speaker = Speaker(backend=RecordingBackend(), enabled=speech)
    output: List[str] = []
    scripted = ScriptedInput(answers)
    context = build_context(
        config,
        speaker=speaker,
        out=output.append,
        input_func=scripted,
        fetch=fetch or offline,
        fetch_text=fetch_text or offline_text,
    )
    return context, output, scripted
