"""Notes that stay on this computer."""
from __future__ import annotations

from ..registry import registry
from ..result import fail, ok


@registry.command(
    "note",
    "Adds a note, lists notes, shows or deletes one: note add milk",
    "note add <text> | note list | note show <n> | note delete <n> | note clear",
    category="notes",
    aliases=("notes", "yaad"),
    example="note add call the trainer on Monday",
)
def cmd_note(ctx, args):
    action = (args[0].lower() if args else "list").strip()
    rest = args[1:]

    if action in {"list", "all"}:
        notes = ctx.notes.all()
        if not notes:
            return ok("There are no notes yet. Add one with: note add your text")
        lines = ["You have " + str(len(notes)) + " note" + ("" if len(notes) == 1 else "s") + "."]
        for index, note in enumerate(notes, start=1):
            lines.append("  " + str(index) + ". " + note["text"] + " (" + note["created"] + ")")
        return ok("\n".join(lines))

    if action == "add":
        text = " ".join(rest).strip()
        if not text:
            return fail("What should the note say? For example: note add buy milk")
        try:
            note = ctx.notes.add(text)
        except (OSError, ValueError) as exc:
            return fail("The note could not be saved: " + str(exc))
        return ok("Saved note: " + note["text"])

    if action in {"show", "read"}:
        if not rest or not rest[0].isdigit():
            return fail("Which note? Type note list to see the numbers.")
        note = ctx.notes.get(int(rest[0]))
        if note is None:
            return fail("There is no note with that number.")
        return ok("Note " + rest[0] + ": " + note["text"] + " (" + note["created"] + ")")

    if action in {"delete", "remove"}:
        if not rest or not rest[0].isdigit():
            return fail("Which note? Type note list to see the numbers.")
        number = int(rest[0])
        note = ctx.notes.get(number)
        if note is None:
            return fail("There is no note with that number.")
        if not ctx.confirm('Delete the note "' + note["text"] + '"?'):
            return ok("Cancelled. The note is still there.")
        ctx.notes.delete(number)
        return ok("Note " + str(number) + " deleted.")

    if action == "clear":
        total = len(ctx.notes.all())
        if total == 0:
            return ok("There are no notes to clear.")
        if not ctx.confirm("Delete all " + str(total) + " notes?"):
            return ok("Cancelled. Nothing was deleted.")
        ctx.notes.clear()
        return ok("All notes deleted.")

    return fail("Use note add, note list, note show, note delete or note clear.")
