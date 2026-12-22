"""One dictation, heard while the assistant keeps quiet.

A person cannot be heard over the assistant's own voice. While the microphone
is open the voice is stopped and switched off, so nothing is said over the
person speaking; it comes back as soon as the words are in, and only then does
anything get said. The window, the listen loop and the tests all go through
here, so "silent while listening" is one piece of behaviour rather than three.
"""
from __future__ import annotations

from typing import Callable, Optional

from . import hearing


def listen_once(context, hear: Optional[Callable] = None):
    """Hear one command with the voice off, and switch it back afterwards.

    Returns whatever hearing returns: the words, the engine and how sure it is.
    """
    speaker = context.speaker
    was_on = bool(getattr(speaker, "enabled", True))
    try:
        speaker.stop()
    except Exception:
        pass
    speaker.enabled = False
    try:
        return (hear or hearing.hear)(context.config)
    finally:
        speaker.enabled = was_on
