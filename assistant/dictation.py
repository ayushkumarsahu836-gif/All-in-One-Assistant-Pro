"""One dictation, as one sequence: hold, hear, convert, hold the words, act.

A person cannot be heard over the assistant's own voice, and a microphone left
open keeps picking up the room. So the whole thing happens in one place, in
this order:

1. hold - the voice is stopped and switched off, and any listening loop is
   closed, so nothing is said and nothing is half-listening;
2. hear - one phrase is captured;
3. convert - the phrase becomes text, by whichever engine this machine has,
   the downloaded one or the speech-to-text address, because both come back
   through the same call;
4. hold the words - the microphone is closed again before anything is done
   with the text, and the text is what the app works from;
5. tell him it heard - one short cue, and only when there are words.

Nothing is spoken anywhere in that sequence. The cue is a sound, not a voice.
"""
from __future__ import annotations

from typing import Callable, Optional

from . import hearing

#: The two words the phone says as well, so the two apps cannot drift apart.
#: "dictated" means the words are in the field; "corrected" means the check read
#: them as a command and there is nothing to fix.
DICTATED = "dictated"
CORRECTED = "corrected"

#: What is said when the words do not read as anything the app can do. One
#: sentence, because a person who cannot see the screen cannot be told three
#: things about one transcript.
NOT_A_COMMAND = "I could not find a command in that. Say it again, or correct it."

#: What is said when nothing was heard at all.
NOTHING_HEARD = "I did not hear anything. Try again, or type it."

#: What is said when the words came through but the engine was not sure of them.
#: Doubt is said in words, not as a number: a person listening cannot act on
#: "sureness 20 out of 100", and he asked to be told before sending.
NOT_SURE = "I am not sure I heard that right."


def pane_line(text: str, unsure: bool = False) -> str:
    """What the answers pane says about one dictation.

    The words, and doubt in words. No engine name and no sureness figure: the
    number was never anything he could act on, and it read as a good result when
    it was a bad one.
    """
    line = "Dictated: " + (text or "").strip() + "."
    if unsure:
        line += " " + NOT_SURE
    return line


def reads_as_a_command(text: str) -> bool:
    """Whether the words read as something the app can do.

    This is the same reading a typed line gets, so the check cannot disagree
    with what pressing Send would do: the first word as a command name, then the
    sentence layer, then the words themselves. Nothing is run here.
    """
    line = " ".join((text or "").split())
    if not line:
        return False
    from . import hinglish, nlu
    from .registry import parse_line, registry

    # Hindi arrives in Devanagari, and a Hindi sentence that names a command has
    # to read as one, or live listening sends it to the model as a question.
    if hinglish.has_devanagari(line):
        line = hinglish.to_command_text(line, registry.names())

    try:
        name, _args, raw = parse_line(line)
    except Exception:
        name, raw = "", line
    if name and registry.get(name) is not None:
        return True
    try:
        if nlu.interpret(line, registry) is not None:
            return True
    except Exception:
        pass
    try:
        return nlu.resolve(raw or line, registry) is not None
    except Exception:
        return False


def self_check(text: str, unsure: bool = False,
               reads: Optional[Callable[[str], bool]] = None) -> str:
    """The one word, or the one thing that is wrong, after a dictation.

    "corrected" when the words already read as a command, which is the usual
    case and must not ask him to fix anything. A doubtful transcript is the
    exception: it is flagged in one short sentence even when it parses, because
    a misheard command that happens to read as a command is exactly the one he
    asked to be warned about. Only a transcript that reads as nothing gets the
    sentence that asks him to fix it.
    """
    if unsure:
        return NOT_SURE
    check = reads or reads_as_a_command
    try:
        good = bool(check(text))
    except Exception:
        good = False
    return CORRECTED if good else NOT_A_COMMAND


def _quiet(speaker) -> bool:
    """Stop the voice and switch it off. Returns whether it had been on."""
    was_on = bool(getattr(speaker, "enabled", True))
    try:
        speaker.stop()
    except Exception:
        pass
    speaker.enabled = False
    return was_on


def _close_microphone(mic) -> None:
    """Close anything that is holding the microphone open."""
    for name in ("stop_listening", "close", "stop"):
        closer = getattr(mic, name, None)
        if callable(closer):
            try:
                closer()
            except Exception:
                pass
            return


def capture(context, hear: Optional[Callable] = None, mic=None,
            cue: Optional[Callable[[], None]] = None):
    """The whole sequence, returning what hearing returns.

    The words are in the result, and the microphone is already closed by the
    time this returns, so whatever happens next works from the text and not
    from a live microphone.
    """
    from . import speech

    speaker = context.speaker
    was_on = _quiet(speaker)
    holder = mic if mic is not None else getattr(context, "microphone", None)
    try:
        _close_microphone(holder)
        if hear is not None:
            result = hear(context.config)
        else:
            # Dictation is his own sentence, not a command: the names the
            # recogniser is given are still a help, but nothing that comes back
            # is rewritten, because that would be the app editing his words.
            result = hearing.hear(context.config, names=False)
    finally:
        # Closed again on the way out, whether or not anything was heard.
        _close_microphone(holder)
        speaker.enabled = was_on
    heard = bool(str(getattr(result, "text", "") or "").strip())
    if heard:
        try:
            (cue or speech.chime)()
        except Exception:
            pass
    return result


def listen_once(context, hear: Optional[Callable] = None):
    """Kept for callers that only want the old behaviour: hear with the voice off."""
    return capture(context, hear=hear)
