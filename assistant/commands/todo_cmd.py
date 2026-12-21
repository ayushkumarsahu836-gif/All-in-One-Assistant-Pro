"""A to-do list that stays on this computer."""
from __future__ import annotations

from ..registry import registry
from ..result import fail, ok


@registry.command(
    "todo",
    "Adds to your to-do list, lists it, or marks one done: todo add call the trainer",
    "todo add <task> | todo list | todo done <n> | todo clear",
    category="notes",
    aliases=("task", "tasks", "kaam"),
    example="todo add pay the electricity bill",
)
def cmd_todo(ctx, args):
    action = (args[0].lower() if args else "list").strip()
    rest = args[1:]

    if action in {"list", "all", ""}:
        items = ctx.todos.all()
        if not items:
            return ok("Your to-do list is empty. Add one with: todo add your task")
        lines = ["You have " + str(len(items)) + " thing" + ("" if len(items) == 1 else "s") + " to do."]
        for index, item in enumerate(items, start=1):
            lines.append("  " + str(index) + ". " + item["text"] + " (" + item["created"] + ")")
        return ok("\n".join(lines))

    if action == "add":
        text = " ".join(rest).strip()
        if not text:
            return fail("What should be on the list? For example: todo add pay the bill")
        try:
            item = ctx.todos.add(text)
        except (OSError, ValueError) as exc:
            return fail("That could not be saved: " + str(exc))
        return ok("Added to the list: " + item["text"])

    if action in {"done", "finish", "finished", "complete"}:
        if not rest or not rest[0].isdigit():
            return fail("Which one is done? Type todo list to see the numbers.")
        number = int(rest[0])
        item = ctx.todos.get(number)
        if item is None:
            return fail("There is nothing with that number on the list.")
        ctx.todos.delete(number)
        return ok("Done: " + item["text"] + ". It is off the list.")

    if action in {"clear", "empty"}:
        total = len(ctx.todos.all())
        if total == 0:
            return ok("The to-do list is already empty.")
        if not ctx.confirm("Remove all " + str(total) + " things from the to-do list?"):
            return ok("Cancelled. The list is unchanged.")
        ctx.todos.clear()
        return ok("The to-do list is empty.")

    return fail("Use todo add, todo list, todo done, or todo clear.")
