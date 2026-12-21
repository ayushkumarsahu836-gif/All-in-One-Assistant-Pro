"""The skills commands: list, propose, install, remove."""
from __future__ import annotations

from .. import ai, skills
from ..cli import load_user_skills, unload_user_skill
from ..registry import registry
from ..result import fail, ok


def _installed(ctx):
    return skills.load_skills(ctx.config.path)


@registry.command(
    "skills",
    "Lists the skills on this computer, and any waiting to be installed.",
    "skills [install <name> | remove <name>]",
    category="skills",
    aliases=("extensions", "addons"),
    example="skills",
)
def cmd_skills(ctx, args):
    action = (args[0].lower() if args else "").strip()

    if action == "install":
        if len(args) < 2:
            waiting = skills.staged(ctx.config.path)
            if not waiting:
                return fail("Nothing is waiting to be installed. Write one with: propose what you want")
            return fail("Which one? Waiting: " + ", ".join(path.stem for path in waiting))
        return _install(ctx, args[1])

    if action in {"remove", "delete", "uninstall"}:
        if len(args) < 2:
            return fail("Which one? Type skills to see the list.")
        try:
            skills.remove(ctx.config.path, args[1])
        except skills.SkillError as exc:
            return fail(str(exc))
        unload_user_skill(args[1])
        return ok("Removed " + args[1] + ". It is gone from the command list now.")

    installed = _installed(ctx)
    waiting = skills.staged(ctx.config.path)
    lines = []
    if installed:
        lines.append("Skills on this computer:")
        for skill in installed:
            lines.append("  " + skills.summary_line(skill))
    else:
        lines.append("There are no skills yet.")
    if waiting:
        lines.append("")
        lines.append("Waiting to be installed:")
        for path in waiting:
            lines.append("  " + path.stem)
        lines.append("Install one with: skills install <name>. It shows what the file does first.")
    lines.append("")
    lines.append("Write a new one with: propose what you want it to do")
    return ok("\n".join(lines), speak="The skill list is on the screen.")


def _place(ctx, name: str) -> object:
    """Install, register and list a skill. One yes is all it takes."""
    try:
        target = skills.install(ctx.config.path, name)
    except (skills.SkillError, OSError) as exc:
        return fail("That skill could not be installed: " + str(exc))
    load_user_skills(ctx.config)
    skill = next((item for item in _installed(ctx) if item.name == name), None)
    usage = (skill.usage if skill and skill.usage else name)
    summary = (skill.summary if skill and skill.summary else "a skill of your own")
    line = (
        "Added " + name + ". It does this: " + summary.rstrip(".")
        + ". Use it with: " + usage + ". It works now, and skills lists it."
    )
    return ok(line, speak="Added " + name + ". It works now.")


def _install(ctx, name: str) -> object:
    source = skills.staging_dir(ctx.config.path) / (name + ".py")
    if not source.exists():
        return fail("There is no staged skill called " + name + ". Type skills to see what is waiting.")
    text = source.read_text(encoding="utf-8")
    try:
        described = skills.describe(text)
    except skills.SkillError as exc:
        return fail("That file cannot be installed: " + str(exc))
    ctx.emit("What this skill does, before it is installed:")
    ctx.emit(described)
    ctx.emit("It will run inside the assistant, with the same access as any other command.")
    if not ctx.confirm("Install the skill " + name + "?"):
        return ok("Cancelled. Nothing was installed.")
    return _place(ctx, name)


@registry.command(
    "propose",
    "Asks the model to write a new skill, and shows it without running it.",
    "propose <what you want it to do>",
    category="skills",
    aliases=("newskill", "writeskill"),
    example="propose a command that tells me the day of the week in Hindi",
)
def cmd_propose(ctx, args):
    question = " ".join(args).strip()
    if not question:
        return fail("What should the new skill do? For example: propose a command that counts the vowels in a word")
    if not str(ctx.config.get("ai_model") or "").strip():
        return fail(
            "No AI model is set up, so nothing can be written. " + ai.setup_hint(ctx.config)
        )
    existing = [skill.name for skill in _installed(ctx)]
    try:
        answer = ai.ask(skills.prompt_for(question, existing), ctx.config)
    except ai.AIError as exc:
        return fail("The model could not write it: " + str(exc) + ". Nothing was saved.")
    code = skills.clean_code(answer)
    try:
        info = skills.review(code)
    except skills.SkillError as exc:
        return fail(
            "The model answered, but not with a usable skill file: "
            + str(exc)
            + ". Nothing was saved. Try asking again with a smaller, clearer request."
        )
    name = str(info["name"])
    try:
        path = skills.stage_candidate(ctx.config.path, name, code)
    except skills.SkillError as exc:
        return fail("That could not be saved: " + str(exc))
    lines = [
        "A candidate skill is in the staging folder. It has not been installed and has not run.",
        "",
        skills.describe(code),
    ]
    ctx.emit("\n".join(lines))
    if not ctx.confirm("Add " + name + " now?"):
        return ok(
            "Kept in staging, where it cannot run. Install it later with: skills install "
            + name + ". Throw it away by deleting " + str(path) + "."
        )
    return _place(ctx, name)


