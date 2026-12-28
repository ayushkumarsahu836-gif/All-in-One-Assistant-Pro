"""The command loop: read a line, run one command, speak the answer."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
import time
import traceback
from datetime import datetime
from typing import Callable, List, Optional, Sequence

from . import roles, shortcuts
from . import gate
from . import __version__
from . import hinglish, nlu, voiceaccess
from .commands import load_all
from .config import Config, default_config_dir
from .context import Context
from .notes import NoteStore
from .registry import ParseError, parse_line, registry
from .skills import load_skills
from .result import Result, fail, ok
from .speech import Speaker
from .timers import TimerManager

PROMPT = "assistant> "
SPEAK_LIMIT = 700
GREETING = (
    "All in One Assistant Pro is ready. "
    "Type help for the command list, or exit to quit."
)


def build_context(
    config: Config,
    speaker: Optional[Speaker] = None,
    out: Callable[[str], None] = print,
    input_func: Callable[[str], str] = input,
    debug: bool = False,
    fetch: Optional[Callable[..., object]] = None,
    fetch_text: Optional[Callable[..., str]] = None,
) -> Context:
    """Build the object every command receives."""
    if speaker is None:
        speaker = Speaker(
            enabled=bool(config.get("speech_enabled")),
            rate=int(config.get("speech_rate")),
            volume=int(config.get("speech_volume")),
            voice=str(config.get("speech_voice") or ""),
            preferred=str(config.get("speech_backend") or ""),
            kokoro_model=str(config.get("kokoro_model") or ""),
            kokoro_voices=str(config.get("kokoro_voices") or ""),
            piper_binary=str(config.get("piper_binary") or ""),
            piper_model=str(config.get("piper_model") or ""),
            coqui_model=str(config.get("coqui_model") or ""),
            f5tts_model=str(config.get("f5tts_model") or ""),
            chatterbox_model=str(config.get("chatterbox_model") or ""),
            chatterbox_language=str(config.get("chatterbox_language") or "en"),
            chatterbox_t3=str(config.get("chatterbox_t3") or "v3"),
            chatterbox_api_key=str(config.get("chatterbox_api_key") or ""),
        )
    context = Context(
        config=config,
        speaker=speaker,
        notes=NoteStore(config.path.parent / "notes.json"),
        todos=NoteStore(config.path.parent / "todos.json"),
        timers=TimerManager(lambda message: None),
        out=out,
        input_func=input_func,
        debug=debug,
    )
    if fetch is not None:
        context.fetch = fetch
    if fetch_text is not None:
        context.fetch_text = fetch_text
    context.timers = TimerManager(context.emit, config.path.parent / "timers.json")
    return context


def log_error(context: Context, command_name: str, exc: BaseException) -> Optional[str]:
    """Write a full traceback to a log file, so no failure is invisible."""
    path = context.config.path.parent / "errors.log"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as stream:
            stream.write(datetime.now().isoformat() + "  " + command_name + "\n")
            stream.write("".join(traceback.format_exception(type(exc), exc, exc.__traceback__)))
            stream.write("\n")
    except OSError:
        return None
    return str(path)


def dispatch(name: str, args: Sequence[str], context: Context) -> Result:
    """Run one command by name and turn every failure into words."""
    command = registry.get(name)
    if command is None:
        message = ("I heard \"" + name + "\" and I do not have a command for that yet.")
        suggestions = registry.suggest(name)
        if suggestions:
            message += " Did you mean " + ", ".join(suggestions) + "?"
        message += (" Say it again, press Dictate to put the words in the command field. "
                    "Type help for the list of commands, or tell me what it should do "
                    "and I will add it.")
        return fail(message)
    # One place, before anything runs: a typed line, a step of a plan and a
    # model's tool call all arrive here, so the check cannot be gone around.
    verdict = gate.check(name, args)
    context.gate_asked = False
    if verdict.decision == "deny":
        return fail("I did not run that: " + verdict.why + ". Nothing was done.")
    if verdict.decision == "ask":
        allowed = (context.typed_confirm(verdict.word, verdict.question)
                   if verdict.word else context.confirm(verdict.question))
        if not allowed:
            return fail("Cancelled. Nothing was changed.")
        context.gate_asked = True
    try:
        result = command.handler(context, list(args))
    except KeyboardInterrupt:
        return fail("Cancelled. Nothing was changed.")
    except SystemExit:
        raise
    except Exception as exc:  # never let one command take the assistant down
        log_path = log_error(context, command.name, exc)
        try:
            from . import applog

            applog.failed(applog.folder_for(context.config), command.name, exc)
        except Exception:
            pass
        message = "The command " + command.name + " failed: " + str(exc) + ". Nothing else was changed."
        if log_path:
            message += " The details were written to " + log_path + "."
        return fail(message)
    if result is None:
        return ok("Done.")
    if not isinstance(result, Result):
        return ok(str(result))
    return result


def spoken_text(result: Result) -> str:
    """Keep the voice to a readable length; long answers stay on the screen."""
    text = result.spoken
    if len(text) <= SPEAK_LIMIT:
        return text
    cut = text[:SPEAK_LIMIT]
    if " " in cut:
        cut = cut[: cut.rfind(" ")]
    return cut + ". The rest of the answer is on the screen."


def strip_name(line: str, context: Context) -> str:
    """Take the assistant's own name off the front, so "Jarvis, time" works.

    He asked to be able to call it by the name he gives it. The name is only
    removed when it is the first word and is followed by a comma, a space and
    more words, so a command that happens to start with the same letters is
    left alone.
    """
    text = (line or "").strip()
    if not text:
        return text
    try:
        from . import roles

        name = roles.name_of(context.config).strip().lower()
    except Exception:
        return text
    if not name:
        return text
    lowered = text.lower()
    for lead in (name + ",", name + " ", name + ":", name + " -"):
        if lowered.startswith(lead):
            rest = text[len(lead):].strip()
            if rest:
                return rest
    return text


#: How long a command has to take before it earns a completion line. Anything
#: quicker is answered by its own words, and a second sentence would be chatter.
SLOW_SECONDS = 1.5

#: The commands that do a piece of work rather than answer a question. Each one
#: says a short line before it starts and another when it is done. Nothing is
#: spoken while the microphone is open, so neither line can talk over him.
TASK_COMMANDS = frozenset({
    "download", "pull", "install", "skills", "update", "openclo", "voiceaccess",
    "hearing", "menu", "setup", "app", "open",
})


def run_line(line: str, context: Context) -> Result:
    """Run whatever the user typed on one line."""
    import time

    line = strip_name(line, context)
    started_at = time.monotonic()
    try:
        name, args, raw = parse_line(line)
    except ParseError as exc:
        return fail("I could not read that line: " + str(exc) + ". Check the quotation marks.")
    if not name:
        return Result(text="", speak="")
    name, args = resolve(name, list(args), raw, context)
    try:
        from . import applog

        applog.said(applog.folder_for(context.config), line,
                    understood=(name + (" " + " ".join(args) if args else "")))
    except Exception:
        pass
    # Every task says what it is about to do, in its own words: "OK sir,
    # opening Notepad." A command with no name of its own keeps the plain line.
    action = ""
    if name in TASK_COMMANDS:
        try:
            from . import style

            action = style.action_for(name, " ".join(args))
            context.speaker.say(style.doing(context.config, action))
        except Exception:
            action = ""
    result = dispatch(name, args, context)
    try:
        from . import applog

        applog.ran(applog.folder_for(context.config), name, bool(result.ok), result.text or result.spoken)
    except Exception:
        pass
    if action and result.ok and name in ("app", "open"):
        # Those two have just said "opening Notepad" and will say "Notepad is
        # open", so their own "Opening Notepad." would be the same thing twice.
        result.speak = ""
    # Remember the answer, so `repeat` can say it again. An answer that is
    # itself a repeat must not replace what it repeated.
    if result.text and not result.exit_requested and not result.echo:
        context.last_answer = result
    context.last_line = raw
    # The second half of the pair: a short line once the work is finished.
    try:
        from . import style

        if (name in TASK_COMMANDS or (time.monotonic() - started_at) >= SLOW_SECONDS) \
                and result.ok and not result.exit_requested:
            done = style.finished_for(name, " ".join(args)) if name in TASK_COMMANDS else ""
            context.speaker.say(style.completed(context.config, done))
    except Exception:
        pass
    return result


def resolve(name: str, args: List[str], raw: str, context: Context):
    """Ask the sentence layer when the command word is unknown or ambiguous.

    "open notepad" is a sentence, not a file called notepad, so the words that
    are both a command and the start of a sentence are looked at by the
    sentence layer first. Everything else goes straight to the registry.
    """
    # His Hindi arrives written in Devanagari, where no command name matches it.
    # It is turned back into the words the app reads before anything else looks
    # at it, and the converted sentence then takes exactly the same path.
    if hinglish.has_devanagari(raw):
        converted = hinglish.to_command_text(raw, registry.names())
        if converted and converted != raw:
            try:
                heard_name, heard_args, _heard = parse_line(converted)
            except Exception:
                heard_name = None
            if heard_name:
                return resolve(heard_name, list(heard_args), converted, context)
    # A phrase that is written down wins over both the command word and the guess
    # below: "task view" is the Windows key and not the to-do list. Only the
    # written tables are asked here, because the sentences Voice Access can also
    # read would take "open C:\Users" and "search for BBC News" away from the
    # layer that reads them better.
    exact = voiceaccess.resolve(raw, written_only=True)
    if exact is not None and registry.get(exact.command) is not None:
        if context.debug:
            context.out("Understood as: " + exact.line())
        return exact.command, list(exact.args)

    if registry.get(name) is None or name.lower() in nlu.OPENERS:
        understood = nlu.interpret(raw, registry)
        if understood is not None:
            if context.debug:
                context.out("Understood as: " + understood.command + " " + " ".join(understood.args))
            return understood.command, list(understood.args)
    if registry.get(name) is None:
        # Then the rest of the words Windows' own Voice Access understands, so
        # the phrasing he already knows from Windows works here too.
        plan = voiceaccess.resolve(raw)
        if plan is not None and registry.get(plan.command) is not None:
            if context.debug:
                context.out("Understood as: " + plan.line())
            return plan.command, list(plan.args)
    if registry.get(name) is None:
        # Then by its words: the command list is the vocabulary, so a plain
        # sentence reaches the command that does the thing even when it is
        # phrased in a way no pattern anticipated.
        by_words = nlu.resolve(raw, registry, ask=getattr(context, "ask", None))
        if by_words is not None:
            if context.debug:
                context.out("Understood as: " + by_words.command)
            return by_words.command, list(by_words.args)
    return name, list(args)


def _next_line(context: Context, prompt: str) -> str:
    """One line from the person, with the function keys working if they can be read."""
    try:
        line = shortcuts.read_line(prompt)
    except (KeyboardInterrupt, EOFError):
        raise
    except Exception:
        line = None
    if line is None:
        return context.input_func(prompt)
    return line


def _interactive() -> bool:
    """Whether a person is at a keyboard, so a question will be answered."""
    try:
        return bool(sys.stdin is not None and sys.stdin.isatty())
    except (AttributeError, ValueError, OSError):
        return False


def _first_run(context: Context) -> None:
    """Ask the one role question the first time, and never again unless asked.

    Nothing here may stop the assistant from starting: a closed console, a
    keyboard interrupt or a settings file that cannot be written all leave the
    general role in place and carry on.
    """
    if str(context.config.get("role") or "").strip():
        return
    try:
        context.out(roles.role_question())
        answer = context.ask("Number: ")
    except (EOFError, KeyboardInterrupt, OSError):
        answer = ""
    chosen = roles.role_from_number(answer) or roles.DEFAULT_ROLE
    try:
        context.config.set("role", chosen)
    except Exception:
        return
    try:
        context.out("Set up for " + chosen + ". You can change it with: settings set role <name>")
        context.speaker.say("Set up for " + chosen + ".")
    except Exception:
        return


def set_window_title(config) -> None:
    """Put the assistant's name in the console window title, on Windows."""
    try:
        import ctypes

        ctypes.windll.kernel32.SetConsoleTitleW(roles.name_of(config))  # type: ignore[attr-defined]
    except Exception:
        return None


#: The one-shot commands that read the timer file. They need it picked up first,
#: or they answer about a list that has not been loaded yet.
TIMER_FILE_COMMANDS = ("timers", "canceltimer")


def restore_timers(context: Context) -> List[str]:
    """Pick up the timers written down last time, and say which ones finished.

    The loop does this when it starts. A one-shot run does it for the commands
    that read the timer file, so `timers` and `canceltimer` on the command line
    answer about the timers that are really running.
    """
    messages = []
    for number, label, _ends_at in context.timers.restore():
        message = "Timer " + str(number) + " finished while the assistant was closed"
        if label:
            message += ": " + label
        messages.append(message + ".")
    return messages


def run_loop(context: Context, prompt: str = "") -> int:
    if not prompt:
        prompt = roles.prompt_of(context.config)
    customised = (str(context.config.get("assistant_name") or "").strip()
                  or roles.role_of(context.config) != roles.DEFAULT_ROLE)
    greeting = roles.greeting(context.config) if customised else GREETING
    context.out(greeting)
    context.speaker.say(greeting)
    for message in restore_timers(context):
        context.emit(message)
    last_interrupt = 0.0
    last_answer = ""
    while True:
        try:
            line = _next_line(context, prompt)
        except KeyboardInterrupt:
            now = time.monotonic()
            if now - last_interrupt < 3.0:
                context.out("")
                context.out("Goodbye.")
                context.speaker.say("Goodbye.")
                break
            last_interrupt = now
            context.out("")
            context.out("To leave, type exit and press Enter. Press Control C twice quickly to leave now.")
            context.speaker.say("To leave, type exit and press Enter.")
            continue
        except EOFError:
            context.out("")
            context.out("Goodbye.")
            context.speaker.say("Goodbye.")
            break
        if line.startswith("<") and line.endswith(">"):
            key = line[1:-1].upper()
            if key == "STOP":
                context.speaker.stop()
                continue
            if key == "CLEAR":
                context.out("\n" * 3 + "Screen cleared.")
                continue
            name = shortcuts.command_for(key)
            if not name:
                continue
            if name == "repeat" and not last_answer:
                context.out("There is no answer to repeat yet.")
                context.speaker.say("There is no answer to repeat yet.")
                continue
            if name == "stop":
                context.speaker.stop()
                context.out("Stopped.")
                continue
            line = name
        result = run_line(line, context)
        if result.text:
            context.out(result.text)
            last_answer = result.text
        speech = spoken_text(result)
        if speech:
            context.speaker.say(speech)
        if result.exit_requested:
            break
    context.speaker.wait(20.0)
    context.speaker.close()
    return 0


def unload_user_skill(name: str) -> bool:
    """Take one skill out of the command list, for one just removed."""
    return registry.remove(name) is not None


def load_user_skills(config: Config) -> int:
    """Add the person's own skills to the command list, without shadowing any."""
    added = 0
    for skill in load_skills(config.path):
        if skill.name in registry:
            continue

        def handler(context, args, _run=skill.run):
            return _run(context, args)

        registry.command(
            skill.name,
            skill.summary or "A skill of your own.",
            skill.usage or skill.name,
            category="skills",
            example=skill.example,
        )(handler)
        added += 1
    return added


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="assistant",
        description="All-in-One Assistant Pro. With no arguments it opens the command prompt.",
    )
    parser.add_argument("--no-speech", action="store_true", help="print answers without speaking them")
    parser.add_argument("--config", metavar="PATH", help="use a different settings file")
    parser.add_argument("--debug", action="store_true", help="keep full error details in errors.log")
    parser.add_argument("--version", action="version", version="All-in-One Assistant Pro " + __version__)
    parser.add_argument(
        "command",
        nargs=argparse.REMAINDER,
        help="optional: run one command and exit, for example: assistant battery",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    arguments = build_parser().parse_args(argv)
    settings_file = (Path(arguments.config) if arguments.config
                     else default_config_dir() / "config.json")
    first_run = not Path(settings_file).exists()
    config = Config.load(arguments.config)
    if arguments.no_speech:
        config.set("speech_enabled", False)
    load_all()
    load_user_skills(config)
    set_window_title(config)
    context = build_context(config, debug=arguments.debug)
    # Recording starts here, before a command can run or fail: whatever happens
    # from this point is already on disk, so a crash cannot lose it.
    try:
        from . import applog

        applog.started(applog.folder_for(config), __version__)
    except Exception:
        pass
    if first_run and not [word for word in arguments.command if word] and _interactive():
        _first_run(context)

    words = [word for word in arguments.command if word]
    if words:
        name, args = resolve(words[0], words[1:], " ".join(words), context)
        chosen = registry.get(name)
        if chosen is not None and chosen.name in TIMER_FILE_COMMANDS:
            for message in restore_timers(context):
                context.emit(message)
        result = dispatch(name, args, context)
        if result.text:
            print(result.text)
        speech = spoken_text(result)
        if speech:
            context.speaker.say(speech)
        context.speaker.wait(20.0)
        context.speaker.close()
        return 0 if result.ok else 1

    try:
        return run_loop(context)
    except KeyboardInterrupt:
        context.speaker.close()
        return 130
