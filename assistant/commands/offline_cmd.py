"""What still works with the network unplugged, said plainly.

He asked for an engine that keeps working offline, and the honest answer is not
one word: it depends on which part. So this command answers it phrase by phrase,
from what is actually installed on this machine right now, rather than from what
the program hopes.

Three questions are asked, and each is a fact about this computer, not a guess:

* can it hear? (the recogniser on this computer, and the sound device)
* can it correct? (always: the correction runs here and needs nothing)
* can a model answer? (only if one runs here, or the network is up and a key is
  set)

Nothing here changes anything. It reports.
"""
from __future__ import annotations

import socket
from typing import List, Tuple

from .. import ai, hearing
from ..registry import registry
from ..result import ok

#: Where the network is looked for. One host is enough: the question is whether
#: there is a way out of this machine at all, not whether any particular service
#: is up. A quarter of a second, so the answer is not a wait.
PROBE = ("1.1.1.1", 443)
PROBE_SECONDS = 0.4

#: The commands that need the network. Everything else works without it.
NEEDS_NETWORK = (
    "ask", "chat", "search", "weather", "news", "place", "plan", "translate",
    "download", "update", "models", "model", "aimodel", "apikey",
)


def reachable() -> bool:
    """Whether there is any way out of this machine."""
    try:
        with socket.create_connection(PROBE, timeout=PROBE_SECONDS):
            return True
    except Exception:
        return False


def _hearing_line(config) -> Tuple[bool, str]:
    ready, why = hearing.local_ready()
    if ready:
        return True, ("Hearing works: the recogniser runs on this computer, so "
                      "commands are heard with no internet at all.")
    return False, ("Hearing needs setting up here: " + why + " Press Install hearing "
                   "while the internet is on, once, and it keeps working after that.")


def _model_line(config) -> Tuple[bool, str]:
    provider = ai.provider_of(config)
    if not provider:
        return False, ("No model is set up, so nothing is sent anywhere and nothing "
                       "is lost: the whole program works on this computer.")
    if provider in ai.RETIRED:
        return False, ai.retired_of(config)
    if provider == "ollama":
        return True, ("The model runs on this computer, so answers work with no "
                      "internet too.")
    if not ai.usable(config):
        return False, ("No key is set for " + provider + ", so no model is asked and "
                       "nothing is sent anywhere.")
    return False, ("Answers from a model need the internet: they go to " + provider
                   + ", and only the words of the phrase are sent, never the sound.")


def _counted() -> Tuple[int, List[str]]:
    """How many commands work without the network, and which need it."""
    free: List[str] = []
    for command in registry.all():
        if getattr(command, "category", "") == "test":
            continue
        if command.name in NEEDS_NETWORK:
            continue
        free.append(command.name)
    return len(free), sorted(set(NEEDS_NETWORK))


@registry.command(
    "offline",
    "Says what still works with no internet, and what needs it.",
    "offline",
    category="help",
    aliases=("offline?", "no internet"),
    example="offline",
)
def cmd_offline(ctx, args):
    config = ctx.config
    here = reachable()
    heard_ok, heard_said = _hearing_line(config)
    model_ok, model_said = _model_line(config)
    count, need = _counted()

    said: List[str] = []
    said.append("The internet is " + ("reachable from this computer right now."
                                      if here else "not reachable from this computer right now."))
    said.append(heard_said)
    said.append("The words are put right on this computer: sound matching, his own "
                "script and word order all run here, so a command said slightly "
                "wrong still reaches the right command with no internet.")
    said.append("Dictation works, and the words are never rewritten.")
    said.append(str(count) + " of the commands work with no internet: everything that "
                "opens, types, clicks, reads the screen, writes a note, sets a timer "
                "or touches a file.")
    said.append("These need the internet: " + ", ".join(need) + ".")
    said.append(model_said)
    if here and not heard_ok:
        said.append("While the internet is on, Install hearing is worth doing once.")
    return ok("\n".join(said))
