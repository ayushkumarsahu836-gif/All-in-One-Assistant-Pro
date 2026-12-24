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

This is our own work, apart from one MIT-licensed module from the Freefall
project that keeps keys out of error text (third_party/freefall). The shape of
the runner - a bounded list of steps, a gate before it runs, a check between
steps - follows what Freefall does, and the README credits that project.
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

#: Commands that may never be a step, whatever the model says: they end the
#: session, restart the machine, or delete something. A plan is a sequence of
#: ordinary actions, not a way to do those without asking.
NEVER_A_STEP = frozenset({
    "exit", "quit", "shutdown", "restart", "sleep", "lock", "delete", "install",
    "uninstall", "settings", "apikey", "pull", "download", "setup", "update",
    "propose", "skills", "openclo",
})

#: How many commands are named to the model. The whole list fits, and a model
#: that is not told what exists invents names like "get current time".
MAX_LISTED = 200


def instructions_for(registry) -> str:
    """The instructions, with the real command list, so nothing is invented.

    The list is the app's own: a model cannot plan with a command that is not
    there, and telling it every command is what makes one instruction into
    several real steps instead of several guesses.
    """
    lines = []
    if registry is not None:
        try:
            commands = registry.all()
        except Exception:
            commands = []
        for command in commands:
            name = getattr(command, "name", "")
            if not name or name in NEVER_A_STEP:
                continue
            summary = " ".join(str(getattr(command, "summary", "") or "").split())
            lines.append("- " + name + (": " + summary if summary else ""))
            if len(lines) >= MAX_LISTED:
                break
    if not lines:
        return INSTRUCTIONS
    return (INSTRUCTIONS + "\n\nThe commands that exist, and nothing else may be used:\n"
            + "\n".join(lines)
            + "\n\nFor something that has to be done on the screen itself, use the screen "
              "commands in the order they must happen: numbers first to number what is on "
              "screen, then click by number, then press keys or type. Those steps only work "
              "on a machine that can show a window, and they run after the plan is agreed.")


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


def make_plan(instruction: str, ask_model: Callable[[str], str], registry,
              attempts: int = 2) -> Plan:
    """Ask the model for a plan, check every step, and say plainly what was wrong.

    A model that is not told what exists invents names like "check disk space".
    So a plan whose steps are not commands is sent back once, with the words it
    used and the command list, and the second answer is the one that counts.
    Nothing is ever mapped onto a command by guesswork: a step either is a
    command this program has, or it is not run.
    """
    instruction = (instruction or "").strip()
    if not instruction:
        return Plan("", (), problems=("there was nothing to plan",))
    rules = instructions_for(registry)
    question = rules + "\n\nThe instruction: " + instruction
    plan = Plan(instruction, (), problems=("the model was not asked",))
    for attempt in range(max(1, attempts)):
        try:
            answer = ask_model(question)
        except Exception as exc:
            return Plan(instruction, (), problems=("the model could not be asked: " + str(exc),))
        plan = parse_answer(answer, instruction)
        problems = list(plan.problems) + check(plan, registry)
        if not problems:
            return Plan(instruction, plan.steps, plan.why, ())
        plan = Plan(instruction, plan.steps, plan.why, tuple(problems))
        if attempt + 1 >= max(1, attempts):
            break
        question = (rules + "\n\nThe instruction: " + instruction
                    + "\n\nYou answered with these steps: " + repr(list(plan.steps))
                    + "\nThese are the problems: " + "; ".join(problems)
                    + "\nAnswer again with steps that are commands from the list above, "
                      "each written as the command and its words, for example: disk. "
                      "JSON only.")
    return plan
