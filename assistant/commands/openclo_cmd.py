"""The openclo command: look at OpenClaw, and hand it a task if it is there."""
from __future__ import annotations

from .. import openclo
from ..registry import registry
from ..result import fail, ok


def _status_text(state) -> str:
    lines = ["OpenClaw, a separate agent you install yourself. Nothing here needs it."]
    if state["installed"]:
        lines.append("  Program: found at " + state["program"])
        lines.append("  Version: " + (state["version"] or "it did not say"))
    else:
        lines.append("  Program: not found. Install it yourself from " + openclo.DOCS
                     + "/install if you want it; this assistant will not install it for you.")
    lines.append("  Gateway on 127.0.0.1:" + str(state["port"]) + ": "
                 + ("answering" if state["reachable"] else "not answering"))
    lines.append("  Gateway token: " + ("set, hidden" if state["token_set"] else "not set"))
    if state["models"]:
        lines.append("  Models it reports: " + ", ".join(state["models"]))
    if state["problem"]:
        lines.append("  It said: " + state["problem"])
    if not state["reachable"]:
        lines.append("  To start it yourself: openclaw gateway start, or "
                     "openclaw gateway --port " + str(state["port"]) + " in a terminal.")
    lines.append("")
    lines.append("Hand it a task with: openclo ask <what you want done>. "
                 "Only what OpenClaw itself answers comes back; this assistant does not "
                 "run that task, and nothing of yours is passed to it except the words you type.")
    return "\n".join(lines)


@registry.command(
    "openclo",
    "Checks whether OpenClaw is installed and answering on this machine, and hands it a task if it is.",
    "openclo [ask <task>]",
    category="ai",
    aliases=("openclaw", "claw"),
    example="openclo ask what is on my calendar tomorrow",
)
def cmd_openclo(ctx, args):
    words = [word for word in args if word]
    action = words[0].lower() if words else ""
    if action in {"ask", "run", "do", "task"}:
        task = " ".join(words[1:]).strip()
        if not task:
            return fail("What should OpenClaw do? For example: openclo ask what is on my calendar tomorrow")
        try:
            answer = openclo.ask(task, ctx.config)
        except openclo.OpenClawError as exc:
            return fail(str(exc))
        return ok("OpenClaw answered:\n" + answer)
    if words and action not in {"status", "check", "info"}:
        # any other words are treated as the task itself
        try:
            answer = openclo.ask(" ".join(words), ctx.config)
        except openclo.OpenClawError as exc:
            return fail(str(exc))
        return ok("OpenClaw answered:\n" + answer)
    return ok(_status_text(openclo.status(ctx.config)))
