# File manifest

Every file in the project, what it is for, and its size.
Regenerate this list with `python tools/make_manifest.py`.

## Top level

- .gitignore (22 lines, 236 bytes): Files Git must never upload: caches, build output, and the settings the assistant writes.
- CHANGELOG.md (1759 lines, 83930 bytes): What changed in each version.
- CONTRIBUTING.md (99 lines, 3578 bytes): The rules for changes, and how to add a command.
- LICENSE (21 lines, 1073 bytes): The MIT licence, which lets anyone use, change and share the code.
- MANIFEST.md (175 lines, 11159 bytes): This file list.
- PRIVACY.md (78 lines, 3470 bytes)
- README.md (2037 lines, 97141 bytes): What the project is, how to install it, how to run it, every command, and what is not tested yet.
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
- android/.gradle/8.11.1/executionHistory/executionHistory.bin (782 lines, 3258547 bytes)
- android/.gradle/8.11.1/executionHistory/executionHistory.lock (1 lines, 17 bytes)
- android/.gradle/8.11.1/expanded/expanded.lock (1 lines, 17 bytes)
- android/.gradle/8.11.1/fileChanges/last-build.bin (1 lines, 1 bytes)
- android/.gradle/8.11.1/fileHashes/fileHashes.bin (217 lines, 158083 bytes)
- android/.gradle/8.11.1/fileHashes/fileHashes.lock (1 lines, 17 bytes)
- android/.gradle/8.11.1/fileHashes/resourceHashesCache.bin (3 lines, 18939 bytes)
- android/.gradle/8.11.1/gc.properties (0 lines, 0 bytes)
- android/.gradle/buildOutputCleanup/buildOutputCleanup.lock (1 lines, 17 bytes)
- android/.gradle/buildOutputCleanup/cache.properties (2 lines, 52 bytes)
- android/.gradle/buildOutputCleanup/outputFiles.bin (12 lines, 22853 bytes)
- android/.gradle/vcs-1/gc.properties (0 lines, 0 bytes)
- android/app/build.gradle.kts (105 lines, 3191 bytes)
- android/app/src/main/AndroidManifest.xml (44 lines, 1741 bytes)
- android/app/src/main/java/org/blindteck/allinone/AioApp.kt (14 lines, 364 bytes)
- android/app/src/main/java/org/blindteck/allinone/Engine.kt (208 lines, 7511 bytes)
- android/app/src/main/java/org/blindteck/allinone/Listener.kt (107 lines, 3859 bytes)
- android/app/src/main/java/org/blindteck/allinone/MainActivity.kt (24 lines, 582 bytes)
- android/app/src/main/java/org/blindteck/allinone/Talk.kt (75 lines, 2411 bytes)
- android/app/src/main/java/org/blindteck/allinone/ui/App.kt (639 lines, 25381 bytes)
- android/app/src/main/java/org/blindteck/allinone/ui/Theme.kt (52 lines, 1871 bytes)
- android/app/src/main/python/androidbridge.py (271 lines, 11418 bytes)
- android/app/src/main/python/assistant/__init__.py (9 lines, 280 bytes)
- android/app/src/main/python/assistant/ai.py (559 lines, 22834 bytes)
- android/app/src/main/python/assistant/catalog.py (992 lines, 54727 bytes)
- android/app/src/main/python/assistant/cli.py (459 lines, 16952 bytes)
- android/app/src/main/python/assistant/commands/__init__.py (42 lines, 861 bytes)
- android/app/src/main/python/assistant/commands/ai_cmd.py (820 lines, 36513 bytes)
- android/app/src/main/python/assistant/commands/apps.py (135 lines, 4791 bytes)
- android/app/src/main/python/assistant/commands/core.py (607 lines, 23345 bytes)
- android/app/src/main/python/assistant/commands/doctor_cmd.py (168 lines, 6284 bytes)
- android/app/src/main/python/assistant/commands/files_cmd.py (152 lines, 5472 bytes)
- android/app/src/main/python/assistant/commands/install_cmd.py (239 lines, 9092 bytes)
- android/app/src/main/python/assistant/commands/menu_cmd.py (481 lines, 19156 bytes)
- android/app/src/main/python/assistant/commands/notes_cmd.py (68 lines, 2696 bytes)
- android/app/src/main/python/assistant/commands/openclo_cmd.py (201 lines, 9990 bytes)
- android/app/src/main/python/assistant/commands/report_cmd.py (106 lines, 3808 bytes)
- android/app/src/main/python/assistant/commands/skills_cmd.py (145 lines, 5620 bytes)
- android/app/src/main/python/assistant/commands/system.py (227 lines, 7265 bytes)
- android/app/src/main/python/assistant/commands/text_cmd.py (53 lines, 1776 bytes)
- android/app/src/main/python/assistant/commands/timers_cmd.py (121 lines, 3780 bytes)
- android/app/src/main/python/assistant/commands/todo_cmd.py (58 lines, 2311 bytes)
- android/app/src/main/python/assistant/commands/tools_cmd.py (401 lines, 13276 bytes)
- android/app/src/main/python/assistant/commands/voiceaccess_cmd.py (275 lines, 8905 bytes)
- android/app/src/main/python/assistant/commands/web.py (68 lines, 1902 bytes)
- android/app/src/main/python/assistant/config.py (167 lines, 5378 bytes)
- android/app/src/main/python/assistant/context.py (56 lines, 1728 bytes)
- android/app/src/main/python/assistant/dictation.py (80 lines, 2747 bytes)
- android/app/src/main/python/assistant/documents.py (110 lines, 4869 bytes)
- android/app/src/main/python/assistant/hearing.py (773 lines, 30029 bytes)
- android/app/src/main/python/assistant/listening.py (108 lines, 4135 bytes)
- android/app/src/main/python/assistant/modeltools.py (212 lines, 8381 bytes)
- android/app/src/main/python/assistant/news.py (61 lines, 2324 bytes)
- android/app/src/main/python/assistant/nlu.py (315 lines, 13713 bytes)
- android/app/src/main/python/assistant/notes.py (76 lines, 2384 bytes)
- android/app/src/main/python/assistant/openclo.py (437 lines, 17999 bytes)
- android/app/src/main/python/assistant/proc.py (123 lines, 4388 bytes)
- android/app/src/main/python/assistant/registry.py (150 lines, 4768 bytes)
- android/app/src/main/python/assistant/result.py (33 lines, 943 bytes)
- android/app/src/main/python/assistant/roles.py (132 lines, 5139 bytes)
- android/app/src/main/python/assistant/safety.py (16 lines, 688 bytes)
- android/app/src/main/python/assistant/shortcuts.py (225 lines, 7990 bytes)
- android/app/src/main/python/assistant/skills.py (243 lines, 8817 bytes)
- android/app/src/main/python/assistant/speech.py (1171 lines, 43333 bytes)
- android/app/src/main/python/assistant/style.py (81 lines, 2740 bytes)
- android/app/src/main/python/assistant/timers.py (195 lines, 6850 bytes)
- android/app/src/main/python/assistant/uia.py (459 lines, 18260 bytes)
- android/app/src/main/python/assistant/updates.py (460 lines, 17927 bytes)
- android/app/src/main/python/assistant/voiceaccess.py (253 lines, 11136 bytes)
- android/app/src/main/python/assistant/weather.py (87 lines, 3434 bytes)
- android/app/src/main/python/assistant/whatsnew.py (132 lines, 4652 bytes)
- android/app/src/main/python/assistant/window.py (1240 lines, 58870 bytes)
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

- assistant/__init__.py (9 lines, 280 bytes): The package, and the version number.
- assistant/ai.py (559 lines, 22834 bytes): Talking to a language model that runs on this computer.
- assistant/catalog.py (992 lines, 54727 bytes)
- assistant/cli.py (459 lines, 16952 bytes): The prompt, the command loop, the error handling and the one-command mode.
- assistant/commands/__init__.py (42 lines, 861 bytes): The list of command modules that get loaded.
- assistant/commands/ai_cmd.py (820 lines, 36513 bytes): The ask and models commands.
- assistant/commands/apps.py (135 lines, 4791 bytes): Opening programs, folders and web addresses.
- assistant/commands/core.py (607 lines, 23345 bytes): Help, version, settings, the voice switch, exit, and the not-yet notes.
- assistant/commands/doctor_cmd.py (168 lines, 6284 bytes): The self-check: what works on this machine, and what to install.
- assistant/commands/files_cmd.py (152 lines, 5472 bytes): Listing folders, finding files, and careful deletion.
- assistant/commands/install_cmd.py (239 lines, 9092 bytes)
- assistant/commands/menu_cmd.py (481 lines, 19156 bytes): The settings screen, and the list of voices.
- assistant/commands/notes_cmd.py (68 lines, 2696 bytes): The note commands.
- assistant/commands/openclo_cmd.py (201 lines, 9990 bytes)
- assistant/commands/report_cmd.py (106 lines, 3808 bytes)
- assistant/commands/skills_cmd.py (145 lines, 5620 bytes)
- assistant/commands/system.py (227 lines, 7265 bytes): Time, battery, disk space, network address, volume, and the guarded power commands.
- assistant/commands/text_cmd.py (53 lines, 1776 bytes): Speaking typed words, and typing into other windows.
- assistant/commands/timers_cmd.py (121 lines, 3780 bytes): The timer commands.
- assistant/commands/todo_cmd.py (58 lines, 2311 bytes): The to-do list.
- assistant/commands/tools_cmd.py (401 lines, 13276 bytes): Counting, arithmetic, folders, processes and the network.
- assistant/commands/voiceaccess_cmd.py (275 lines, 8905 bytes)
- assistant/commands/web.py (68 lines, 1902 bytes): Web search.
- assistant/config.py (167 lines, 5378 bytes): Settings, their safe defaults, validation, and the JSON file they live in.
- assistant/context.py (56 lines, 1728 bytes): The object every command receives: settings, voice, notes, timers, input and output.
- assistant/dictation.py (80 lines, 2747 bytes)
- assistant/documents.py (110 lines, 4869 bytes)
- assistant/hearing.py (773 lines, 30029 bytes)
- assistant/listening.py (108 lines, 4135 bytes)
- assistant/modeltools.py (212 lines, 8381 bytes)
- assistant/news.py (61 lines, 2324 bytes)
- assistant/nlu.py (315 lines, 13713 bytes): Understanding ordinary sentences and turning them into commands.
- assistant/notes.py (76 lines, 2384 bytes): Notes stored in one JSON file.
- assistant/openclo.py (437 lines, 17999 bytes)
- assistant/proc.py (123 lines, 4388 bytes)
- assistant/registry.py (150 lines, 4768 bytes): The command registry and the line parser.
- assistant/result.py (33 lines, 943 bytes): What a command hands back: text, spoken text, and whether it worked.
- assistant/roles.py (132 lines, 5139 bytes)
- assistant/safety.py (16 lines, 688 bytes): The yes or no question, and the typed confirmation word.
- assistant/shortcuts.py (225 lines, 7990 bytes)
- assistant/skills.py (243 lines, 8817 bytes)
- assistant/speech.py (1171 lines, 43333 bytes): The voice, its queue, and the fallbacks when no voice exists.
- assistant/style.py (81 lines, 2740 bytes)
- assistant/timers.py (195 lines, 6850 bytes): Countdown timers and the words used to describe a duration.
- assistant/uia.py (459 lines, 18260 bytes)
- assistant/updates.py (460 lines, 17927 bytes): Reading the project's releases and comparing versions.
- assistant/voiceaccess.py (253 lines, 11136 bytes)
- assistant/weather.py (87 lines, 3434 bytes)
- assistant/whatsnew.py (132 lines, 4652 bytes)
- assistant/window.py (1240 lines, 58870 bytes)
- assistant/winutil.py (171 lines, 6463 bytes): Safe wrappers around Windows: PowerShell, opening files, starting programs, the local address.

## docs/

- docs/ANDROID.md (112 lines, 5505 bytes)
- docs/API-SETUP.md (162 lines, 8074 bytes)
- docs/COMMANDS.md (369 lines, 9403 bytes): Every command with its usage line, generated from the code.
- docs/FEATURE-PARITY.md (275 lines, 13164 bytes)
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
- tests/test_android.py (289 lines, 13119 bytes)
- tests/test_cli.py (160 lines, 6218 bytes): Tests for the command loop and the one-command mode.
- tests/test_commands.py (498 lines, 22686 bytes): Runs every command, and checks every safety gate.
- tests/test_config.py (141 lines, 5506 bytes): Tests for settings and notes.
- tests/test_docs.py (159 lines, 6990 bytes)
- tests/test_doctor.py (128 lines, 5443 bytes): Tests for the self-check.
- tests/test_guide_defects.py (173 lines, 7459 bytes)
- tests/test_hearing.py (197 lines, 8757 bytes)
- tests/test_install.py (178 lines, 7657 bytes)
- tests/test_macos_intel.py (124 lines, 5553 bytes)
- tests/test_macos_run.py (168 lines, 7176 bytes)
- tests/test_menu.py (286 lines, 14318 bytes): Tests for the settings screen and the voice list.
- tests/test_nlu.py (211 lines, 8962 bytes): Tests for the sentence layer.
- tests/test_openclo.py (424 lines, 20511 bytes)
- tests/test_proc.py (68 lines, 3125 bytes)
- tests/test_registry.py (85 lines, 3521 bytes): Tests for the registry and the line parser.
- tests/test_repeat.py (74 lines, 3047 bytes): Tests for repeating the last answer, and for the sentence list.
- tests/test_report.py (90 lines, 3962 bytes)
- tests/test_roles.py (369 lines, 16477 bytes)
- tests/test_setup.py (216 lines, 10599 bytes)
- tests/test_shortcuts.py (196 lines, 8219 bytes)
- tests/test_skills.py (344 lines, 15656 bytes)
- tests/test_speech.py (221 lines, 7754 bytes): Tests for the voice queue and its fallbacks.
- tests/test_timer_restore.py (160 lines, 6530 bytes): Tests for timers that survive a restart.
- tests/test_timers.py (151 lines, 5678 bytes): Tests for timers and duration wording.
- tests/test_tools.py (243 lines, 10283 bytes): Tests for the everyday tools and the to-do list.
- tests/test_updates.py (419 lines, 18784 bytes): Tests for the update check, with no network.
- tests/test_v668.py (211 lines, 9145 bytes)
- tests/test_v669.py (75 lines, 3234 bytes)
- tests/test_v669_speech.py (247 lines, 10614 bytes)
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

Total: 211 files, 46843 lines.
