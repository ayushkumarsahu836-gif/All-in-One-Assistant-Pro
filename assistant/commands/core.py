"""Help, settings and leaving."""
from __future__ import annotations

from .. import __version__
from ..registry import Command, registry
from ..result import fail, leave, ok


def format_short_list() -> str:
    """The whole command list, grouped, one line per command."""
    lines = ["All-in-One Assistant Pro " + __version__ + ". Type a command and press Enter.", ""]
    lines.append("Type help all for the usage line of every command.")
    lines.append("Type help followed by a command name for one command in detail.")
    lines.append("")
    for category, commands in registry.by_category().items():
        lines.append(category.upper())
        for command in commands:
            lines.append("  " + command.name + " - " + command.summary)
        lines.append("")
    lines.append("Every command also works when typed with its alias, if it has one.")
    return "\n".join(lines).rstrip()


def format_usage_list() -> str:
    lines = ["Every command, with its usage line.", ""]
    for category, commands in registry.by_category().items():
        lines.append(category.upper())
        for command in commands:
            lines.append("  " + command.usage + " - " + command.summary)
        lines.append("")
    return "\n".join(lines).rstrip()


def format_one(command: Command) -> str:
    lines = [command.name.upper(), command.summary, "", "Usage: " + command.usage]
    if command.aliases:
        lines.append("Also called: " + ", ".join(command.aliases))
    if command.example:
        lines.append("Example: " + command.example)
    if command.danger:
        lines.append("This command changes the computer. It asks for confirmation first.")
    return "\n".join(lines)


@registry.command(
    "help",
    "Lists every command, or explains one command.",
    "help [command | all]",
    category="help",
    aliases=("commands", "?"),
    example="help battery",
)
def cmd_help(ctx, args):
    if not args:
        return ok(
            format_short_list(),
            speak="The command list is on the screen. For one command in detail, type help and the command name.",
        )
    topic = " ".join(args).strip().lower()
    if topic in {"all", "every", "list"}:
        return ok(format_usage_list(), speak="The full usage list is on the screen.")
    command = registry.get(topic)
    if command is None:
        suggestions = registry.suggest(topic)
        hint = (" Did you mean " + ", ".join(suggestions) + "?") if suggestions else ""
        return fail("There is no command called " + topic + "." + hint + " Type help for the full list.")
    return ok(format_one(command))


@registry.command(
    "version",
    "Shows the version, the voice in use and where the settings live.",
    "version",
    category="help",
    aliases=("about",),
)
def cmd_version(ctx, args):
    import platform
    import sys

    lines = [
        "All-in-One Assistant Pro " + __version__,
        "Python " + sys.version.split()[0] + " on " + platform.platform(),
        "Voice: " + ctx.speaker.voice_name,
        "Settings file: " + str(ctx.config.path),
        "Notes file: " + str(ctx.notes.path),
    ]
    return ok("\n".join(lines))


SETTING_HELP = {
    "speech_enabled": "Speak answers out loud. yes or no. The speak command changes it at once.",
    "speech_rate": "Voice speed from minus 10 to 10. Restart to apply.",
    "speech_volume": "Voice volume from 0 to 100. Restart to apply.",
    "allow_power_actions": "Allow shutdown, restart and lock. Off by default.",
    "allow_file_delete": "Allow the delete command. Off by default.",
    "allow_typing": "Allow typing into other windows. Off by default.",
}


@registry.command(
    "settings",
    "Shows the settings, or changes one: settings set allow_file_delete yes",
    "settings [set <name> <value>]",
    category="settings",
    aliases=("config",),
    example="settings set speech_rate 2",
)
def cmd_settings(ctx, args):
    if not args:
        lines = ["Current settings. Change one with: settings set name value.", ""]
        for key in ctx.config.keys():
            lines.append("  " + key + " = " + str(ctx.config.get(key)))
            lines.append("      " + SETTING_HELP.get(key, ""))
        lines.append("")
        lines.append("Settings file: " + str(ctx.config.path))
        return ok("\n".join(lines))

    if args[0].lower() != "set":
        return fail("Use settings on its own to see the values, or settings set name value to change one.")
    if len(args) < 3:
        return fail("Which setting, and what value? For example: settings set speech_rate 2")
    key = args[1].strip()
    value = " ".join(args[2:]).strip()
    if key not in ctx.config.keys():
        return fail("There is no setting called " + key + ". Type settings to see them all.")
    try:
        stored = ctx.config.set(key, value)
    except KeyError:
        return fail("There is no setting called " + key + ".")
    except ValueError as exc:
        return fail(str(exc) + ". Nothing was changed.")
    try:
        ctx.config.save()
    except OSError as exc:
        return fail("The setting was changed for this session only: the file could not be saved (" + str(exc) + ").")
    return ok("Saved. " + key + " is now " + str(stored) + ".")


@registry.command(
    "speak",
    "Turns the voice on or off, or shows whether it is on.",
    "speak [on | off]",
    category="settings",
    aliases=("voice",),
)
def cmd_speak(ctx, args):
    choice = (args[0].lower() if args else "").strip()
    if choice in {"on", "yes"}:
        if not ctx.speaker.backend.available:
            return fail("No voice was found on this machine. Text output still works.")
        ctx.speaker.enabled = True
        return ok("The voice is on.")
    if choice in {"off", "no"}:
        ctx.speaker.enabled = False
        return ok("The voice is off. Answers are still printed as text.")
    if choice:
        return fail("Say speak on, or speak off.")
    if ctx.speaker.enabled:
        return ok("The voice is on, using " + ctx.speaker.backend.name + ".")
    return ok("The voice is off. Answers are printed as text only.")


@registry.command(
    "exit",
    "Closes the assistant.",
    "exit",
    category="help",
    aliases=("quit", "bye", "band"),
)
def cmd_exit(ctx, args):
    return leave("Goodbye. The assistant is closing.", "Goodbye.")


@registry.command(
    "mic",
    "Explains why the microphone is not on yet.",
    "mic",
    category="not-yet",
    aliases=("microphone", "voiceinput"),
)
def cmd_mic(ctx, args):
    return ok(
        "Listening through the microphone is not built yet, on purpose. "
        "A microphone that is always on can pick up the wrong words and run the wrong command, "
        "and that is not safe to ship before the command list has been tested on a real Windows machine. "
        "For now the assistant listens only to the keyboard."
    )


@registry.command(
    "update",
    "Explains why automatic updates are off.",
    "update",
    category="not-yet",
    aliases=("upgrade",),
)
def cmd_update(ctx, args):
    return ok(
        "Automatic updates are not enabled. This version never downloads or replaces anything by itself. "
        "To get a newer version, download it from the project page on GitHub and unpack it yourself."
    )
