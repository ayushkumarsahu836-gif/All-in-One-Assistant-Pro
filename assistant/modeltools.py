"""The small set of the assistant's own commands a model may run by itself.

A model never gets the machine. It gets these names, each of which is a command
the assistant already had, and each of which only reads something or adds
something the person asked for. Nothing here deletes, changes a setting, spends
money, or shuts anything down. Anything that needs a typed confirmation is not
in this list at all, so it cannot be reached from a model's answer.

The model asks for a name and its arguments; the assistant checks the name
against this list, runs that one command, and hands the words back to the
model. A name that is not here is refused, and the refusal is shown.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Tuple

#: tool name -> (the command it runs, its description for the model)
ALLOWED: Dict[str, Tuple[str, str]] = {
    "read_time": ("time", "Read the date and the time on this computer."),
    "read_battery": ("battery", "Read the battery level of this computer."),
    "read_disk": ("disk", "Read how much space is free on the disk that holds the person's files."),
    "add_note": ("note", "Save a short note for the person. Use note_add, never to delete."),
    "set_timer": ("timer", "Start a countdown timer that speaks when it ends."),
    "open_app": ("app", "Open a program by name, from the assistant's short list of known programs."),
    "open_folder": ("folder", "Open a folder by name."),
    "find_files": ("find", "Find files by part of their name."),
}

#: The tool names as the model sees them, with the arguments each takes.
SCHEMAS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "read_time",
            "description": ALLOWED["read_time"][1],
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_battery",
            "description": ALLOWED["read_battery"][1],
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_disk",
            "description": ALLOWED["read_disk"][1],
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_note",
            "description": ALLOWED["add_note"][1],
            "parameters": {
                "type": "object",
                "properties": {"text": {"type": "string", "description": "The note to save."}},
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_timer",
            "description": ALLOWED["set_timer"][1],
            "parameters": {
                "type": "object",
                "properties": {
                    "length": {"type": "string", "description": "How long, such as 10 or 1h30m or 90s."},
                    "label": {"type": "string", "description": "A short name for the timer."},
                },
                "required": ["length"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_app",
            "description": ALLOWED["open_app"][1],
            "parameters": {
                "type": "object",
                "properties": {"name": {"type": "string", "description": "The program's name, such as notepad."}},
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_folder",
            "description": ALLOWED["open_folder"][1],
            "parameters": {
                "type": "object",
                "properties": {"name": {"type": "string", "description": "The folder's name."}},
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_files",
            "description": ALLOWED["find_files"][1],
            "parameters": {
                "type": "object",
                "properties": {
                    "part": {"type": "string", "description": "Part of the file name to look for."},
                    "folder": {"type": "string", "description": "Where to look. Empty means the home folder."},
                },
                "required": ["part"],
            },
        },
    },
]

SYSTEM = (
    "You are the model behind a screen-reader-first Windows assistant. "
    "You may call the functions you are given when they would answer the "
    "question with a fact from this computer. You cannot run anything else, and "
    "you must not pretend you did. Answer in short, plain sentences. If a "
    "function returns an error, say what it said."
)


def command_for(name: str, arguments: Dict[str, Any]) -> Tuple[bool, List[str], str]:
    """Turn a model's request into a command line, or refuse it.

    Returns (allowed, arguments for the command, the tool name).
    """
    tool = (name or "").strip()
    if tool not in ALLOWED:
        return False, [], tool
    args = arguments if isinstance(arguments, dict) else {}
    if tool == "add_note":
        text = str(args.get("text") or "").strip()
        if not text:
            return False, [], tool
        return True, ["add", text], tool
    if tool == "set_timer":
        length = str(args.get("length") or "").strip()
        if not length:
            return False, [], tool
        label = str(args.get("label") or "").strip()
        return True, ([length, label] if label else [length]), tool
    if tool == "open_app":
        name = str(args.get("name") or "").strip()
        return (True, [name], tool) if name else (False, [], tool)
    if tool == "open_folder":
        name = str(args.get("name") or "").strip()
        return (True, [name], tool) if name else (False, [], tool)
    if tool == "find_files":
        part = str(args.get("part") or "").strip()
        folder = str(args.get("folder") or "").strip()
        if not part:
            return False, [], tool
        return True, ([part, folder] if folder else [part]), tool
    return True, [], tool


def describe() -> str:
    """One plain line per tool, for the person reading the help."""
    lines = ["The model may run these, and nothing else:"]
    for name, (command, text) in ALLOWED.items():
        lines.append("  " + name + " -> " + command + ": " + text)
    return "\n".join(lines)


#: The tools that only read, so a check can run them without changing anything.
READ_ONLY = ("read_time", "read_battery", "read_disk")


def self_check(run) -> List[Tuple[str, bool, str]]:
    """Run the read-only tools once each, so the list is proven and not just printed."""
    rows = []
    for tool in READ_ONLY:
        allowed, args, name = command_for(tool, {})
        if not allowed:
            rows.append((tool, False, "the assistant would not build the command"))
            continue
        try:
            worked, words = run(tool, {})
        except Exception as exc:  # a check must never take the assistant down
            rows.append((tool, False, str(exc)))
            continue
        rows.append((tool, bool(worked), words))
    return rows


def runner_for(dispatch: Callable[..., Any], context) -> Callable[[str, Dict[str, Any]], Tuple[bool, str]]:
    """A function that runs an allowed tool and returns (worked, words)."""

    def run(name: str, arguments: Dict[str, Any]) -> Tuple[bool, str]:
        allowed, args, tool = command_for(name, arguments)
        if not allowed:
            if (name or "").strip() in ALLOWED:
                # The tool exists, so saying it does not would send the model
                # looking for another one instead of filling in what it left out.
                return False, ("The assistant did not run " + tool + ": the request "
                               "was missing an argument it needs.")
            return False, "The assistant did not run " + (tool or "that") + ": it is not one of the commands a model may run."
        command = ALLOWED[tool][0]
        result = dispatch(command, args, context)
        return bool(result.ok), result.text or "Done."

    return run
