"""Help, settings and leaving."""
from __future__ import annotations

from .. import __version__, nlu, roles, updates
from ..registry import Command, registry
from ..result import Result, fail, leave, ok


def format_short_list(config=None, hint: str = "") -> str:
    """The whole command list, grouped, one line per command."""
    name = roles.name_of(config) if config is not None else roles.DEFAULT_NAME
    lines = [name + " " + __version__ + ". Type a command and press Enter.", ""]
    lines.append("Type help all for the usage line of every command.")
    lines.append("Type help followed by a command name for one command in detail.")
    if hint:
        lines.append("")
        lines.append(hint)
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


def first_for_role(ctx) -> str:
    """The commands worth naming first, for the role chosen on this machine."""
    role = roles.role_of(ctx.config)
    if role == roles.DEFAULT_ROLE:
        return ""
    return ("Set up for " + role + ". Worth starting with: "
            + ", ".join(roles.highlighted(ctx.config)) + ".")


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
    "role",
    "Shows or changes what the assistant assumes you do, which changes how answers are written.",
    "role [student | developer | writer | researcher | general]",
    category="settings",
    aliases=("aboutme",),
    example="role developer",
)
def cmd_role(ctx, args):
    from .. import roles

    if not args:
        return ok(roles.describe(ctx.config) + "\n\n" + roles.role_question(),
                  speak="Your role is " + roles.role_of(ctx.config) + ".")
    chosen = roles.role_from_number(" ".join(args)) or " ".join(args).strip().lower()
    if chosen not in roles.ROLES:
        return fail("That is not one of the roles. Type role to see them.")
    ctx.config.set("role", chosen)
    return ok("Set up for " + chosen + ": " + roles.ROLES[chosen]
              + ". Answers will be written for that from now on.")


@registry.command(
    "listen",
    "Listens for spoken commands until you stop it. Nothing listens unless you type this.",
    "listen",
    category="voice",
    aliases=("listening", "microphone"),
)
def cmd_listen(ctx, args):
    from .. import hearing, listening

    if not hearing.can_listen(ctx.config):
        return fail(hearing.describe(ctx.config) + " " + hearing.engine_missing_message()
                    + " Nothing is listening.")

    ctx.emit(listening.describe_step("open"))
    ctx.speaker.say(hearing.describe(ctx.config))
    ctx.speaker.say("The microphone is open. Say a command, or say stop listening.")
    from ..cli import dispatch, resolve
    from ..registry import parse_line

    empty = 0
    while True:
        # The voice is off for as long as the microphone is open, so nothing is
        # said over him; it comes back the moment the words are in.
        from .. import dictation

        attempt = dictation.capture(ctx)
        heard = attempt.text.strip() if attempt.ok else ""
        if attempt.error and not heard:
            ctx.emit(attempt.error)
            ctx.speaker.say(attempt.error)
            return fail(attempt.error)
        if not heard:
            empty += 1
            if empty >= listening.MAX_EMPTY:
                ctx.emit(listening.describe_step("silent"))
                ctx.speaker.say(listening.describe_step("silent"))
                return fail(listening.describe_step("silent"))
            ctx.emit(listening.describe_step("nothing"))
            continue
        empty = 0
        ctx.emit(listening.describe_step("heard", heard))
        ctx.speaker.say(listening.describe_step("heard", heard))
        if getattr(attempt, "announcement", ""):
            ctx.emit(attempt.announcement)
            ctx.speaker.say(attempt.announcement)
        if listening.is_stop(heard):
            break
        if attempt.unsure:
            # The engine was not sure of that phrase. It is read back and asked
            # about, exactly as the window does, and nothing runs until the
            # person says yes. This is the path a screen reader user takes.
            question = ("I heard \"" + heard + "\" and I am not sure of that one, so "
                        "nothing has run. Say yes to run it, or say it again.")
            ctx.emit(question)
            if not listening.is_yes(ctx.ask("Run it? ")):
                ctx.emit(listening.describe_step("nothing"))
                continue
        try:
            name, rest, raw = parse_line(heard)
            if not name:
                continue
            name, rest = resolve(name, rest, raw, ctx)
        except Exception:
            ctx.emit("That did not sound like a command. Say help to hear what works.")
            ctx.speaker.say("That did not sound like a command.")
            continue
        ctx.emit(listening.describe_step("doing", name + " " + " ".join(rest)))
        result = dispatch(name, list(rest), ctx)
        if result.text:
            ctx.emit(result.text)
        ctx.speaker.say(result.text or listening.describe_step("done"))
        # Then it invites the next turn by itself, so he never presses anything
        # between turns.
        if not result.exit_requested:
            ctx.speaker.say("Tell me, I am listening.")
        if result.exit_requested:
            break
    ctx.emit(listening.describe_step("closed"))
    ctx.speaker.say("The microphone is closed. Nothing is listening.")
    return ok("Listening stopped. The microphone is closed.")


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
    "everything",
    "Lists everything it can do, in groups, with the build each command arrived in.",
    "everything [group]",
    category="help",
    aliases=("inventory", "allcommands"),
    example="everything programs and windows",
)
def cmd_everything(ctx, args):
    from .. import inventory

    asked = " ".join(args).strip()
    if not asked:
        return ok(inventory.spoken_summary())
    title = inventory.find_group(asked)
    if not title:
        return fail("I do not have a group called " + asked + ". The groups are: "
                    + ", ".join(inventory.group_names()) + ".")
    return ok(inventory.one_group(title))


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
            format_short_list(ctx.config, first_for_role(ctx)),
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


#: Settings whose value is a key or a token. The listing says whether one is set
#: and never reads it out: this program speaks its answers aloud, and a key read
#: aloud is a key given away.
SECRET_SETTINGS = ("chatterbox_api_key", "ai_key", "openclo_token", "openclaw_hosted_key", "stt_api_key",
                   "qwen_tts_key")


def shown_value(key: str, value) -> str:
    """How a setting's value is printed: the value, or whether a secret is set."""
    if key in SECRET_SETTINGS:
        return "set, hidden" if str(value or "").strip() else "not set"
    return str(value)


SETTING_HELP = {
    "assistant_name": "What the assistant calls itself: the prompt, the greeting and the window title.",
    "home_place": "The town or district the weather reports for you, for example Baripada, Mayurbhanj, Odisha. Empty means the place this copy came with.",
    "live_listening": "Live listening: say the assistant's name, then speak. It answers as soon as you stop, and keeps listening until you say stop or press Stop. On by default; turn it off here to stop it listening.",
    "wake_line": "What it says when it wakes: full is the whole line, short is one word, silent says nothing. Full by default.",
    "role": "What you mostly do here: student, developer, writer, researcher or general. It changes how answers are written.",
    "speech_enabled": "Speak answers out loud. yes or no. The speak command changes it at once.",
    "speech_voice": "The name of the voice to use. Empty means the Windows default.",
    "speech_rate": "Voice speed from minus 10 to 10. Restart to apply.",
    "speech_volume": "Voice volume from 0 to 100. Restart to apply.",
    "speech_backend": "Which voice engine to use: windows-sapi, windows-powershell, pyttsx3, kokoro, coqui, piper, pico2wave, espeak-ng, espeak, spd-say, say, flite, festival, mimic3, chatterbox or chatterbox-api. Empty means automatic.",
    "kokoro_model": "Path to the Kokoro model file, if you installed Kokoro. Empty until then.",
    "kokoro_voices": "Path to the Kokoro voices file, if you installed Kokoro. Empty until then.",
    "piper_binary": "The Piper program, if you installed Piper. Empty until then.",
    "f5tts_model": "The F5-TTS model name, if you installed that package and its weights. Empty until then.",
    "coqui_model": "The Coqui TTS model name, if you installed that package. Empty until then.",
    "piper_model": "The Piper voice file, if you installed Piper. Empty until then.",
    "assistant_gender": "Whether it says sir or ma'am when you have not set your own title: male or female. Empty means sir.",
    "user_title": "What it calls you: your own name or word, such as Ayush or boss. Empty means sir or ma'am.",
    "assistant_role": "What you want it to be for, in your own words, added to the instructions a model is given. Empty means only the role setting counts.",
    "news_enabled": "Read a few headlines when you ask for them. Off by default.",
    "listen_on_start": "Open the microphone as soon as the window opens. On by default.",
    "microphone_enabled": "Whether the microphone may be used at all. On by default.",
    "speech_voice_language": "Which language's voices the voice list offers, such as english or hindi. english by default.",
    "ai_provider": "Which provider answers ask and chat: github, openrouter, gemini, openai, anthropic, cohere, nvidia, ollama, openclaw or openclaw-hosted. github by default.",
    "ai_key": "The key for that provider. Kept in the settings file and shown masked.",
    "ai_fallback_provider": "The provider to try when the one you chose fails, such as openrouter. Empty means no fallback.",
    "ai_fallback_model": "The model to ask on that fallback provider. Empty means its own default model.",
    "model_weight": "Which kind of model use picks: light runs on this computer, heavy goes to the provider. light by default.",
    "ai_base_url": "The address of the local model server. Ollama uses http://localhost:11434.",
    "ai_model": "Which local model answers the ask command. Empty means ask the server.",
    "ai_timeout": "How many seconds to wait for the model before giving up, 5 to 300.",
    "openclo_port": "The port OpenClaw's gateway listens on, if you use OpenClaw. 0 means 18789, its default.",
    "openclo_token": "OpenClaw's gateway token, if you use OpenClaw. Kept in the settings file and shown masked.",
    "openclaw_hosted_url": "The address of an OpenClaw that a provider hosts for you. Empty means OpenClaw runs on this computer.",
    "openclaw_hosted_key": "The key for that hosted OpenClaw. Kept in the settings file and shown masked.",
    "openclaw_hosted_model": "The model name the hosted OpenClaw answers with. openclaw by default.",
    "stt_engine": "How speech is turned into words: auto, faster-whisper or api. auto tries the engine on this computer first, then the service.",
    "stt_language": "No longer a choice: the language is worked out from each phrase as it is heard, so a Hindi sentence and an English one are each read in their own language. The value is kept only for older copies and is ignored.",
    "stt_model": "How large the speech model on this computer is: tiny, base, small, medium or large. small by default.",
    "stt_seconds": "How many seconds it waits for you to start speaking before it gives up, 1 to 30. 6 by default. Once you start, it keeps listening until you stop and a whole second of quiet passes.",
    "stt_second_ear": "Whether a phrase that came back without a command in it is heard again with the language forced the other way: auto, on or off. auto leaves it on for a command said at the microphone and off while live listening, because a mis-hearing is rarer than the wait. The same sound is read twice; nothing is guessed.",
    "stt_words": "Names the microphone should expect, separated by commas: programs, screen readers, your own projects, such as Unigram, NVDA, Notepad. They are given to the recogniser before it listens, and what it hears is put right against the same list. Empty means only the names the program came with.",
    "stt_device": "Which microphone to listen to, by name or by its number in the device list. Empty means the first real microphone, so a virtual cable or a stereo mix is skipped when a real one is there.",
    "stt_api_url": "The address of a speech-to-text service, if you use one instead of the engine here. Empty means this computer only.",
    "stt_api_key": "The key for that service. Kept in the settings file and shown masked.",
    "stt_api_model": "The model name that service answers with, such as whisper-1. whisper-1 by default.",
    "qwen_tts_key": "Your own key for Qwen TTS, which speaks through that service. Empty until you set one.",
    "qwen_tts_model": "The Qwen TTS model name. qwen-tts by default.",
    "cosyvoice_model": "The folder holding a CosyVoice model, if you installed one. Empty until then.",
    "melotts_language": "Which language MeloTTS speaks: EN, ES, FR, ZH, JP or KR. EN by default.",
    "styletts2_model": "The folder holding a StyleTTS2 model, if you installed one. Empty until then.",
    "styletts2_sample": "The voice sample file StyleTTS2 copies, if you use it. Empty means the voice it comes with.",
    "chatterbox_model": "A folder holding Chatterbox weights already downloaded. Empty means it fetches about 3.2 GB the first time it speaks.",
    "chatterbox_language": "The language Chatterbox speaks, as a code or a name such as hi or hindi. en by default.",
    "chatterbox_t3": "Which Chatterbox multilingual model to ask for: v3 or v2. Empty means whatever the installed package ships, which is v2 in chatterbox-tts 0.1.7.",
    "chatterbox_api_key": "The key for the hosted Chatterbox at fal.ai. Kept in the settings file and shown masked.",
    "parler_model": "The Parler-TTS model name, if you installed that package. parler-tts/parler-tts-mini-v1 by default.",
    "parler_description": "How Parler-TTS should sound, in plain words, such as a clear, calm voice at a normal pace.",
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
            lines.append("  " + key + " = " + shown_value(key, ctx.config.get(key)))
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
    "Says whether spoken commands can work here, and how to start them.",
    "mic",
    category="voice",
    aliases=("voiceinput",),
)
def cmd_mic(ctx, args):
    from .. import hearing

    if not hearing.can_listen(ctx.config):
        return fail(hearing.describe(ctx.config) + " " + hearing.engine_missing_message()
                    + " Nothing is listening.")
    return ok(
        "Spoken commands are available here. Type listen to start. Nothing listens "
        "until you do, the microphone is announced when it opens, and saying stop "
        "listening closes it at once."
    )


#: The three choices offered with a what-is-new notice.
NOTICE_CHOICES = (
    "What next?\n"
    "  1. Copy these notes\n"
    "  2. Close the notice\n"
    "  3. Open the download page\n"
    "Type a number and press Enter. An empty answer closes the notice. "
    "Nothing is downloaded or installed unless you choose it."
)


def _notice_choice(ctx, tag: str, link: str, notes_text: str, opener) -> str:
    """One choice about a what-is-new notice, and what to say about it."""
    from .. import whatsnew, winutil

    try:
        answer = ctx.ask("Number: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        answer = ""
    if answer in {"1", "copy", "c"}:
        worked, said = winutil.copy_text(notes_text)
        if worked:
            return "The notes are on the clipboard. Nothing was downloaded."
        return ("The notes could not be put on the clipboard: " + said
                + ". They are on the screen above. Nothing was downloaded.")
    if answer in {"3", "open", "o", "download"}:
        try:
            did_open, said = opener(link)
        except Exception as exc:
            did_open, said = False, str(exc)
        if did_open:
            return "The download page is open in your browser. Nothing was installed."
        return ("The page did not open: " + (said or "the browser said no")
                + ". The address is above. Nothing was downloaded.")
    whatsnew.dismiss(tag)
    return "The notice is closed, and it will not come back in this session. Nothing was downloaded."


@registry.command(
    "update",
    "Checks for a newer version, shows what changed, and installs nothing.",
    "update [notes]",
    category="settings",
    aliases=("upgrade", "updatecheck"),
    example="update",
)
def cmd_update(ctx, args):
    """Read the project's releases, then offer what changed and three choices."""
    from .. import whatsnew, winutil

    reader = getattr(ctx, "fetch", None) or updates.fetch_json
    opener = getattr(ctx, "open_page", None) or winutil.open_target
    words = [word.lower() for word in args]
    asked_for_notes = bool(words) and words[0] in {"notes", "whatsnew", "changes"}

    kind, tag, link, message = updates.result(reader)
    if kind != "newer":
        return ok(message)

    version = tag.lstrip("vV")
    if whatsnew.was_dismissed(tag) and not asked_for_notes:
        return ok(message + " You closed the notice for this version earlier in this session. "
                  "Type update notes to read it again. Nothing was downloaded.")

    notes_text = whatsnew.notes_for(tag, version,
                                    getattr(ctx, "fetch_text", None) or whatsnew.fetch_text)
    ctx.emit(message + "\n\n" + notes_text + "\n\n" + NOTICE_CHOICES)
    spoken = message + " " + notes_text.splitlines()[0]
    if len(notes_text.splitlines()) > 1:
        spoken += " " + " ".join(notes_text.splitlines()[1:3])
    ctx.speaker.say(spoken + " Type 1 to copy the notes, 2 to close, or 3 to open the download page.")
    said = _notice_choice(ctx, tag, link, notes_text, opener)
    return ok(said)


@registry.command(
    "stop",
    "Stops the voice at once, and leaves the words on the screen.",
    "stop",
    category="settings",
    aliases=("shutup", "silence"),
)
def cmd_stop(ctx, args):
    """The same thing F3 does, for anyone who would rather type it."""
    ctx.speaker.stop()
    return ok("Stopped speaking. The words stay on the screen.")


@registry.command(
    "clear",
    "Clears the screen and says so, so the next answer starts at the top.",
    "clear",
    category="system",
    aliases=("cls", "clearscreen"),
)
def cmd_clear(ctx, args):
    """The same thing F5 does, for anyone who would rather type it."""
    ctx.emit("\n" * 20)
    return ok("Screen cleared.")


CONTACT_EMAIL = "ayushkumarsahu836@gmail.com"
PROJECT = "https://github.com/ayushkumarsahu836-gif/All-in-One-Assistant-Pro"
FEEDBACK_URL = PROJECT + "/issues/new"


def _document(name: str) -> str:
    """The document that travels inside the program, or a file beside it if newer."""
    from pathlib import Path
    import sys

    from .. import documents

    if name == "LICENSE":
        return documents.LICENCE
    if name == "PRIVACY.md":
        return documents.PRIVACY
    places = [Path.cwd(), Path(getattr(sys, "_MEIPASS", ".")), Path(__file__).resolve().parents[2]]
    for folder in places:
        path = folder / name
        try:
            if path.is_file():
                return path.read_text(encoding="utf-8")
        except OSError:
            continue
    return ""


@registry.command(
    "feedback",
    "How to report a problem or ask for something, with the address and the link.",
    "feedback",
    category="help",
    aliases=("contact",),
)
def cmd_feedback(ctx, args):
    """The way to reach the person who made this, and it opens the issues page."""
    from .. import winutil

    lines = [
        "Help and feedback.",
        "Email: " + CONTACT_EMAIL,
        "Issues, which go straight to the project: " + FEEDBACK_URL,
        "Project page: " + PROJECT,
        "When you write, say what you typed, what you expected, and what you got. "
        "That is enough to start.",
    ]
    ctx.emit("\n".join(lines))
    opener = getattr(ctx, "open_page", None) or winutil.open_target
    opened = ""
    try:
        did_open, said = opener(FEEDBACK_URL)
        if did_open:
            opened = " The issues page is open in your browser."
        elif said:
            opened = " The browser did not open it: " + said + "."
    except Exception:
        opened = ""
    return ok("Email " + CONTACT_EMAIL + ", or open the issues page at " + FEEDBACK_URL + "."
              + opened)


@registry.command(
    "licence",
    "Shows the licence this program is released under. licence third shows the "
    "notices for the one module taken from another project.",
    "licence",
    category="help",
    aliases=("license",),
)
def cmd_licence(ctx, args):
    wanted = " ".join(args).strip().lower()
    if wanted in {"third", "third party", "third-party", "other", "notices"}:
        notices = _document("THIRD-PARTY-NOTICES")
        if notices:
            ctx.emit(notices)
            return ok("The third-party notices are on the screen. The one module taken "
                      "from another project is Freefall's, under the MIT licence.")
        return ok("Nothing here comes from another project.")
    text = _document("LICENSE")
    if text:
        ctx.emit(text)
        return ok("The full licence is on the screen. It is the MIT licence.")
    return ok("This program is released under the MIT licence. The full text is in LICENSE in "
              "the project at " + PROJECT + ", and you can write to " + CONTACT_EMAIL + " about it.")


@registry.command(
    "privacy",
    "Shows the privacy policy: what stays on this computer and what is sent away.",
    "privacy",
    category="help",
    aliases=("privacypolicy",),
)
def cmd_privacy(ctx, args):
    text = _document("PRIVACY.md")
    if text:
        ctx.emit(text)
        return ok("The privacy policy is on the screen. Questions about it go to " + CONTACT_EMAIL + ".")
    return ok("Nothing is uploaded except what you ask for: a question goes to the model provider "
              "you chose, and nothing else leaves this computer. The full policy is in PRIVACY.md "
              "in the project at " + PROJECT + ". Questions go to " + CONTACT_EMAIL + ".")


@registry.command(
    "preview",
    "Speaks a short sample in a voice, so it can be heard before it is chosen.",
    "preview [language or voice]",
    category="settings",
    aliases=("sample", "hear"),
    example="preview hindi",
)
def cmd_preview(ctx, args):
    """Hear the voice first. Nothing opens: the sample is spoken by this program."""
    from .. import catalog

    asked = " ".join(args).strip().lower()
    language = asked or "english"
    sample = catalog.sample_for(language)
    ctx.emit("Preview in " + language + ": " + sample)
    ctx.speaker.say(sample)
    return ok("That was the voice in " + language + ". To keep it, choose it in the settings "
              "with menu, item 2, or in the window's settings, and it is saved with the rest.")

@registry.command(
    "intro",
    "Says who it is and what it does, in two sentences.",
    "intro",
    category="settings",
    aliases=("introduce", "whoareyou", "yourself"),
    example="intro",
)
def cmd_intro(ctx, args):
    from .. import style

    return ok(style.introduction(ctx.config))
