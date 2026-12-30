"""The words the microphone is told to expect before it listens."""
from __future__ import annotations

from .. import vocabulary
from ..registry import registry
from ..result import fail, ok

#: How many names he may add himself. Past this the hint stops being a hint and
#: starts being a paragraph, which the engine reads as a sentence of its own.
MOST = 60


@registry.command(
    "names",
    "Lists the names the microphone is told to expect, or adds one to that list.",
    "names [add <name> | remove <name> | reset]",
    category="voice",
    aliases=("vocabulary",),
    example="names add Unigram",
)
def cmd_words(ctx, args):
    """The list the recogniser is given, and the one he can change by voice."""
    config = ctx.config
    action = (args[0].strip().lower() if args else "")
    rest = " ".join(args[1:]).strip()

    if not action or action in ("list", "show", "all"):
        names = vocabulary.words(config)
        added = vocabulary.extra(config)
        lines = [str(len(names)) + " names are given to the microphone before it listens, "
                 "and what it hears is put right against the same list."]
        if action == "all":
            lines.append("It expects: " + ", ".join(names) + ".")
        else:
            # The whole list is fifty names: read out in one go it is a wall of
            # words, so the first few are named and the rest are counted.
            lines.append("It expects: " + ", ".join(names[:12])
                         + (", and " + str(len(names) - 12) + " more." if len(names) > 12
                            else "."))
            lines.append("Say names all to hear every one.")
        if added:
            lines.append("You added: " + ", ".join(added) + ".")
        lines.append("To add a name, say names add, then the name. To take one out, "
                     "names remove, then the name. To go back to the list it came with, "
                     "say names reset.")
        return ok(" ".join(lines))

    if action == "add":
        if not rest:
            return fail("Which name? Say names add, then the name, for example names add "
                        "Unigram.")
        added = vocabulary.extra(config)
        if any(name.lower() == rest.lower() for name in added):
            return ok(rest + " is already on the list, so nothing changed.")
        if len(added) >= MOST:
            return fail("The list already holds " + str(MOST) + " names, which is as many as "
                        "the microphone can be given. Take one out first: names remove, then "
                        "the name.")
        added.append(rest)
        config.set("stt_words", ", ".join(added))
        config.save()
        return ok("Added " + rest + ". The microphone is told to expect it, and what it hears "
                  "is put right to that spelling. It takes effect on the next phrase.")

    if action == "remove":
        if not rest:
            return fail("Which name? Say names remove, then the name.")
        added = vocabulary.extra(config)
        left = [name for name in added if name.lower() != rest.lower()]
        if len(left) == len(added):
            return fail(rest + " is not one of the names you added, so nothing changed. "
                        "Say names to hear the whole list.")
        config.set("stt_words", ", ".join(left))
        config.save()
        return ok("Removed " + rest + ". It is no longer given to the microphone.")

    if action == "reset":
        config.set("stt_words", "")
        config.save()
        return ok("The list is back to the names the program came with. Nothing you added "
                  "is expected any more.")

    return fail("Names, then add, remove or reset. Say names on its own to hear the list.")
