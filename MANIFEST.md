# File manifest

Every file in the project, what it is for, and its size.
Regenerate this list with `python tools/make_manifest.py`.

## Top level

- .gitignore (22 lines, 236 bytes): Files Git must never upload: caches, build output, and the settings the assistant writes.
- All-in-One-Assistant-Pro.spec (42 lines, 811 bytes)
- CHANGELOG.md (1330 lines, 62728 bytes): What changed in each version.
- CONTRIBUTING.md (99 lines, 3578 bytes): The rules for changes, and how to add a command.
- LICENSE (21 lines, 1073 bytes): The MIT licence, which lets anyone use, change and share the code.
- MANIFEST.md (137 lines, 8995 bytes): This file list.
- PRIVACY.md (78 lines, 3470 bytes)
- README.md (2496 lines, 104692 bytes): What the project is, how to install it, how to run it, every command, and what is not tested yet.
- ROADMAP.md (119 lines, 6963 bytes)
- SECURITY.md (45 lines, 1911 bytes)
- build_exe.bat (53 lines, 1300 bytes): Builds All-in-One-Assistant-Pro.exe with PyInstaller on Windows.
- main.py (55 lines, 1512 bytes): The start button. `python main.py` opens the prompt; `python main.py battery` runs one command and exits.
- requirements.txt (17 lines, 820 bytes): Says that no package is required, and lists the optional ones.
- run.bat (20 lines, 438 bytes): Starts the assistant on Windows without typing the python command.
- run_tests.bat (20 lines, 405 bytes): Runs the automated tests on Windows.

## .github/

- .github/ISSUE_TEMPLATE/bug_report.md (30 lines, 738 bytes)
- .github/ISSUE_TEMPLATE/feature_request.md (18 lines, 458 bytes)
- .github/pull_request_template.md (14 lines, 404 bytes)
- .github/workflows/build-installer.yml (310 lines, 12086 bytes): Builds the exe and the installer on Windows, and attaches it to a release.

## assistant/

- assistant/__init__.py (9 lines, 279 bytes): The package, and the version number.
- assistant/ai.py (508 lines, 20325 bytes): Talking to a language model that runs on this computer.
- assistant/catalog.py (775 lines, 43321 bytes)
- assistant/cli.py (374 lines, 13864 bytes): The prompt, the command loop, the error handling and the one-command mode.
- assistant/commands/__init__.py (42 lines, 861 bytes): The list of command modules that get loaded.
- assistant/commands/ai_cmd.py (757 lines, 32771 bytes): The ask and models commands.
- assistant/commands/apps.py (110 lines, 3560 bytes): Opening programs, folders and web addresses.
- assistant/commands/core.py (575 lines, 22062 bytes): Help, version, settings, the voice switch, exit, and the not-yet notes.
- assistant/commands/doctor_cmd.py (159 lines, 5921 bytes): The self-check: what works on this machine, and what to install.
- assistant/commands/files_cmd.py (152 lines, 5472 bytes): Listing folders, finding files, and careful deletion.
- assistant/commands/install_cmd.py (239 lines, 9092 bytes)
- assistant/commands/menu_cmd.py (475 lines, 18798 bytes): The settings screen, and the list of voices.
- assistant/commands/notes_cmd.py (68 lines, 2696 bytes): The note commands.
- assistant/commands/openclo_cmd.py (201 lines, 9990 bytes)
- assistant/commands/report_cmd.py (106 lines, 3808 bytes)
- assistant/commands/skills_cmd.py (145 lines, 5620 bytes)
- assistant/commands/system.py (227 lines, 7265 bytes): Time, battery, disk space, network address, volume, and the guarded power commands.
- assistant/commands/text_cmd.py (53 lines, 1776 bytes): Speaking typed words, and typing into other windows.
- assistant/commands/timers_cmd.py (89 lines, 2646 bytes): The timer commands.
- assistant/commands/todo_cmd.py (58 lines, 2311 bytes): The to-do list.
- assistant/commands/tools_cmd.py (401 lines, 13283 bytes): Counting, arithmetic, folders, processes and the network.
- assistant/commands/voiceaccess_cmd.py (271 lines, 8724 bytes)
- assistant/commands/web.py (31 lines, 922 bytes): Web search.
- assistant/config.py (163 lines, 5275 bytes): Settings, their safe defaults, validation, and the JSON file they live in.
- assistant/context.py (56 lines, 1728 bytes): The object every command receives: settings, voice, notes, timers, input and output.
- assistant/documents.py (110 lines, 4869 bytes)
- assistant/hearing.py (763 lines, 29632 bytes)
- assistant/listening.py (96 lines, 3705 bytes)
- assistant/modeltools.py (207 lines, 8019 bytes)
- assistant/nlu.py (315 lines, 13713 bytes): Understanding ordinary sentences and turning them into commands.
- assistant/notes.py (76 lines, 2384 bytes): Notes stored in one JSON file.
- assistant/openclo.py (437 lines, 17999 bytes)
- assistant/proc.py (123 lines, 4388 bytes)
- assistant/registry.py (150 lines, 4768 bytes): The command registry and the line parser.
- assistant/result.py (33 lines, 943 bytes): What a command hands back: text, spoken text, and whether it worked.
- assistant/roles.py (126 lines, 4924 bytes)
- assistant/safety.py (16 lines, 688 bytes): The yes or no question, and the typed confirmation word.
- assistant/shortcuts.py (225 lines, 7990 bytes)
- assistant/skills.py (243 lines, 8817 bytes)
- assistant/speech.py (1116 lines, 41591 bytes): The voice, its queue, and the fallbacks when no voice exists.
- assistant/timers.py (195 lines, 6850 bytes): Countdown timers and the words used to describe a duration.
- assistant/uia.py (459 lines, 18260 bytes)
- assistant/updates.py (252 lines, 9167 bytes): Reading the project's releases and comparing versions.
- assistant/voiceaccess.py (253 lines, 11136 bytes)
- assistant/whatsnew.py (132 lines, 4652 bytes)
- assistant/window.py (1212 lines, 57144 bytes)
- assistant/winutil.py (171 lines, 6463 bytes): Safe wrappers around Windows: PowerShell, opening files, starting programs, the local address.

## docs/

- docs/API-SETUP.md (157 lines, 7625 bytes)
- docs/COMMANDS.md (1003 lines, 25650 bytes): Every command with its usage line, generated from the code.
- docs/INSTALLER.md (117 lines, 5167 bytes): How the Windows installer is built, and the one manual step.
- docs/PUSH-TO-GITHUB.md (96 lines, 3553 bytes): How to publish the project on GitHub, with the keyboard.
- docs/README.md (35 lines, 1590 bytes)
- docs/TESTING.md (258 lines, 16095 bytes): What has been tested, what has not, and how to check the Windows parts.
- docs/google78d04e375c9e4507.html (1 lines, 54 bytes)
- docs/index.html (61 lines, 4360 bytes)
- docs/social-preview.png (149 lines, 42596 bytes)

## installer/

- installer/All-in-One-Assistant-Pro.iss (118 lines, 5350 bytes): The Inno Setup script that builds the Windows installer.

## tests/

- tests/__init__.py (1 lines, 49 bytes): Marks the tests folder as a package.
- tests/helpers.py (79 lines, 2562 bytes): Shared test tools: a recording voice and scripted keyboard input.
- tests/test_ai.py (1224 lines, 54120 bytes): Tests for the local AI layer, against a server of their own.
- tests/test_cli.py (160 lines, 6218 bytes): Tests for the command loop and the one-command mode.
- tests/test_commands.py (497 lines, 22662 bytes): Runs every command, and checks every safety gate.
- tests/test_config.py (141 lines, 5506 bytes): Tests for settings and notes.
- tests/test_docs.py (132 lines, 5628 bytes)
- tests/test_doctor.py (97 lines, 3969 bytes): Tests for the self-check.
- tests/test_hearing.py (197 lines, 8757 bytes)
- tests/test_install.py (178 lines, 7657 bytes)
- tests/test_menu.py (286 lines, 14320 bytes): Tests for the settings screen and the voice list.
- tests/test_nlu.py (211 lines, 8962 bytes): Tests for the sentence layer.
- tests/test_openclo.py (373 lines, 18102 bytes)
- tests/test_proc.py (68 lines, 3125 bytes)
- tests/test_registry.py (85 lines, 3521 bytes): Tests for the registry and the line parser.
- tests/test_repeat.py (74 lines, 3047 bytes): Tests for repeating the last answer, and for the sentence list.
- tests/test_report.py (90 lines, 3962 bytes)
- tests/test_roles.py (265 lines, 11922 bytes)
- tests/test_setup.py (148 lines, 6995 bytes)
- tests/test_shortcuts.py (196 lines, 8213 bytes)
- tests/test_skills.py (344 lines, 15656 bytes)
- tests/test_speech.py (221 lines, 7754 bytes): Tests for the voice queue and its fallbacks.
- tests/test_timer_restore.py (108 lines, 4352 bytes): Tests for timers that survive a restart.
- tests/test_timers.py (96 lines, 3060 bytes): Tests for timers and duration wording.
- tests/test_tools.py (243 lines, 10283 bytes): Tests for the everyday tools and the to-do list.
- tests/test_updates.py (292 lines, 12274 bytes): Tests for the update check, with no network.
- tests/test_voice_engines.py (250 lines, 10043 bytes)
- tests/test_voiceaccess.py (188 lines, 8569 bytes)
- tests/test_window.py (565 lines, 26635 bytes)
- tests/test_workflow.py (154 lines, 6912 bytes)

## tools/

- tools/audit.py (160 lines, 5521 bytes)
- tools/make_command_list.py (39 lines, 1179 bytes): Rebuilds the command list in README.md and docs/COMMANDS.md from the code.
- tools/make_documents.py (47 lines, 1277 bytes)
- tools/make_manifest.py (134 lines, 7682 bytes): Rebuilds this file.

Total: 110 files, 27018 lines.
