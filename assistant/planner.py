"""One instruction, a short plan of real steps, shown before anything runs.

The model is asked for the steps, but it never gets to invent a command: every
step must be a line this program already understands, and a command that needs
the person's own words and a yes may not be a step. So the model's job is to
choose and order the app's own commands, not to write anything new.

Three rules, in the order they matter:

* the plan is shown in plain words before it runs, and only a yes runs it;
* each step reports what it did, as it happens;
* a stop is checked between steps, never in the middle of one, so a stop cannot
  leave half an action done.

This is our own work. The shape of it - a bounded list of steps, a gate before
it runs, a check between steps - follows what the open-source Freefall project
does, and the README credits that project for the design. No code is taken from
it.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence, Tuple

from . import skillbook
from .registry import parse_line

#: A plan longer than this is not a plan any more, it is a script, and a person
#: cannot hold it in their head to check it.
MAX_STEPS = 8

#: What the model is asked. It is told the exact shape of the answer, so the
#: reply can be read without guessing.
INSTRUCTIONS = (
    "You turn one instruction into a short list of steps for a desktop assistant. "
    "Each step must be one line the assistant already has as a command. "
    "Use at most " + str(MAX_STEPS) + " steps. Never invent a command, never write code, "
    "and never use a command that deletes files, closes windows, shuts the computer down, "
    "or types into another window. "
    "Answer with JSON only, of the form {\"steps\": [\"command one\", \"command two\"], "
    "\"why\": \"one short sentence\"}."
)


@dataclass(frozen=True)
class Plan:
    """A short list of steps, with the reason it was made this way."""

    instruction: str
    steps: Tuple[str, ...]
    why: str = ""
    problems: Tuple[str, ...] = field(default_factory=tuple)

    @property
    def usable(self) -> bool:
        return bool(self.steps) and not self.problems


def parse_answer(text: str, instruction: str = "") -> Plan:
    """Read the model's answer into a plan, keeping every step as written."""
    body = (text or "").strip()
    if not body:
        return Plan(instruction, (), problems=("the model did not answer",))
    # A model may wrap the JSON in prose or a code fence; take the object.
    match = re.search(r"\{.*\}", body, re.DOTALL)
    if not match:
        return Plan(instruction, (), problems=("the answer was not a plan",))
    try:
        data = json.loads(match.group(0))
    except ValueError:
        return Plan(instruction, (), problems=("the answer was not readable as a plan",))
    if not isinstance(data, dict):
        return Plan(instruction, (), problems=("the answer was not a plan",))
    steps = data.get("steps")
    if not isinstance(steps, list) or not steps:
        return Plan(instruction, (), problems=("the plan has no steps",))
    clean: List[str] = []
    for step in steps[:MAX_STEPS]:
        if isinstance(step, str) and step.strip():
            clean.append(" ".join(step.split()))
    why = " ".join(str(data.get("why") or "").split())
    return Plan(instruction, tuple(clean), why)


def check(plan: Plan, registry) -> List[str]:
    """Every step must be a command this program has, and none may be dangerous."""
    if not plan.steps:
        return ["the plan has no steps"]
    definition = skillbook.Definition(name="plan", summary=plan.instruction or "a plan",
                                      steps=plan.steps)
    return skillbook.check_steps(definition, registry, kind="plan")


def describe(plan: Plan, registry) -> str:
    """The plan in plain words, one numbered line per step."""
    lines = ["The plan for: " + (plan.instruction or "what you asked"), ""]
    for number, step in enumerate(plan.steps, 1):
        name = ""
        try:
            name, _args, _raw = parse_line(step)
        except Exception:
            name = ""
        command = registry.get(name) if (registry is not None and name) else None
        says = getattr(command, "summary", "") if command is not None else ""
        lines.append("  " + str(number) + ". " + step + (" - " + says if says else ""))
    if plan.why:
        lines.append("")
        lines.append("Why: " + plan.why)
    return "\n".join(lines)


def run(plan: Plan, run_line: Callable[[str], object],
        should_stop: Optional[Callable[[], bool]] = None) -> Tuple[bool, str]:
    """Run the steps in order, saying what each one did.

    should_stop is asked between steps, never during one: a stop in the middle of
    an action could leave it half done, which is worse than finishing it.
    """
    done: List[str] = []
    total = len(plan.steps)
    for number, step in enumerate(plan.steps, 1):
        if should_stop is not None and should_stop():
            return False, ("Stopped before step " + str(number) + " of " + str(total)
                           + ". What had run:\n" + "\n".join(done))
        try:
            result = run_line(step)
        except Exception as exc:
            done.append(str(number) + ". " + step + " - " + str(exc))
            return False, ("Stopped at step " + str(number) + " of " + str(total)
                           + ":\n" + "\n".join(done))
        text = str(getattr(result, "text", "") or "").strip()
        ok = bool(getattr(result, "ok", True))
        done.append(str(number) + ". " + step + ((" - " + text) if text else ""))
        if not ok:
            return False, ("Stopped at step " + str(number) + " of " + str(total)
                           + ":\n" + "\n".join(done))
    return True, "Done, " + str(total) + " steps:\n" + "\n".join(done)


def make_plan(instruction: str, ask_model: Callable[[str], str], registry) -> Plan:
    """Ask the model for a plan, then check every step against the app itself."""
    instruction = (instruction or "").strip()
    if not instruction:
        return Plan("", (), problems=("there was nothing to plan",))
    try:
        answer = ask_model(INSTRUCTIONS + "\n\nThe instruction: " + instruction)
    except Exception as exc:
        return Plan(instruction, (), problems=("the model could not be asked: " + str(exc),))
    plan = parse_answer(answer, instruction)
    problems = list(plan.problems) + check(plan, registry)
    return Plan(instruction, plan.steps, plan.why, tuple(problems))
