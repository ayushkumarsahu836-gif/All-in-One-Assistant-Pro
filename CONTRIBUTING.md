# Contributing to All-in-One Assistant Pro

Thank you for helping. This project is for people who use a screen reader and
a keyboard, so a few rules matter more here than in most projects.

## The five rules

1. Keyboard only. Nothing may need a mouse, a click, or seeing the screen.
   No colour-only messages, no icons that carry meaning on their own.
2. Say everything. Every answer is printed and spoken. If a command cannot do
   something, it says so in words. Silence is a bug.
3. Never fail silently. Raise an exception and let the command loop turn it
   into words, or return `fail("...")` yourself. Do not `pass` on an error.
4. Anything destructive is off by default and asks for a typed word. File
   deletion, power actions and typing into other windows all follow that
   pattern, and a new command that changes the computer must too.
5. No credentials, no personal data, no enrollment numbers, ever.

## Adding a command

A command is one function and one decorator. Nothing else has to change: the
help text, the category listing and the suggestions are built from the
registry.

```python
from ..registry import registry
from ..result import fail, ok


@registry.command(
    "greet",
    "Says hello to one person.",
    "greet <name>",
    category="general",
    aliases=("hello",),
    example="greet Sam",
)
def cmd_greet(ctx, args):
    if not args:
        return fail("Who should I greet? For example: greet Sam")
    return ok("Hello " + " ".join(args) + ".")
```

Put it in the module that fits: `assistant/commands/system.py` for machine
facts, `apps.py` for programs, and so on. A new module must be added to
`MODULES` in `assistant/commands/__init__.py`.

Rules for a new command:

- Return `ok(...)` or `fail(...)`. Return nothing and the user hears "Done.",
  which is rarely what you want.
- Check for what you need and explain the gap. Never assume a package, a
  Windows feature or a network connection is there.
- If it changes the computer, add a setting to `DEFAULTS` in
  `assistant/config.py` with `False`, check it first, and use
  `ctx.typed_confirm(...)` before acting.
- Add a test in `tests/test_commands.py`. The suite runs every command with no
  arguments and expects words back, so a crash is caught immediately.
- Run `python tools/make_command_list.py` and paste the new list into
  README.md and docs/COMMANDS.md.

## Running the tests

    python -m unittest discover -s tests -t . -v

They need no network, no Windows and no extra packages. Please keep them that
way: a test that needs a package should skip with a clear reason.

## Style

- Python 3.9 or newer, standard library first.
- One dependency only when it buys something real, and always with a message
  that says how to install it.
- Type hints on public functions, docstrings that say why rather than what.
- Short sentences in user-facing text. A voice reads them out loud, so avoid
  long clauses, symbols and abbreviations.

## Reporting a bug

Open an issue and include:

- the command you typed
- the words you heard or read back
- what you expected instead
- the output of the `version` command, which gives the Python version and the
  voice in use
- your Windows version, if the bug is Windows only

That is enough. You do not need to diagnose it.

## Sending a change

1. Fork the project and make a branch.
2. Keep the change small and about one thing.
3. Run the tests.
4. Describe what you changed and how you tested it. Say plainly if you could
   not test it on Windows.

By sending a change you agree it can be published under the MIT licence.
