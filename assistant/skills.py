"""Skills: small extra commands kept in the user's own folder.

A skill is one Python file with a declared name, a description, an example and
a function that does the work. The assistant loads them at start and lists them
with the `skills` command.

The rule that makes this safe to ship: a skill is loaded only from the skills
folder, and a candidate written by a model is written to a separate staging
folder and is never loaded, imported or run until the person installs it with
their own yes. Nothing here ever rewrites the assistant's own source.
"""
from __future__ import annotations

import importlib.util
import json
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional

NAME_RE = re.compile(r"^[a-z][a-z0-9_]{1,30}$")
MAX_BYTES = 20000
FORBIDDEN = ("subprocess", "os.system", "shutil.rmtree", "eval(", "exec(", "__import__")


class SkillError(Exception):
    """A skill could not be read, loaded or installed."""


@dataclass
class Skill:
    name: str
    summary: str
    usage: str
    run: Callable[..., object]
    path: Path
    example: str = ""
    stage: str = "installed"


def skills_dir(config_path) -> Path:
    return Path(config_path).parent / "skills"


def staging_dir(config_path) -> Path:
    return Path(config_path).parent / "skills-staging"


def _read_header(text: str) -> Dict[str, str]:
    """The SKILL dictionary at the top of the file, read without running it."""
    match = re.search(r"SKILL\s*=\s*\{(.*?)\}", text, re.DOTALL)
    if not match:
        raise SkillError("the file has no SKILL = { ... } block at the top")
    header: Dict[str, str] = {}
    for key in ("name", "summary", "usage", "example"):
        found = re.search(
            r"[\"']?" + key + r"[\"']?\s*:\s*[\"'](.*?)[\"']", match.group(1), re.DOTALL
        )
        if found:
            header[key] = found.group(1).strip()
    if not header.get("name"):
        raise SkillError("the SKILL block has no name")
    if not NAME_RE.match(header["name"]):
        raise SkillError("a skill name must be lower case letters, digits and underscores, starting with a letter")
    return header


def review(text: str) -> Dict[str, object]:
    """What a candidate file would do, in plain words, without running it."""
    header = _read_header(text)
    imports = sorted(set(re.findall(r"^\s*(?:import|from)\s+([a-zA-Z_][\w.]*)", text, re.MULTILINE)))
    risky = [word for word in FORBIDDEN if word in text]
    defines_run = bool(re.search(r"^def run\s*\(", text, re.MULTILINE))
    return {
        "name": header["name"],
        "summary": header.get("summary", ""),
        "usage": header.get("usage", header["name"]),
        "example": header.get("example", ""),
        "imports": imports,
        "risky": risky,
        "defines_run": defines_run,
        "lines": len(text.splitlines()),
        "bytes": len(text.encode("utf-8")),
    }


def describe(text: str) -> str:
    """A short, plain description of what a candidate skill does."""
    info = review(text)
    lines = [
        "Name: " + str(info["name"]),
        "What it says it does: " + (str(info["summary"]) or "(no description)"),
        "How it is used: " + str(info["usage"]),
    ]
    if info["example"]:
        lines.append("Example: " + str(info["example"]))
    lines.append("Size: " + str(info["lines"]) + " lines, " + str(info["bytes"]) + " bytes")
    imports = info["imports"]
    lines.append("It imports: " + (", ".join(imports) if imports else "nothing"))
    if info["risky"]:
        lines.append(
            "Careful: it uses "
            + ", ".join(info["risky"])
            + ". That is how a skill would start another program or run other code."
        )
    if not info["defines_run"]:
        lines.append("It has no run function, so it would not work.")
    return "\n".join(lines)


def _load_file(path: Path) -> Skill:
    spec = importlib.util.spec_from_file_location("assistant_skill_" + path.stem, str(path))
    if spec is None or spec.loader is None:
        raise SkillError("the file could not be read")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    header = getattr(module, "SKILL", None)
    if not isinstance(header, dict):
        raise SkillError("the file has no SKILL dictionary")
    name = str(header.get("name", "")).strip()
    if not NAME_RE.match(name):
        raise SkillError("a skill name must be lower case letters, digits and underscores")
    run = getattr(module, "run", None)
    if not callable(run):
        raise SkillError("the file has no run function")
    return Skill(
        name=name,
        summary=str(header.get("summary", "")),
        usage=str(header.get("usage", name)),
        run=run,
        path=path,
        example=str(header.get("example", "")),
    )


def load_skills(config_path) -> List[Skill]:
    """Every skill that loads cleanly. A broken one is skipped, not fatal."""
    folder = skills_dir(config_path)
    if not folder.is_dir():
        return []
    skills: List[Skill] = []
    for path in sorted(folder.glob("*.py")):
        try:
            skills.append(_load_file(path))
        except Exception:
            continue
    return skills


def staged(config_path) -> List[Path]:
    folder = staging_dir(config_path)
    if not folder.is_dir():
        return []
    return sorted(folder.glob("*.py"))


def stage_candidate(config_path, name: str, text: str) -> Path:
    """Write a candidate into the staging folder. It is never loaded from here."""
    if not NAME_RE.match(name or ""):
        raise SkillError("a skill name must be lower case letters, digits and underscores, starting with a letter")
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise SkillError("that skill is too long to keep, over " + str(MAX_BYTES) + " bytes")
    review(text)  # raises when the file has no usable SKILL block
    folder = staging_dir(config_path)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (name + ".py")
    path.write_text(text, encoding="utf-8")
    return path


def install(config_path, name: str) -> Path:
    """Move a staged skill into the live folder. The caller asks first."""
    source = staging_dir(config_path) / (name + ".py")
    if not source.exists():
        raise SkillError("there is no staged skill called " + name)
    text = source.read_text(encoding="utf-8")
    review(text)
    folder = skills_dir(config_path)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / (name + ".py")
    shutil.copyfile(source, target)
    source.unlink()
    return target


def remove(config_path, name: str) -> Path:
    target = skills_dir(config_path) / (name + ".py")
    if not target.exists():
        raise SkillError("there is no skill called " + name)
    target.unlink()
    return target


def prompt_for(question: str, existing: List[str]) -> str:
    """The instruction sent to the model, asking for one skill file."""
    known = ", ".join(existing) if existing else "none yet"
    return (
        "Write one Python file that adds a command to a small console assistant.\n"
        "The file must start with a dictionary named SKILL with the keys name, summary, "
        "usage and example, all short strings, and must define a function run(ctx, args) "
        "that returns a Result. ctx has: config, speaker, notes, todos, timers, out, ask. "
        "Use only the standard library. Do not import subprocess. Do not delete anything. "
        "Do not change any file outside the assistant's own settings folder. "
        "Skills already installed: " + known + ".\n"
        "The command the person asked for: " + question + "\n"
        "Answer with the Python file only, no explanation, no markdown fences."
    )


def _compiles(text: str) -> bool:
    try:
        compile(text, "<skill>", "exec")
    except (SyntaxError, ValueError):
        return False
    return True


def clean_code(answer: str) -> str:
    """Take the code out of a model answer, fences and chatter and all."""
    text = (answer or "").strip()
    fence = re.search(r"```(?:python)?\s*(.*?)```", text, re.DOTALL)
    if fence:
        text = fence.group(1)
    text = text.strip()
    if _compiles(text):
        return text + "\n"
    # Cut the chatter off the front: keep from the first line that could be
    # the start of a file.
    starts = [index for index in (
        text.find('"""'),
        text.find("import "),
        text.find("from "),
        text.find("SKILL"),
    ) if index > 0]
    if starts:
        candidate = text[min(starts):].strip()
        if _compiles(candidate):
            return candidate + "\n"
    return text + "\n"


def summary_line(skill: Skill) -> str:
    return skill.name + " - " + (skill.summary or "no description")
