#!/usr/bin/env python3
"""Print the command list as Markdown, straight from the registry.

Run it after adding or changing a command, then paste the output into
README.md where the command list belongs, and into docs/COMMANDS.md.

    python tools/make_command_list.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from assistant.commands import load_all  # noqa: E402
from assistant.registry import registry  # noqa: E402


def main() -> int:
    load_all()
    lines = []
    for category, commands in registry.by_category().items():
        lines.append("### " + category.capitalize())
        lines.append("")
        for command in commands:
            lines.append("- `" + command.usage + "`")
            lines.append("  " + command.summary)
            if command.aliases:
                lines.append("  Also: " + ", ".join("`" + alias + "`" for alias in command.aliases))
            lines.append("")
    print("\n".join(lines).rstrip())
    print("")
    print("Total: " + str(len(registry)) + " commands.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
