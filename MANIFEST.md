# File manifest

Every file in the project, what it is for, and its size.
Regenerate this list with `python tools/make_manifest.py`.

## Top level

- .gitignore (22 lines, 236 bytes): Files Git must never upload: caches, build output, and the settings the assistant writes.
- CHANGELOG.md (1613 lines, 76002 bytes): What changed in each version.
- CONTRIBUTING.md (99 lines, 3578 bytes): The rules for changes, and how to add a command.
- LICENSE (21 lines, 1073 bytes): The MIT licence, which lets anyone use, change and share the code.
- MANIFEST.md (227 lines, 15448 bytes): This file list.
- PRIVACY.md (78 lines, 3470 bytes)
- README.md (2602 lines, 110614 bytes): What the project is, how to install it, how to run it, every command, and what is not tested yet.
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
- .github/workflows/build-installer.yml (357 lines, 14307 bytes): Builds the exe and the installer on Windows, and attaches it to a release.

## android/

- android/.gitignore (6 lines, 140 bytes)
- android/.gradle/8.11.1/checksums/checksums.lock (1 lines, 17 bytes)
- android/.gradle/8.11.1/executionHistory/executionHistory.bin (520 lines, 1992804 bytes)
- android/.gradle/8.11.1/executionHistory/executionHistory.lock (1 lines, 17 bytes)
- android/.gradle/8.11.1/expanded/expanded.lock (1 lines, 17 bytes)
- android/.gradle/8.11.1/fileChanges/last-build.bin (1 lines, 1 bytes)
- android/.gradle/8.11.1/fileHashes/fileHashes.bin (205 lines, 156333 bytes)
- android/.gradle/8.11.1/fileHashes/fileHashes.lock (1 lines, 17 bytes)
- android/.gradle/8.11.1/fileHashes/resourceHashesCache.bin (2 lines, 18769 bytes)
- android/.gradle/8.11.1/gc.properties (0 lines, 0 bytes)
- android/.gradle/buildOutputCleanup/buildOutputCleanup.lock (1 lines, 17 bytes)
- android/.gradle/buildOutputCleanup/cache.properties (2 lines, 52 bytes)
- android/.gradle/buildOutputCleanup/outputFiles.bin (12 lines, 22853 bytes)
- android/.gradle/vcs-1/gc.properties (0 lines, 0 bytes)
- android/app/build.gradle.kts (105 lines, 3191 bytes)
- android/app/src/main/AndroidManifest.xml (39 lines, 1443 bytes)
- android/app/src/main/java/org/blindteck/allinone/AioApp.kt (14 lines, 364 bytes)
- android/app/src/main/java/org/blindteck/allinone/Engine.kt (208 lines, 7511 bytes)
- android/app/src/main/java/org/blindteck/allinone/MainActivity.kt (24 lines, 582 bytes)
- android/app/src/main/java/org/blindteck/allinone/Talk.kt (32 lines, 835 bytes)
- android/app/src/main/java/org/blindteck/allinone/ui/App.kt (499 lines, 20124 bytes)
- android/app/src/main/java/org/blindteck/allinone/ui/Theme.kt (52 lines, 1871 bytes)
- android/app/src/main/python/androidbridge.py (271 lines, 11418 bytes)
- android/app/src/main/python/assistant/__init__.py (9 lines, 279 bytes)
- android/app/src/main/python/assistant/ai.py (537 lines, 21730 bytes)
- android/app/src/main/python/assistant/catalog.py (946 lines, 52530 bytes)
- android/app/src/main/python/assistant/cli.py (396 lines, 14720 bytes)
- android/app/src/main/python/assistant/commands/__init__.py (42 lines, 861 bytes)
- android/app/src/main/python/assistant/commands/ai_cmd.py (819 lines, 36472 bytes)
- android/app/src/main/python/assistant/commands/apps.py (110 lines, 3560 bytes)
- android/app/src/main/python/assistant/commands/core.py (585 lines, 22663 bytes)
- android/app/src/main/python/assistant/commands/doctor_cmd.py (168 lines, 6284 bytes)
- android/app/src/main/python/assistant/commands/files_cmd.py (152 lines, 5472 bytes)
- android/app/src/main/python/assistant/commands/install_cmd.py (239 lines, 9092 bytes)
- android/app/src/main/python/assistant/commands/menu_cmd.py (481 lines, 19157 bytes)
- android/app/src/main/python/assistant/commands/notes_cmd.py (68 lines, 2696 bytes)
- android/app/src/main/python/assistant/commands/openclo_cmd.py (201 lines, 9990 bytes)
- android/app/src/main/python/assistant/commands/report_cmd.py (106 lines, 3808 bytes)
- android/app/src/main/python/assistant/commands/skills_cmd.py (145 lines, 5620 bytes)
- android/app/src/main/python/assistant/commands/system.py (227 lines, 7265 bytes)
- android/app/src/main/python/assistant/commands/text_cmd.py (53 lines, 1776 bytes)
- android/app/src/main/python/assistant/commands/timers_cmd.py (121 lines, 3780 bytes)
- android/app/src/main/python/assistant/commands/todo_cmd.py (58 lines, 2311 bytes)
- android/app/src/main/python/assistant/commands/tools_cmd.py (401 lines, 13283 bytes)
- android/app/src/main/python/assistant/commands/voiceaccess_cmd.py (271 lines, 8724 bytes)
- android/app/src/main/python/assistant/commands/web.py (31 lines, 922 bytes)
- android/app/src/main/python/assistant/config.py (163 lines, 5275 bytes)
- android/app/src/main/python/assistant/context.py (56 lines, 1728 bytes)
- android/app/src/main/python/assistant/documents.py (110 lines, 4869 bytes)
- android/app/src/main/python/assistant/hearing.py (763 lines, 29632 bytes)
- android/app/src/main/python/assistant/listening.py (108 lines, 4135 bytes)
- android/app/src/main/python/assistant/modeltools.py (212 lines, 8381 bytes)
- android/app/src/main/python/assistant/nlu.py (315 lines, 13713 bytes)
- android/app/src/main/python/assistant/notes.py (76 lines, 2384 bytes)
- android/app/src/main/python/assistant/openclo.py (437 lines, 17999 bytes)
- android/app/src/main/python/assistant/proc.py (123 lines, 4388 bytes)
- android/app/src/main/python/assistant/registry.py (150 lines, 4768 bytes)
- android/app/src/main/python/assistant/result.py (33 lines, 943 bytes)
- android/app/src/main/python/assistant/roles.py (126 lines, 4924 bytes)
- android/app/src/main/python/assistant/safety.py (16 lines, 688 bytes)
- android/app/src/main/python/assistant/shortcuts.py (225 lines, 7990 bytes)
- android/app/src/main/python/assistant/skills.py (243 lines, 8817 bytes)
- android/app/src/main/python/assistant/speech.py (1116 lines, 41591 bytes)
- android/app/src/main/python/assistant/timers.py (195 lines, 6850 bytes)
- android/app/src/main/python/assistant/uia.py (459 lines, 18260 bytes)
- android/app/src/main/python/assistant/updates.py (340 lines, 12786 bytes)
- android/app/src/main/python/assistant/voiceaccess.py (253 lines, 11136 bytes)
- android/app/src/main/python/assistant/whatsnew.py (132 lines, 4652 bytes)
- android/app/src/main/python/assistant/window.py (1233 lines, 58387 bytes)
- android/app/src/main/python/assistant/winutil.py (171 lines, 6463 bytes)
- android/app/src/main/res/drawable/ic_launcher_foreground.xml (15 lines, 620 bytes)
- android/app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml (5 lines, 270 bytes)
- android/app/src/main/res/mipmap-anydpi-v26/ic_launcher_round.xml (5 lines, 270 bytes)
- android/app/src/main/res/values-night/themes.xml (7 lines, 272 bytes)
- android/app/src/main/res/values/ic_launcher_background.xml (4 lines, 121 bytes)
- android/app/src/main/res/values/strings.xml (27 lines, 1263 bytes)
- android/app/src/main/res/values/themes.xml (8 lines, 360 bytes)
- android/build.gradle.kts (7 lines, 339 bytes)
- android/gradle.properties (4 lines, 136 bytes)
- android/local.properties (1 lines, 31 bytes)
- android/prepare.sh (16 lines, 783 bytes)
- android/settings.gradle.kts (18 lines, 331 bytes)

## assistant/

- assistant/__init__.py (9 lines, 279 bytes): The package, and the version number.
- assistant/ai.py (537 lines, 21730 bytes): Talking to a language model that runs on this computer.
- assistant/catalog.py (946 lines, 52530 bytes)
- assistant/cli.py (396 lines, 14720 bytes): The prompt, the command loop, the error handling and the one-command mode.
- assistant/commands/__init__.py (42 lines, 861 bytes): The list of command modules that get loaded.
- assistant/commands/ai_cmd.py (819 lines, 36472 bytes): The ask and models commands.
- assistant/commands/apps.py (110 lines, 3560 bytes): Opening programs, folders and web addresses.
- assistant/commands/core.py (585 lines, 22663 bytes): Help, version, settings, the voice switch, exit, and the not-yet notes.
- assistant/commands/doctor_cmd.py (168 lines, 6284 bytes): The self-check: what works on this machine, and what to install.
- assistant/commands/files_cmd.py (152 lines, 5472 bytes): Listing folders, finding files, and careful deletion.
- assistant/commands/install_cmd.py (239 lines, 9092 bytes)
- assistant/commands/menu_cmd.py (481 lines, 19157 bytes): The settings screen, and the list of voices.
- assistant/commands/notes_cmd.py (68 lines, 2696 bytes): The note commands.
- assistant/commands/openclo_cmd.py (201 lines, 9990 bytes)
- assistant/commands/report_cmd.py (106 lines, 3808 bytes)
- assistant/commands/skills_cmd.py (145 lines, 5620 bytes)
- assistant/commands/system.py (227 lines, 7265 bytes): Time, battery, disk space, network address, volume, and the guarded power commands.
- assistant/commands/text_cmd.py (53 lines, 1776 bytes): Speaking typed words, and typing into other windows.
- assistant/commands/timers_cmd.py (121 lines, 3780 bytes): The timer commands.
- assistant/commands/todo_cmd.py (58 lines, 2311 bytes): The to-do list.
- assistant/commands/tools_cmd.py (401 lines, 13283 bytes): Counting, arithmetic, folders, processes and the network.
- assistant/commands/voiceaccess_cmd.py (271 lines, 8724 bytes)
- assistant/commands/web.py (31 lines, 922 bytes): Web search.
- assistant/config.py (163 lines, 5275 bytes): Settings, their safe defaults, validation, and the JSON file they live in.
- assistant/context.py (56 lines, 1728 bytes): The object every command receives: settings, voice, notes, timers, input and output.
- assistant/documents.py (110 lines, 4869 bytes)
- assistant/hearing.py (763 lines, 29632 bytes)
- assistant/listening.py (108 lines, 4135 bytes)
- assistant/modeltools.py (212 lines, 8381 bytes)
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
- assistant/updates.py (340 lines, 12786 bytes): Reading the project's releases and comparing versions.
- assistant/voiceaccess.py (253 lines, 11136 bytes)
- assistant/whatsnew.py (132 lines, 4652 bytes)
- assistant/window.py (1233 lines, 58387 bytes)
- assistant/winutil.py (171 lines, 6463 bytes): Safe wrappers around Windows: PowerShell, opening files, starting programs, the local address.

## docs/

- docs/ANDROID.md (112 lines, 5505 bytes)
- docs/API-SETUP.md (162 lines, 8074 bytes)
- docs/COMMANDS.md (1003 lines, 25701 bytes): Every command with its usage line, generated from the code.
- docs/FEATURE-PARITY.md (266 lines, 12791 bytes)
- docs/INSTALLER.md (117 lines, 5167 bytes): How the Windows installer is built, and the one manual step.
- docs/PUSH-TO-GITHUB.md (96 lines, 3553 bytes): How to publish the project on GitHub, with the keyboard.
- docs/README.md (35 lines, 1590 bytes)
- docs/TESTING.md (258 lines, 16116 bytes): What has been tested, what has not, and how to check the Windows parts.
- docs/google78d04e375c9e4507.html (1 lines, 54 bytes)
- docs/index.html (61 lines, 4360 bytes)
- docs/social-preview.png (149 lines, 42596 bytes)

## installer/

- installer/All-in-One-Assistant-Pro.iss (125 lines, 5604 bytes): The Inno Setup script that builds the Windows installer.

## tests/

- tests/__init__.py (1 lines, 49 bytes): Marks the tests folder as a package.
- tests/helpers.py (79 lines, 2562 bytes): Shared test tools: a recording voice and scripted keyboard input.
- tests/test_ai.py (1485 lines, 67572 bytes): Tests for the local AI layer, against a server of their own.
- tests/test_android.py (250 lines, 10816 bytes)
- tests/test_cli.py (160 lines, 6218 bytes): Tests for the command loop and the one-command mode.
- tests/test_commands.py (497 lines, 22662 bytes): Runs every command, and checks every safety gate.
- tests/test_config.py (141 lines, 5506 bytes): Tests for settings and notes.
- tests/test_docs.py (156 lines, 6770 bytes)
- tests/test_doctor.py (128 lines, 5443 bytes): Tests for the self-check.
- tests/test_hearing.py (197 lines, 8757 bytes)
- tests/test_install.py (178 lines, 7657 bytes)
- tests/test_macos_run.py (168 lines, 7176 bytes)
- tests/test_menu.py (286 lines, 14320 bytes): Tests for the settings screen and the voice list.
- tests/test_nlu.py (211 lines, 8962 bytes): Tests for the sentence layer.
- tests/test_openclo.py (424 lines, 20511 bytes)
- tests/test_proc.py (68 lines, 3125 bytes)
- tests/test_registry.py (85 lines, 3521 bytes): Tests for the registry and the line parser.
- tests/test_repeat.py (74 lines, 3047 bytes): Tests for repeating the last answer, and for the sentence list.
- tests/test_report.py (90 lines, 3962 bytes)
- tests/test_roles.py (332 lines, 14794 bytes)
- tests/test_setup.py (216 lines, 10599 bytes)
- tests/test_shortcuts.py (196 lines, 8219 bytes)
- tests/test_skills.py (344 lines, 15656 bytes)
- tests/test_speech.py (221 lines, 7754 bytes): Tests for the voice queue and its fallbacks.
- tests/test_timer_restore.py (160 lines, 6530 bytes): Tests for timers that survive a restart.
- tests/test_timers.py (151 lines, 5678 bytes): Tests for timers and duration wording.
- tests/test_tools.py (243 lines, 10283 bytes): Tests for the everyday tools and the to-do list.
- tests/test_updates.py (366 lines, 16057 bytes): Tests for the update check, with no network.
- tests/test_voice_engines.py (250 lines, 10043 bytes)
- tests/test_voiceaccess.py (188 lines, 8569 bytes)
- tests/test_window.py (565 lines, 26635 bytes)
- tests/test_windows_run.py (58 lines, 2204 bytes)
- tests/test_workflow.py (154 lines, 6912 bytes)

## tools/

- tools/audit.py (160 lines, 5521 bytes)
- tools/make_command_list.py (39 lines, 1179 bytes): Rebuilds the command list in README.md and docs/COMMANDS.md from the code.
- tools/make_documents.py (47 lines, 1277 bytes)
- tools/make_manifest.py (134 lines, 7682 bytes): Rebuilds this file.
- tools/make_parity.py (91 lines, 3763 bytes)

Total: 197 files, 44944 lines.
