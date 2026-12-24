"""Skills that come from the internet, as lists of this app's own commands.

A fetched skill is data, never code. It is a small JSON file that names itself,
says what it is for, and lists the lines the app should run in order:

    {
      "name": "morning-brief",
      "summary": "Reads the headlines, the weather and the time",
      "steps": ["news", "weather", "time"]
    }

Every step is a line this app already understands, so a skill can only do what
the app itself can do. Nothing in a fetched file is imported, evaluated or run:
if a file arrives carrying code - a script, a function, a module - it is refused
and the person is told why. That is the line this module holds.

The other rule is that nothing installs without a yes: the file is read, checked
and shown as a plan first, and only the person's answer saves it.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional, Tuple

from .registry import parse_line

#: What a skill file may say. Anything else is refused rather than ignored, so a
#: file cannot smuggle something in under a name this module does not know.
ALLOWED_KEYS = {"name", "summary", "steps", "author", "source", "version"}

#: Names that would mean the file carries something to run. A file with any of
#: these is refused outright: this app runs skills made of its own commands.
CODE_KEYS = {"code", "script", "scripts", "python", "py", "exec", "eval", "import",
             "imports", "function", "functions", "shell", "bash", "powershell",
             "command", "commands_to_run", "module"}

NAME_RE = re.compile(r"^[a-z][a-z0-9-]{1,31}$")

MAX_BYTES = 20000
MAX_STEPS = 20
MAX_STEP_CHARS = 200


class SkillFileError(Exception):
    """A skill file could not be read, or must not be installed. Plain words."""


@dataclass(frozen=True)
class Definition:
    """One skill, as data."""

    name: str
    summary: str
    steps: Tuple[str, ...]
    author: str = ""
    source: str = ""
    version: str = ""


def folder(config_path) -> Path:
    """Where fetched skills live, beside the settings and the other skills."""
    return Path(config_path).parent / "skillbook"


def parse_definition(text: str) -> Definition:
    """Read a skill file, or say plainly why it cannot be used."""
    if len(text or "") > MAX_BYTES:
        raise SkillFileError("the file is larger than a skill should be")
    try:
        data = json.loads(text)
    except ValueError:
        raise SkillFileError("the file is not readable as JSON, so it is not a skill")
    if not isinstance(data, dict):
        raise SkillFileError("a skill file has to be one object with a name, a summary and steps")

    keys = {str(key).strip().lower() for key in data}
    carrying_code = sorted(keys & CODE_KEYS)
    if carrying_code:
        raise SkillFileError(
            "this file carries something to run (" + ", ".join(carrying_code)
            + "). A skill from the internet is a list of this app's own commands, and this "
              "app does not run code that arrives in a file")
    unknown = sorted(keys - ALLOWED_KEYS)
    if unknown:
        raise SkillFileError("this file has parts a skill does not have: " + ", ".join(unknown))

    name = str(data.get("name") or "").strip().lower()
    if not NAME_RE.match(name):
        raise SkillFileError("a skill needs a name of letters, digits and dashes, such as morning-brief")
    summary = " ".join(str(data.get("summary") or "").split())
    if not summary:
        raise SkillFileError("the skill does not say what it does")

    steps = data.get("steps")
    if not isinstance(steps, list) or not steps:
        raise SkillFileError("the skill has no steps, so there is nothing to run")
    if len(steps) > MAX_STEPS:
        raise SkillFileError("a skill may have at most " + str(MAX_STEPS) + " steps")
    clean: List[str] = []
    for step in steps:
        if not isinstance(step, str):
            raise SkillFileError("every step has to be a line of text")
        line = " ".join(step.split())
        if not line:
            raise SkillFileError("one of the steps is empty")
        if len(line) > MAX_STEP_CHARS:
            raise SkillFileError("one of the steps is longer than a command should be")
        clean.append(line)
    return Definition(name=name, summary=summary, steps=tuple(clean),
                      author=str(data.get("author") or "").strip(),
                      source=str(data.get("source") or "").strip(),
                      version=str(data.get("version") or "").strip())


def check_steps(definition: Definition, registry, kind: str = "skill") -> List[str]:
    """Every step must be a command this app has, and none may be a dangerous one."""
    problems: List[str] = []
    for step in definition.steps:
        try:
            name, _args, _raw = parse_line(step)
        except Exception:
            problems.append("\"" + step + "\" cannot be read as a command")
            continue
        if not name:
            problems.append("\"" + step + "\" is empty")
            continue
        command = registry.get(name) if registry is not None else None
        if command is None:
            problems.append("\"" + step + "\" is not a command this app has")
            continue
        if getattr(command, "danger", False):
            problems.append("\"" + step + "\" is a command that needs your own words and a yes, "
                            "so a " + kind + " may not run it")
    return problems


def describe(definition: Definition, registry) -> str:
    """What the skill would do, step by step, in the app's own words."""
    lines = ["Skill: " + definition.name,
             "What it does: " + definition.summary]
    if definition.author:
        lines.append("Written by: " + definition.author)
    if definition.source:
        lines.append("From: " + definition.source)
    lines.append("Steps, in order:")
    for number, step in enumerate(definition.steps, 1):
        command = registry.get(parse_line(step)[0]) if registry is not None else None
        says = getattr(command, "summary", "") if command is not None else ""
        lines.append("  " + str(number) + ". " + step + (" - " + says if says else ""))
    return "\n".join(lines)


def fetch_text(target: str, fetch: Optional[Callable[[str], str]] = None,
               timeout: float = 10.0) -> str:
    """The text of a skill file: from a web address, or from a file on this machine."""
    target = (target or "").strip()
    if not target:
        raise SkillFileError("which skill? Give a web address or a file")
    if target.startswith(("http://", "https://")):
        if fetch is not None:
            return fetch(target)
        request = urllib.request.Request(target, headers={"User-Agent": "All-in-One-Assistant-Pro"})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read(MAX_BYTES + 1)
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise SkillFileError("the skill could not be fetched: " + str(exc)) from None
        if len(raw) > MAX_BYTES:
            raise SkillFileError("the file is larger than a skill should be")
        return raw.decode("utf-8", "replace")
    path = Path(target).expanduser()
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise SkillFileError("that file could not be read: " + str(exc)) from None
    if len(text) > MAX_BYTES:
        raise SkillFileError("the file is larger than a skill should be")
    return text


def install(config_path, target: str, registry, ask: Callable[[str], str],
            fetch: Optional[Callable[[str], str]] = None) -> Tuple[bool, str]:
    """Fetch, check, show the plan, and save only on a yes.

    Returns (installed, the words for the person). Nothing is written until the
    answer is yes, and the file is read as data from beginning to end.
    """
    try:
        text = fetch_text(target, fetch=fetch)
        definition = parse_definition(text)
    except SkillFileError as exc:
        return False, "This skill cannot be installed: " + str(exc) + "\nNothing was saved."
    problems = check_steps(definition, registry)
    if problems:
        return False, ("This skill cannot be installed:\n  " + "\n  ".join(problems)
                       + "\nNothing was saved.")
    plan = describe(definition, registry)
    where = target if not definition.source else target + " (it says it came from " + definition.source + ")"
    answer = ask(plan + "\n\nFrom: " + where + "\nInstall it? yes or no: ")
    said = " ".join((answer or "").strip().lower().split())
    if said not in {"yes", "y", "install", "install it", "yes please"}:
        return False, "Not installed. Nothing was saved."
    target_folder = folder(config_path)
    try:
        target_folder.mkdir(parents=True, exist_ok=True)
        path = target_folder / (definition.name + ".json")
        path.write_text(json.dumps({"name": definition.name, "summary": definition.summary,
                                    "steps": list(definition.steps),
                                    "author": definition.author, "source": definition.source,
                                    "version": definition.version}, indent=2) + "\n",
                        encoding="utf-8")
    except OSError as exc:
        return False, "The skill could not be saved: " + str(exc)
    return True, ("Installed " + definition.name + ", " + str(len(definition.steps))
                  + " steps. Run it with: skills run " + definition.name)


def installed(config_path) -> List[Definition]:
    """Every skill saved in the skillbook folder, by name."""
    found: List[Definition] = []
    base = folder(config_path)
    if not base.is_dir():
        return found
    for path in sorted(base.glob("*.json")):
        try:
            found.append(parse_definition(path.read_text(encoding="utf-8", errors="replace")))
        except (OSError, SkillFileError):
            continue
    return found


def load(config_path, name: str) -> Definition:
    """One saved skill by name."""
    wanted = (name or "").strip().lower()
    for definition in installed(config_path):
        if definition.name == wanted:
            return definition
    raise SkillFileError("there is no skill called " + (name or "") + ". Type skills to see them.")


def remove(config_path, name: str) -> str:
    """Forget a saved skill."""
    definition = load(config_path, name)
    path = folder(config_path) / (definition.name + ".json")
    try:
        path.unlink()
    except OSError as exc:
        raise SkillFileError("that skill could not be removed: " + str(exc)) from None
    return definition.name


def run_steps(definition: Definition, run_line: Callable[[str], object]) -> Tuple[bool, str]:
    """Run each step in order through the app's own line runner.

    A step that fails stops the skill: a later step may depend on the one before
    it, and carrying on would do the rest of the work in the wrong state.
    """
    done: List[str] = []
    for number, step in enumerate(definition.steps, 1):
        try:
            result = run_line(step)
        except Exception as exc:
            # A step that throws is a failed step, said in plain words, not a
            # crash that takes the whole program with it.
            done.append(str(number) + ". " + step + " - " + str(exc))
            return False, ("Stopped at step " + str(number) + " of " + str(len(definition.steps))
                           + ":\n" + "\n".join(done))
        text = str(getattr(result, "text", "") or "").strip()
        ok = bool(getattr(result, "ok", True))
        done.append(str(number) + ". " + step + ((" - " + text) if text else ""))
        if not ok:
            return False, ("Stopped at step " + str(number) + " of " + str(len(definition.steps))
                           + ":\n" + "\n".join(done))
    return True, "Done, " + str(len(definition.steps)) + " steps:\n" + "\n".join(done)
