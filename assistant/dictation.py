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
        result = (hear or hearing.hear)(context.config)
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
