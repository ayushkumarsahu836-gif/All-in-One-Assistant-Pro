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
    lines.append("List the chat channels it has connected with: openclo channels. "
                 "Send a message through one of them with: openclo send <channel> <who> <text>. "
                 "You see the exact words and the exact recipient, and nothing is sent until "
                 "you say yes.")
    return "\n".join(lines)


def _send(ctx, words):
    """Send one message through OpenClaw, after showing the exact words and recipient."""
    if len(words) < 3:
        return fail(
            "Say it like this: openclo send telegram @mychat your message here. "
            "The channel first, then who it goes to, then the words. Nothing is sent until you "
            "say yes to the exact text and recipient."
        )
    channel = words[0].lower()
    target = words[1]
    message = " ".join(words[2:]).strip()
    if channel not in openclo.CHANNELS:
        return fail("OpenClaw does not list a channel called " + channel + ". It lists: "
                    + ", ".join(openclo.CHANNELS) + ". Nothing was sent.")
    if not message:
        return fail("There was no message text, so nothing was sent.")

    ctx.emit(
        "About to send, through OpenClaw, using the account you connected there:\n"
        "  Channel: " + channel + "\n"
        "  To: " + target + "\n"
        "  Text: " + message + "\n\n"
        "This is sent from your own account, and a message to another person cannot be unsent."
    )
    ctx.speaker.say("About to send through " + channel + " to " + target + ". The text is: "
                    + message)
    answer = ctx.ask("Send it? Type yes to send, or anything else to stop: ").strip().lower()
    if answer not in {"yes", "y", "send", "haan", "ha"}:
        return fail("Nothing was sent.")
    try:
        worked, said = openclo.send(channel, target, message)
    except openclo.OpenClawError as exc:
        return fail(str(exc) + " Nothing was sent.")
    if not worked:
        return fail("OpenClaw said the message did not go: " + said)
    return ok("Sent through " + channel + " to " + target + ". OpenClaw said: " + said)


@registry.command(
    "openclo",
    "Checks OpenClaw, hands it a task, lists its chat channels, or sends a message through one.",
    "openclo [ask <task> | channels | send <channel> <who> <text>]",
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
    if action in {"channels", "channel", "apps"}:
        try:
            ready, said = openclo.channel_status()
        except openclo.OpenClawError as exc:
            return fail(str(exc))
        if not ready:
            lines = ["OpenClaw is installed, but it reported no connected chat channel."]
        else:
            lines = ["Chat channels OpenClaw has connected:"]
            for name in ready:
                lines.append("  " + name + " (needs " + openclo.CHANNEL_NEEDS.get(name, "its own setup")
                             + " on OpenClaw's side)")
        lines.append("")
        lines.append("Every channel it lists: " + ", ".join(openclo.CHANNELS) + ".")
        lines.append("Connecting one is done in OpenClaw itself, not here: "
                     "openclaw channels add, or openclaw onboard.")
        if said and not ready:
            lines.append("")
            lines.append("What OpenClaw said: " + " ".join(said.split())[:400])
        return ok("\n".join(lines))

    if action in {"send", "message", "say"}:
        return _send(ctx, words[1:])

    if words and action not in {"status", "check", "info"}:
        # any other words are treated as the task itself
        try:
            answer = openclo.ask(" ".join(words), ctx.config)
        except openclo.OpenClawError as exc:
            return fail(str(exc))
        return ok("OpenClaw answered:\n" + answer)
    return ok(_status_text(openclo.status(ctx.config)))
