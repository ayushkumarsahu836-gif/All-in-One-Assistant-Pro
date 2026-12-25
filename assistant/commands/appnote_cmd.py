"""Notes for one app only: the words the model follows while that app is in front.

"In Notepad, write dates as 25 December 2026" belongs to Notepad. Kept in one
small file the person owns, never read by the safety gate, and capped so a note
cannot crowd out the question (see assistant/perapp.py).
"""
from __future__ import annotations

from .. import perapp
from ..registry import registry
from ..result import fail, ok


@registry.command(
    "appnote",
    "Keeps instructions for one app only, followed while that app is in front.",
    "appnote add <app> <text> | appnote list | appnote remove <app> [n] | appnote clear",
    category="apps",
    aliases=("appnotes",),
    example="appnote add notepad sign with Best, Sam",
)
def cmd_appnote(ctx, args):
    words = list(args or [])
    what = (words[0] if words else "list").strip().lower()
    store = perapp.store_for(ctx.config)

    if what in ("list", "show", "all", ""):
        return ok(perapp.describe(ctx.config))

    if what in ("add", "set"):
        rest = words[1:]
        if len(rest) < 2:
            return fail("Say which app and what to follow, for example: "
                        "appnote add notepad sign with Best, Sam")
        app, text = rest[0], " ".join(rest[1:])
        try:
            note = store.add(app, text)
        except ValueError as exc:
            return fail(str(exc).capitalize() + ". Nothing was changed.")
        return ok("Noted for " + perapp.normalise(app) + ": " + note
                  + ". It is followed only while that app is in front, and it never "
                    "changes what the assistant asks before it acts.")

    if what in ("remove", "delete", "forget"):
        rest = words[1:]
        if not rest:
            return fail("Say which app: appnote remove notepad, or appnote remove notepad 2")
        app = rest[0]
        number = None
        if len(rest) > 1 and rest[1].strip().isdigit():
            number = int(rest[1])
        removed = store.remove(app, number)
        if not removed:
            return fail("There was no note like that for " + perapp.normalise(app) + ".")
        return ok("Removed " + str(removed) + " note"
                  + ("" if removed == 1 else "s") + " for " + perapp.normalise(app) + ".")

    if what in ("clear", "empty"):
        if not ctx.confirm("Forget every app note?"):
            return ok("Cancelled. Nothing was changed.")
        removed = store.clear()
        return ok("Forgot " + str(removed) + " app note" + ("" if removed == 1 else "s") + ".")

    return fail("I know appnote add, appnote list, appnote remove and appnote clear. "
                "For example: appnote add notepad sign with Best, Sam")
