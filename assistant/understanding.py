"""When the words are not one of the phrases, ask the model what was meant.

The phrase matcher is English with a little romanized Hindi written by hand. That
does not reach every language and never will: word order, script and vocabulary
all differ, and a list of patterns per language is a losing game. So when nothing
matches, the model he has chosen is asked to pick one command from the list and to
say which arguments it heard.

Three rules make that safe, and they are the whole of it:

1. the answer may only name a command that is in the registry. Anything else is
   thrown away and he gets the ordinary "I do not have a command for that yet",
   so a model that invents a command cannot make one exist;
2. the chosen command is then run through exactly the same parsing and validation
   as a line he typed himself, so an argument the command would refuse is refused
   here too;
3. a command that asks before it acts still asks. The typed confirmation is not
   part of what the model can answer, so a guessed sentence can reach the question
   and never get past it.

Nothing here decides to act on its own: it answers one question, "which command
did he mean", and hands the answer back.
"""
from __future__ import annotations

import json
import re
from typing import Callable, List, Optional, Sequence, Tuple

#: How long the model is given to answer. A person is waiting, so a slow answer is
#: worse than the plain "I do not have a command for that".
WAIT = 20.0

INSTRUCTIONS = (
    "You are the command matcher of a spoken assistant. The sentence below was "
    "said by its user and did not match any phrase it knows. Choose the single "
    "command that was meant, from the list, and give the arguments it needs.\n"
    "Answer with JSON only, in this shape: "
    '{"command": "name from the list", "arguments": ["one", "two"]}\n'
    "If no command in the list fits, answer "
    '{"command": "", "arguments": []}\n'
    "Never invent a command name. Never add words that were not in the sentence.\n"
)


def command_lines(registry, limit: int = 140) -> List[str]:
    """Every command as one line: its name and what it does, for the model."""
    lines = []
    for command in registry.all():
        description = str(getattr(command, "description", "") or "").strip()
        description = re.sub(r"\s+", " ", description)
        if len(description) > limit:
            description = description[:limit].rsplit(" ", 1)[0] + "..."
        lines.append(command.name + ": " + description)
    return lines


def prompt_for(line: str, registry) -> str:
    return (INSTRUCTIONS + "\nCommands:\n" + "\n".join(command_lines(registry))
            + "\n\nThe sentence: " + str(line).strip() + "\n")


def read_choice(answer: str, names: Sequence[str]) -> Optional[Tuple[str, List[str]]]:
    """The command and arguments the model named, or None when it named none.

    Tolerates the wrapping a model sometimes adds - a code fence, a sentence
    before the JSON - and refuses anything that is not a command in the list.
    """
    text = str(answer or "")
    if not text.strip():
        return None
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    body = fenced.group(1) if fenced else None
    if body is None:
        start = text.find("{")
        end = text.rfind("}")
        if start < 0 or end <= start:
            return None
        body = text[start:end + 1]
    try:
        data = json.loads(body)
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    name = str(data.get("command") or "").strip().lower()
    if not name or name not in names:
        return None
    raw = data.get("arguments") or []
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, list):
        return None
    arguments = [str(item).strip() for item in raw if str(item).strip()]
    return name, arguments


def understand(line: str, config, registry,
               ask: Optional[Callable[[str, object], str]] = None,
               wait: float = WAIT) -> Optional[Tuple[str, List[str]]]:
    """Ask the chosen model which command was meant, and check the answer.

    Returns None when there is nothing to run: no model is reachable, the answer
    could not be read, or it named a command that does not exist.
    """
    sentence = str(line or "").strip()
    if not sentence:
        return None
    names = [command.name for command in registry.all()]
    if not names:
        return None
    if ask is None:
        from . import ai

        def ask(question: str, settings) -> str:  # type: ignore[misc]
            return ai.ask(question, settings, timeout=wait)

    try:
        answer = ask(prompt_for(sentence, registry), config)
    except Exception:
        # No key, no route, or the provider did not answer: the ordinary answer
        # stands, which is that the command was not understood.
        return None
    return read_choice(answer, names)
