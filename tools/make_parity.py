#!/usr/bin/env python3
"""Write docs/FEATURE-PARITY.md: the list every platform's app must match.

Windows is the reference. This file is generated from the command registry and
the capability table, so it cannot drift from what the Windows app can do:

    python3 tools/make_parity.py

Run it before a release, the same way make_manifest.py is run.
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from assistant import __version__, catalog  # noqa: E402
from assistant.commands import load_all  # noqa: E402
from assistant.registry import registry  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "FEATURE-PARITY.md"


def build() -> str:
    load_all()
    commands = sorted(registry.all(), key=lambda c: (c.category, c.name))
    lines = [
        "# Feature parity list",
        "",
        "Every option and feature in this app must exist in the app on every",
        "operating system: Windows, macOS, Linux and Android. Only the",
        "architecture, the structure and the code differ; what a person can do",
        "must not. This file is that list, generated from the Windows app at",
        "version " + __version__ + " by `tools/make_parity.py`, so it is never a",
        "description of an older build.",
        "",
        "A platform app is at parity when every command below exists there with",
        "the same meaning, and every capability below behaves the same way. The",
        "words may be adapted to the platform; the outcomes may not.",
        "",
        "## Commands (" + str(len(commands)) + ")",
        "",
    ]
    category = ""
    for command in commands:
        if command.category != category:
            category = command.category
            lines.append("### " + category)
            lines.append("")
        lines.append("- `" + command.usage + "` - " + command.summary)
        if command.aliases:
            lines.append("  Aliases: " + ", ".join(command.aliases) + ".")
        if command.example:
            lines.append("  Example: `" + command.example + "`.")
    lines.extend(["", "## Capabilities", ""])
    for name, text, acts in catalog.CAPABILITIES:
        lines.append("- **" + name + "**: " + text
                     + (" It acts, so it needs permission." if acts
                        else " It only reads or adds, and says what it did."))
    lines.extend([
        "",
        "## Behaviour every platform must match",
        "",
        "- A model is reached two ways where both exist: downloaded and run on the",
        "  device, or asked over an API. `models` states both, or says which one is",
        "  missing, and `use download` / `use api` pick the route on purpose.",
        "- A downloaded model that will not run is not a dead end: the app says it",
        "  cannot run here, names the same model over the API, and moves there when",
        "  a key is set.",
        "- Every listed model is either wired and tried, or described plainly as",
        "  what it is; a model is never called working because it is listed.",
        "- Answers are spoken, in the person's language, and every screen is",
        "  reachable with a screen reader and the keyboard alone.",
        "- Settings live in one place, are readable one by one, and every change is",
        "  confirmed out loud.",
        "- Updates are checked in the app and installed from the app.",
        "- On the phone, the Chatterbox API voice speaks if it is chosen in"
        " Settings and a fal.ai key is set; the downloaded Chatterbox cannot run"
        " on a phone, and says so.",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    text = build()
    OUT.write_text(text, encoding="utf-8")
    print("Wrote " + str(OUT) + " (" + str(len(text.splitlines())) + " lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
