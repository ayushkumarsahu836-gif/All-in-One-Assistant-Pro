#!/usr/bin/env python3
"""Look for real problems in this project, and say what was found.

Run it before every release:

    python3 tools/audit.py

It checks, in this order:

1. every Python file compiles;
2. no file imports something it never uses;
3. the version in the code is the version the README and the CHANGELOG name;
4. the command count in the README and docs/COMMANDS.md matches the registry;
5. every shortcut points at a command that exists, and every shortcut has a
   typed command behind it;
6. every command has a summary and a usage line, so help can never be empty.

Exit code 0 means nothing was found. 1 means the findings printed above.
"""
from __future__ import annotations

import ast
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

FINDINGS = []


def finding(text: str) -> None:
    FINDINGS.append(text)


def python_files():
    return sorted(ROOT.joinpath("assistant").rglob("*.py")) + [ROOT / "main.py",
                                                              ROOT / "tools" / "audit.py"]


def check_compiles() -> None:
    for path in python_files():
        source = path.read_text(encoding="utf-8")
        try:
            compile(source, str(path), "exec")
        except SyntaxError as exc:
            finding("does not compile: " + str(path.relative_to(ROOT)) + ": " + str(exc))


def check_unused_imports() -> None:
    for path in python_files():
        source = path.read_text(encoding="utf-8")
        try:
            tree = ast.parse(source)
        except SyntaxError:
            continue
        imported = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported[(alias.asname or alias.name).split(".")[0]] = node.lineno
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    if alias.name != "*":
                        imported[alias.asname or alias.name] = node.lineno
        lines = source.splitlines()
        for name, line in imported.items():
            if name == "annotations":
                continue
            used = any(name in text and number != line
                       for number, text in enumerate(lines, start=1))
            if not used:
                finding("import never used: " + str(path.relative_to(ROOT))
                        + " line " + str(line) + ": " + name)


def check_version() -> None:
    from assistant import __version__

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    if "## " + __version__ not in changelog:
        finding("the CHANGELOG has no entry for " + __version__)
    if "**" + __version__ + "**" not in readme:
        finding("the README's what-changed list does not name " + __version__)


def check_command_count() -> None:
    from tests.helpers import SHIPPED_COMMANDS

    count = len(SHIPPED_COMMANDS)
    for name in ("README.md", "docs/COMMANDS.md"):
        text = (ROOT / name).read_text(encoding="utf-8")
        if "Total: " + str(count) + " commands." not in text:
            finding(name + " does not say Total: " + str(count) + " commands.")


def check_shortcuts() -> None:
    from assistant import shortcuts
    from assistant.commands import load_all
    from assistant.registry import registry

    load_all()
    names = {command.name for command in registry.all()}
    for command in registry.all():
        names |= set(command.aliases)
    for key, entry in shortcuts.KEYS.items():
        command = entry[0] if isinstance(entry, tuple) else entry
        if not command:
            finding("shortcut " + key + " has no command")
        elif command not in names:
            finding("shortcut " + key + " points at a command that does not exist: " + str(command))


def check_help_text() -> None:
    from assistant.commands import load_all
    from assistant.registry import registry

    load_all()
    for command in registry.all():
        if not command.summary.strip():
            finding("command " + command.name + " has no summary")
        if not command.usage.strip():
            finding("command " + command.name + " has no usage line")


def check_no_stray_processes() -> None:
    """Every child process goes through assistant/proc.py, which hides the window."""
    for path in sorted((ROOT / "assistant").rglob("*.py")):
        if path.name == "proc.py":
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if line.strip().startswith("#"):
                continue
            for pattern in ("subprocess.run(", "subprocess.Popen(", "os.system(", "shell=True"):
                if pattern in line:
                    finding("starts a process outside assistant/proc.py: "
                            + str(path.relative_to(ROOT)) + ":" + str(number))


def main() -> int:
    check_compiles()
    check_unused_imports()
    check_version()
    check_command_count()
    check_shortcuts()
    check_help_text()
    check_no_stray_processes()
    if FINDINGS:
        print("Found " + str(len(FINDINGS)) + " thing(s):")
        for item in FINDINGS:
            print("  - " + item)
        return 1
    print("Nothing found: it compiles, the version, the command count and the shortcuts agree.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
