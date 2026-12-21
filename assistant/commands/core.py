"""Help, settings and leaving."""
from __future__ import annotations

from .. import __version__, nlu, updates
from ..registry import Command, registry
from ..result import Result, fail, leave, ok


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
    "shortcuts",
    "Lists the keyboard shortcuts that work in the prompt, and reads them aloud.",
    "shortcuts",
    category="help",
    aliases=("hotkeys",),
)
def cmd_shortcuts(ctx, args):
    from .. import shortcuts

    text = shortcuts.describe()
    return ok(text, speak="The shortcuts are on the screen.")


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

    machine = platform.machine() or "unknown"
    lines = [
        "All-in-One Assistant Pro " + __version__ + " (" + machine + ")",
        "Python " + sys.version.split()[0] + " on " + platform.platform(),
        "Voice: " + ctx.speaker.voice_name,
        "Settings file: " + str(ctx.config.path),
        "Notes file: " + str(ctx.notes.path),
        "Project page: " + updates.PROJECT_URL,
        "Type update to check whether a newer version exists.",
    ]
    return ok("\n".join(lines))


SETTING_HELP = {
    "speech_enabled": "Speak answers out loud. yes or no. The speak command changes it at once.",
    "speech_voice": "The name of the voice to use. Empty means the Windows default.",
    "speech_rate": "Voice speed from minus 10 to 10. Restart to apply.",
    "speech_volume": "Voice volume from 0 to 100. Restart to apply.",
    "speech_backend": "Which voice engine to use: windows-sapi, windows-powershell, pyttsx3, kokoro, coqui, piper, pico2wave, espeak-ng, espeak, spd-say, say, flite, festival or mimic3. Empty means automatic.",
    "kokoro_model": "Path to the Kokoro model file, if you installed Kokoro. Empty until then.",
    "kokoro_voices": "Path to the Kokoro voices file, if you installed Kokoro. Empty until then.",
    "piper_binary": "The Piper program, if you installed Piper. Empty until then.",
    "f5tts_model": "The F5-TTS model name, if you installed that package and its weights. Empty until then.",
    "coqui_model": "The Coqui TTS model name, if you installed that package. Empty until then.",
    "piper_model": "The Piper voice file, if you installed Piper. Empty until then.",
    "ai_endpoint": "The address of the local model server. Ollama uses http://localhost:11434.",
    "ai_model": "Which local model answers the ask command. Empty means ask the server.",
    "ai_timeout": "How many seconds to wait for the model before giving up, 5 to 300.",
    "openclo_port": "The port OpenClaw's gateway listens on, if you use OpenClaw. 0 means 18789, its default.",
    "openclo_token": "OpenClaw's gateway token, if you use OpenClaw. Kept in the settings file and shown masked.",
    "allow_model_commands": "Let a model run the assistant's safe read-and-add commands, such as time, battery, disk, note add, timer, app, folder and find. It can never reach anything that deletes, changes a setting or shuts down.",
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
        lines = [
            "Current settings. Change one with: settings set name value,",
            "or type menu for the settings screen with numbered choices.",
            "",
        ]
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
    "repeat",
    "Says the last answer again.",
    "repeat",
    category="help",
    aliases=("again", "saythatagain"),
)
def cmd_repeat(ctx, args):
    last = getattr(ctx, "last_answer", None)
    if last is None or not last.text:
        return fail("There is nothing to repeat yet. Type a command first.")
    return Result(text=last.text, speak=last.spoken, ok=last.ok, echo=True)


@registry.command(
    "phrases",
    "Lists the sentences you can say instead of commands.",
    "phrases",
    category="help",
    aliases=("sentences", "whatcanisay"),
)
def cmd_phrases(ctx, args):
    lines = ["Sentences you can say. The command each one runs is beside it.", ""]
    for sentence, effect in nlu.examples():
        lines.append("  " + sentence)
        lines.append("      runs: " + effect)
    lines.append("")
    lines.append("Type help for the command list itself.")
    return ok(
        "\n".join(lines),
        speak="The sentence list is on the screen. Type help for the command list.",
    )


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
    "Checks GitHub for a newer version and gives you the link. Installs nothing.",
    "update",
    category="settings",
    aliases=("upgrade", "updatecheck"),
    example="update",
)
def cmd_update(ctx, args):
    """Read the project's releases or tags and compare them with this copy."""
    reader = getattr(ctx, "fetch", None) or updates.fetch_json
    return ok(updates.check(reader))
