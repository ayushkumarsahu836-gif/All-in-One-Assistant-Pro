# File manifest

Every file in the project, what it is for, and its size.
Regenerate this list with `python tools/make_manifest.py`.

## Top level

- .gitignore (22 lines, 236 bytes): Files Git must never upload: caches, build output, and the settings the assistant writes.
- CHANGELOG.md (36 lines, 1565 bytes): What changed in each version.
- CONTRIBUTING.md (99 lines, 3578 bytes): The rules for changes, and how to add a command.
- LICENSE (21 lines, 1073 bytes): The MIT licence, which lets anyone use, change and share the code.
- MANIFEST.md (65 lines, 4693 bytes): This file list.
- README.md (412 lines, 12434 bytes): What the project is, how to install it, how to run it, every command, and what is not tested yet.
- build_exe.bat (53 lines, 1322 bytes): Builds All-in-One-Assistant-Pro.exe with PyInstaller on Windows.
- main.py (14 lines, 305 bytes): The start button. `python main.py` opens the prompt; `python main.py battery` runs one command and exits.
- requirements.txt (14 lines, 725 bytes): Says that no package is required, and lists the optional ones.
- run.bat (20 lines, 438 bytes): Starts the assistant on Windows without typing the python command.
- run_tests.bat (20 lines, 405 bytes): Runs the automated tests on Windows.

## assistant/

- assistant/__init__.py (9 lines, 279 bytes): The package, and the version number.
- assistant/cli.py (198 lines, 6813 bytes): The prompt, the command loop, the error handling and the one-command mode.
- assistant/commands/__init__.py (32 lines, 683 bytes): The list of command modules that get loaded.
- assistant/commands/apps.py (110 lines, 3560 bytes): Opening programs, folders and web addresses.
- assistant/commands/core.py (202 lines, 7297 bytes): Help, version, settings, the voice switch, exit, and the not-yet notes.
- assistant/commands/files_cmd.py (152 lines, 5472 bytes): Listing folders, finding files, and careful deletion.
- assistant/commands/notes_cmd.py (68 lines, 2696 bytes): The note commands.
- assistant/commands/system.py (207 lines, 6857 bytes): Time, battery, disk space, network address, volume, and the guarded power commands.
- assistant/commands/text_cmd.py (53 lines, 1776 bytes): Speaking typed words, and typing into other windows.
- assistant/commands/timers_cmd.py (89 lines, 2646 bytes): The timer commands.
- assistant/commands/web.py (29 lines, 847 bytes): Web search.
- assistant/config.py (118 lines, 3907 bytes): Settings, their safe defaults, validation, and the JSON file they live in.
- assistant/context.py (44 lines, 1156 bytes): The object every command receives: settings, voice, notes, timers, input and output.
- assistant/notes.py (76 lines, 2384 bytes): Notes stored in one JSON file.
- assistant/registry.py (139 lines, 4356 bytes): The command registry and the line parser.
- assistant/result.py (31 lines, 850 bytes): What a command hands back: text, spoken text, and whether it worked.
- assistant/safety.py (16 lines, 688 bytes): The yes or no question, and the typed confirmation word.
- assistant/speech.py (210 lines, 6285 bytes): The voice, its queue, and the fallbacks when no voice exists.
- assistant/timers.py (99 lines, 3101 bytes): Countdown timers and the words used to describe a duration.
- assistant/winutil.py (146 lines, 5273 bytes): Safe wrappers around Windows: PowerShell, opening files, starting programs, the local address.

## docs/

- docs/COMMANDS.md (159 lines, 3113 bytes): Every command with its usage line, generated from the code.
- docs/PUSH-TO-GITHUB.md (96 lines, 3553 bytes): How to publish the project on GitHub, with the keyboard.
- docs/TESTING.md (83 lines, 3700 bytes): What has been tested, what has not, and how to check the Windows parts.

## tests/

- tests/__init__.py (1 lines, 49 bytes): Marks the tests folder as a package.
- tests/helpers.py (54 lines, 1691 bytes): Shared test tools: a recording voice and scripted keyboard input.
- tests/test_cli.py (160 lines, 6218 bytes): Tests for the command loop and the one-command mode.
- tests/test_commands.py (378 lines, 17113 bytes): Runs every command, and checks every safety gate.
- tests/test_config.py (141 lines, 5506 bytes): Tests for settings and notes.
- tests/test_registry.py (85 lines, 3521 bytes): Tests for the registry and the line parser.
- tests/test_speech.py (78 lines, 2385 bytes): Tests for the voice queue and its fallbacks.
- tests/test_timers.py (96 lines, 3060 bytes): Tests for timers and duration wording.

## tools/

- tools/make_command_list.py (39 lines, 1179 bytes): Rebuilds the command list in README.md and docs/COMMANDS.md from the code.
- tools/make_manifest.py (115 lines, 6073 bytes): Rebuilds this file.

Total: 44 files, 4289 lines.
