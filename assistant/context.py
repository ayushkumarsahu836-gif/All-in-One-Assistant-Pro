"""Everything a command is allowed to touch, in one object."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from .config import Config
from .notes import NoteStore
from .result import Result
from .speech import Speaker
from .timers import TimerManager
from .updates import fetch_json
from .whatsnew import fetch_text as fetch_changelog


@dataclass
class Context:
    config: Config
    speaker: Speaker
    notes: NoteStore
    todos: NoteStore
    timers: TimerManager
    out: Callable[[str], None] = print
    input_func: Callable[[str], str] = input
    debug: bool = False
    #: How the update check reaches the network. Tests replace it.
    fetch: Callable[..., object] = fetch_json
    #: How the what-is-new notice reads this project's CHANGELOG. Tests replace it.
    fetch_text: Callable[..., str] = fetch_changelog
    #: The last answer, so `repeat` can say it again.
    last_answer: Optional[Result] = None
    #: The last line that was typed, for the problem report.
    last_line: str = ""
    #: True when the safety gate has just asked its own question for this
    #: command, so a command that would ask the same thing stays quiet.
    gate_asked: bool = False

    def emit(self, text: str) -> None:
        """Show and speak something that was not the answer to a command."""
        self.out(text)
        self.speaker.say(text)

    def ask(self, prompt: str) -> str:
        try:
            return self.input_func(prompt)
        except EOFError:
            return ""
        except KeyboardInterrupt:
            return ""

    def confirm(self, question: str) -> bool:
        from .safety import confirm

        return confirm(self, question)

    def typed_confirm(self, phrase: str, question: str) -> bool:
        from .safety import typed_confirm

        return typed_confirm(self, phrase, question)
