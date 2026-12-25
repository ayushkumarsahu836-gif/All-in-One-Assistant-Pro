#!/usr/bin/env python3
"""Write MANIFEST.md: every file, what it is for, its size and line count.

    python tools/make_manifest.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {"__pycache__", ".git", "dist", "build", ".venv", "venv"}

PURPOSES = {
    "main.py": "The start button. `python main.py` opens the prompt; `python main.py battery` runs one command and exits.",
    "README.md": "What the project is, how to install it, how to run it, every command, and what is not tested yet.",
    "LICENSE": "The MIT licence, which lets anyone use, change and share the code.",
    "CONTRIBUTING.md": "The rules for changes, and how to add a command.",
    "CHANGELOG.md": "What changed in each version.",
    "MANIFEST.md": "This file list.",
    "requirements.txt": "Says that no package is required, and lists the optional ones.",
    ".gitignore": "Files Git must never upload: caches, build output, and the settings the assistant writes.",
    "build_exe.bat": "Builds All-in-One-Assistant-Pro.exe with PyInstaller on Windows.",
    "run.bat": "Starts the assistant on Windows without typing the python command.",
    "run_tests.bat": "Runs the automated tests on Windows.",
    "assistant/__init__.py": "The package, and the version number.",
    "assistant/cli.py": "The prompt, the command loop, the error handling and the one-command mode.",
    "assistant/context.py": "The object every command receives: settings, voice, notes, timers, input and output.",
    "assistant/registry.py": "The command registry and the line parser.",
    "assistant/result.py": "What a command hands back: text, spoken text, and whether it worked.",
    "assistant/config.py": "Settings, their safe defaults, validation, and the JSON file they live in.",
    "assistant/speech.py": "The voice, its queue, and the fallbacks when no voice exists.",
    "assistant/winutil.py": "Safe wrappers around Windows: PowerShell, opening files, starting programs, the local address.",
    "assistant/notes.py": "Notes stored in one JSON file.",
    "assistant/timers.py": "Countdown timers and the words used to describe a duration.",
    "assistant/safety.py": "The yes or no question, and the typed confirmation word.",
    "assistant/gate.py": "Allow, ask or deny before a command runs: the dangerous commands, and the controls that ask first.",
    "assistant/interrupt.py": "Escape twice to stop, real input pausing the plan, and one assistant acting at a time.",
    "assistant/perapp.py": "Instructions for one app only, kept in one JSON file and unable to change the safety rules.",
    "assistant/commands/appnote_cmd.py": "The appnote commands: add, list, remove and clear notes for one app.",
    "tests/test_gate.py": "Tests for the safety gate, through the command loop.",
    "tests/test_interrupt.py": "Tests for the stop, the pause and the acting lock.",
    "tests/test_perapp.py": "Tests for the app notes, including that they cannot turn off a question.",
    "tests/test_instant.py": "Tests for the instant commands that need no model.",
    "tests/test_voice_stop.py": "Tests that stopping the voice really stops it, including a child process.",
    "tests/test_dictation.py": "Tests for one dictation: voice off, microphone heard, microphone closed.",
    "tests/test_old_defects.py": "Tests for File Explorer by name, the weather words, and retired model names.",
    "assistant/commands/__init__.py": "The list of command modules that get loaded.",
    "assistant/commands/core.py": "Help, version, settings, the voice switch, exit, and the not-yet notes.",
    "assistant/commands/apps.py": "Opening programs, folders and web addresses.",
    "assistant/commands/web.py": "Web search.",
    "assistant/commands/system.py": "Time, battery, disk space, network address, volume, and the guarded power commands.",
    "assistant/commands/timers_cmd.py": "The timer commands.",
    "assistant/commands/notes_cmd.py": "The note commands.",
    "assistant/commands/files_cmd.py": "Listing folders, finding files, and careful deletion.",
    "assistant/commands/text_cmd.py": "Speaking typed words, and typing into other windows.",
    "tests/__init__.py": "Marks the tests folder as a package.",
    "tests/helpers.py": "Shared test tools: a recording voice and scripted keyboard input.",
    "tests/test_registry.py": "Tests for the registry and the line parser.",
    "tests/test_config.py": "Tests for settings and notes.",
    "tests/test_speech.py": "Tests for the voice queue and its fallbacks.",
    "tests/test_timers.py": "Tests for timers and duration wording.",
    "tests/test_commands.py": "Runs every command, and checks every safety gate.",
    "tests/test_cli.py": "Tests for the command loop and the one-command mode.",
    "tools/make_command_list.py": "Rebuilds the command list in README.md and docs/COMMANDS.md from the code.",
    "tools/make_manifest.py": "Rebuilds this file.",
    "docs/COMMANDS.md": "Every command with its usage line, generated from the code.",
    "docs/TESTING.md": "What has been tested, what has not, and how to check the Windows parts.",
    "docs/PUSH-TO-GITHUB.md": "How to publish the project on GitHub, with the keyboard.",
    "docs/INSTALLER.md": "How the Windows installer is built, and the one manual step.",
    "assistant/nlu.py": "Understanding ordinary sentences and turning them into commands.",
    "assistant/updates.py": "Reading the project's releases and comparing versions.",
    "assistant/commands/menu_cmd.py": "The settings screen, and the list of voices.",
    "installer/All-in-One-Assistant-Pro.iss": "The Inno Setup script that builds the Windows installer.",
    ".github/workflows/build-installer.yml": "Builds the exe and the installer on Windows, and attaches it to a release.",
    "tests/test_nlu.py": "Tests for the sentence layer.",
    "tests/test_menu.py": "Tests for the settings screen and the voice list.",
    "tests/test_updates.py": "Tests for the update check, with no network.",
    "assistant/commands/doctor_cmd.py": "The self-check: what works on this machine, and what to install.",
    "tests/test_doctor.py": "Tests for the self-check.",
    "tests/test_repeat.py": "Tests for repeating the last answer, and for the sentence list.",
    "tests/test_timer_restore.py": "Tests for timers that survive a restart.",
    "assistant/ai.py": "Talking to a language model that runs on this computer.",
    "assistant/commands/ai_cmd.py": "The ask and models commands.",
    "assistant/commands/todo_cmd.py": "The to-do list.",
    "assistant/commands/tools_cmd.py": "Counting, arithmetic, folders, processes and the network.",
    "tests/test_ai.py": "Tests for the local AI layer, against a server of their own.",
    "tests/test_tools.py": "Tests for the everyday tools and the to-do list.",
}


def count_lines(path: Path) -> int:
    try:
        with path.open("rb") as stream:
            return sum(1 for _line in stream)
    except OSError:
        return 0


def main() -> int:
    groups = {}
    for directory, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for filename in sorted(filenames):
            if filename.endswith(".pyc"):
                continue
            full = Path(directory) / filename
            relative = full.relative_to(ROOT).as_posix()
            top = relative.split("/")[0] if "/" in relative else "."
            groups.setdefault(top, []).append(relative)

    lines = ["# File manifest", ""]
    lines.append("Every file in the project, what it is for, and its size.")
    lines.append("Regenerate this list with `python tools/make_manifest.py`.")
    lines.append("")

    total_files = 0
    total_lines = 0
    for top in sorted(groups, key=lambda name: (name != ".", name)):
        heading = "Top level" if top == "." else top + "/"
        lines.append("## " + heading)
        lines.append("")
        for relative in sorted(groups[top]):
            full = ROOT / relative
            size = full.stat().st_size
            line_count = count_lines(full)
            total_files += 1
            total_lines += line_count
            purpose = PURPOSES.get(relative, "")
            entry = "- " + relative + " (" + str(line_count) + " lines, " + str(size) + " bytes)"
            if purpose:
                entry += ": " + purpose
            lines.append(entry)
        lines.append("")

    lines.append("Total: " + str(total_files) + " files, " + str(total_lines) + " lines.")
    lines.append("")
    (ROOT / "MANIFEST.md").write_text("\n".join(lines), encoding="utf-8")
    print("MANIFEST.md written: " + str(total_files) + " files, " + str(total_lines) + " lines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
