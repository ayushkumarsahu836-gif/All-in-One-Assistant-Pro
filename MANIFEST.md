# File manifest

Every file in the project, what it is for, and its size.
Regenerate this list with `python tools/make_manifest.py`.

## Top level

- .gitignore (22 lines, 236 bytes): Files Git must never upload: caches, build output, and the settings the assistant writes.
- CHANGELOG.md (2256 lines, 110276 bytes): What changed in each version.
- CONTRIBUTING.md (99 lines, 3578 bytes): The rules for changes, and how to add a command.
- LICENSE (21 lines, 1073 bytes): The MIT licence, which lets anyone use, change and share the code.
- MANIFEST.md (237 lines, 15155 bytes): This file list.
- PRIVACY.md (90 lines, 4216 bytes)
- README.md (2271 lines, 112186 bytes): What the project is, how to install it, how to run it, every command, and what is not tested yet.
- ROADMAP.md (119 lines, 6963 bytes)
- SECURITY.md (45 lines, 1911 bytes)
- THIRD-PARTY-NOTICES.md (50 lines, 2693 bytes)
- build_exe.bat (53 lines, 1300 bytes): Builds All-in-One-Assistant-Pro.exe with PyInstaller on Windows.
- main.py (55 lines, 1512 bytes): The start button. `python main.py` opens the prompt; `python main.py battery` runs one command and exits.
- requirements.txt (20 lines, 1041 bytes): Says that no package is required, and lists the optional ones.
- run.bat (20 lines, 438 bytes): Starts the assistant on Windows without typing the python command.
- run_tests.bat (20 lines, 405 bytes): Runs the automated tests on Windows.

## .github/

- .github/ISSUE_TEMPLATE/bug_report.md (30 lines, 738 bytes)
- .github/ISSUE_TEMPLATE/feature_request.md (18 lines, 458 bytes)
- .github/pull_request_template.md (14 lines, 404 bytes)
- .github/workflows/build-installer.yml (396 lines, 16677 bytes): Builds the exe and the installer on Windows, and attaches it to a release.

## .pytest_cache/

- .pytest_cache/.gitignore (2 lines, 37 bytes)
- .pytest_cache/CACHEDIR.TAG (4 lines, 191 bytes)
- .pytest_cache/README.md (8 lines, 302 bytes)
- .pytest_cache/v/cache/nodeids (35 lines, 2917 bytes)

## android/

- android/.gitignore (9 lines, 285 bytes)
- android/.gradle/8.11.1/checksums/checksums.lock (1 lines, 17 bytes)
- android/.gradle/8.11.1/checksums/md5-checksums.bin (60 lines, 40947 bytes)
- android/.gradle/8.11.1/checksums/sha1-checksums.bin (142 lines, 95441 bytes)
- android/.gradle/8.11.1/executionHistory/executionHistory.bin (850 lines, 3443097 bytes)
- android/.gradle/8.11.1/executionHistory/executionHistory.lock (1 lines, 17 bytes)
- android/.gradle/8.11.1/expanded/expanded.lock (1 lines, 17 bytes)
- android/.gradle/8.11.1/fileChanges/last-build.bin (1 lines, 1 bytes)
- android/.gradle/8.11.1/fileHashes/fileHashes.bin (218 lines, 162233 bytes)
- android/.gradle/8.11.1/fileHashes/fileHashes.lock (1 lines, 17 bytes)
- android/.gradle/8.11.1/fileHashes/resourceHashesCache.bin (4 lines, 19211 bytes)
- android/.gradle/8.11.1/gc.properties (0 lines, 0 bytes)
- android/.gradle/buildOutputCleanup/buildOutputCleanup.lock (1 lines, 17 bytes)
- android/.gradle/buildOutputCleanup/cache.properties (2 lines, 52 bytes)
- android/.gradle/buildOutputCleanup/outputFiles.bin (7 lines, 22871 bytes)
- android/.gradle/file-system.probe (1 lines, 8 bytes)
- android/.gradle/vcs-1/gc.properties (0 lines, 0 bytes)
- android/app/build.gradle.kts (117 lines, 3806 bytes)
- android/app/src/main/AndroidManifest.xml (46 lines, 1906 bytes)
- android/app/src/main/assets/THIRD-PARTY-NOTICES.md (50 lines, 2693 bytes)
- android/app/src/main/assets/freefall-LICENSE.txt (21 lines, 1078 bytes)
- android/app/src/main/java/org/blindteck/allinone/AioApp.kt (14 lines, 364 bytes)
- android/app/src/main/java/org/blindteck/allinone/Beep.kt (31 lines, 1072 bytes)
- android/app/src/main/java/org/blindteck/allinone/Chatterbox.kt (289 lines, 10541 bytes)
- android/app/src/main/java/org/blindteck/allinone/Engine.kt (364 lines, 13124 bytes)
- android/app/src/main/java/org/blindteck/allinone/Here.kt (151 lines, 5754 bytes)
- android/app/src/main/java/org/blindteck/allinone/Listener.kt (115 lines, 4270 bytes)
- android/app/src/main/java/org/blindteck/allinone/MainActivity.kt (24 lines, 582 bytes)
- android/app/src/main/java/org/blindteck/allinone/Talk.kt (75 lines, 2411 bytes)
- android/app/src/main/java/org/blindteck/allinone/Voice.kt (86 lines, 2745 bytes)
- android/app/src/main/java/org/blindteck/allinone/ui/App.kt (893 lines, 37912 bytes)
- android/app/src/main/java/org/blindteck/allinone/ui/Theme.kt (52 lines, 1871 bytes)
- android/app/src/main/python/androidbridge.py (707 lines, 31324 bytes)
- android/app/src/main/python/assistant/__init__.py (9 lines, 277 bytes)
- android/app/src/main/python/assistant/ai.py (583 lines, 23816 bytes)
- android/app/src/main/python/assistant/applog.py (153 lines, 5429 bytes)
- android/app/src/main/python/assistant/builds.py (101 lines, 2419 bytes)
- android/app/src/main/python/assistant/catalog.py (1063 lines, 58428 bytes)
- android/app/src/main/python/assistant/cli.py (530 lines, 20318 bytes)
- android/app/src/main/python/assistant/commands/__init__.py (43 lines, 880 bytes)
- android/app/src/main/python/assistant/commands/ai_cmd.py (877 lines, 38981 bytes)
- android/app/src/main/python/assistant/commands/appnote_cmd.py (65 lines, 2703 bytes)
- android/app/src/main/python/assistant/commands/apps.py (210 lines, 8102 bytes)
- android/app/src/main/python/assistant/commands/core.py (686 lines, 29404 bytes)
- android/app/src/main/python/assistant/commands/doctor_cmd.py (197 lines, 7639 bytes)
- android/app/src/main/python/assistant/commands/files_cmd.py (158 lines, 5785 bytes)
- android/app/src/main/python/assistant/commands/install_cmd.py (239 lines, 9092 bytes)
- android/app/src/main/python/assistant/commands/menu_cmd.py (489 lines, 19748 bytes)
- android/app/src/main/python/assistant/commands/notes_cmd.py (68 lines, 2696 bytes)
- android/app/src/main/python/assistant/commands/openclo_cmd.py (201 lines, 9990 bytes)
- android/app/src/main/python/assistant/commands/report_cmd.py (142 lines, 5208 bytes)
- android/app/src/main/python/assistant/commands/skills_cmd.py (207 lines, 8129 bytes)
- android/app/src/main/python/assistant/commands/system.py (249 lines, 8075 bytes)
- android/app/src/main/python/assistant/commands/text_cmd.py (62 lines, 2361 bytes)
- android/app/src/main/python/assistant/commands/timers_cmd.py (121 lines, 3780 bytes)
- android/app/src/main/python/assistant/commands/todo_cmd.py (58 lines, 2311 bytes)
- android/app/src/main/python/assistant/commands/tools_cmd.py (401 lines, 13276 bytes)
- android/app/src/main/python/assistant/commands/voiceaccess_cmd.py (459 lines, 15735 bytes)
- android/app/src/main/python/assistant/commands/web.py (89 lines, 2547 bytes)
- android/app/src/main/python/assistant/config.py (172 lines, 5516 bytes)
- android/app/src/main/python/assistant/context.py (59 lines, 1903 bytes)
- android/app/src/main/python/assistant/dictation.py (163 lines, 5815 bytes)
- android/app/src/main/python/assistant/documents.py (175 lines, 8357 bytes)
- android/app/src/main/python/assistant/gate.py (270 lines, 11415 bytes)
- android/app/src/main/python/assistant/hearing.py (877 lines, 34556 bytes)
- android/app/src/main/python/assistant/interrupt.py (362 lines, 13022 bytes)
- android/app/src/main/python/assistant/inventory.py (131 lines, 4862 bytes)
- android/app/src/main/python/assistant/listening.py (108 lines, 4123 bytes)
- android/app/src/main/python/assistant/modeltools.py (212 lines, 8381 bytes)
- android/app/src/main/python/assistant/news.py (61 lines, 2324 bytes)
- android/app/src/main/python/assistant/nlu.py (730 lines, 35797 bytes)
- android/app/src/main/python/assistant/notes.py (76 lines, 2384 bytes)
- android/app/src/main/python/assistant/openclo.py (437 lines, 17999 bytes)
- android/app/src/main/python/assistant/perapp.py (220 lines, 7690 bytes)
- android/app/src/main/python/assistant/place.py (203 lines, 8291 bytes)
- android/app/src/main/python/assistant/planner.py (220 lines, 9882 bytes)
- android/app/src/main/python/assistant/proc.py (131 lines, 4682 bytes)
- android/app/src/main/python/assistant/registry.py (155 lines, 5001 bytes)
- android/app/src/main/python/assistant/result.py (33 lines, 943 bytes)
- android/app/src/main/python/assistant/roles.py (132 lines, 5139 bytes)
- android/app/src/main/python/assistant/safety.py (16 lines, 688 bytes)
- android/app/src/main/python/assistant/sendlog.py (100 lines, 3981 bytes)
- android/app/src/main/python/assistant/shortcuts.py (225 lines, 7990 bytes)
- android/app/src/main/python/assistant/skillbook.py (279 lines, 12176 bytes)
- android/app/src/main/python/assistant/skills.py (243 lines, 8817 bytes)
- android/app/src/main/python/assistant/speech.py (1676 lines, 64175 bytes)
- android/app/src/main/python/assistant/style.py (139 lines, 5013 bytes)
- android/app/src/main/python/assistant/thirdparty/__init__.py (1 lines, 76 bytes)
- android/app/src/main/python/assistant/thirdparty/config.py (18 lines, 730 bytes)
- android/app/src/main/python/assistant/thirdparty/freefall_redact.py (353 lines, 15081 bytes)
- android/app/src/main/python/assistant/timers.py (195 lines, 6850 bytes)
- android/app/src/main/python/assistant/uia.py (615 lines, 24686 bytes)
- android/app/src/main/python/assistant/understanding.py (124 lines, 4983 bytes)
- android/app/src/main/python/assistant/updateflow.py (225 lines, 9158 bytes)
- android/app/src/main/python/assistant/updates.py (479 lines, 18767 bytes)
- android/app/src/main/python/assistant/voiceaccess.py (487 lines, 22907 bytes)
- android/app/src/main/python/assistant/watchdog.py (103 lines, 3740 bytes)
- android/app/src/main/python/assistant/weather.py (111 lines, 4583 bytes)
- android/app/src/main/python/assistant/whatsnew.py (132 lines, 4652 bytes)
- android/app/src/main/python/assistant/window.py (1635 lines, 79106 bytes)
- android/app/src/main/python/assistant/winutil.py (388 lines, 15017 bytes)
- android/app/src/main/res/drawable/ic_launcher_foreground.xml (15 lines, 620 bytes)
- android/app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml (5 lines, 270 bytes)
- android/app/src/main/res/mipmap-anydpi-v26/ic_launcher_round.xml (5 lines, 270 bytes)
- android/app/src/main/res/values-night/themes.xml (7 lines, 272 bytes)
- android/app/src/main/res/values/ic_launcher_background.xml (4 lines, 121 bytes)
- android/app/src/main/res/values/strings.xml (27 lines, 1263 bytes)
- android/app/src/main/res/values/themes.xml (8 lines, 360 bytes)
- android/build.gradle.kts (7 lines, 339 bytes)
- android/gradle.properties (4 lines, 136 bytes)
- android/local.properties (1 lines, 29 bytes)
- android/prepare.sh (16 lines, 783 bytes)
- android/settings.gradle.kts (18 lines, 331 bytes)

## assistant/

- assistant/__init__.py (9 lines, 277 bytes): The package, and the version number.
- assistant/ai.py (583 lines, 23816 bytes): Talking to a language model that runs on this computer.
- assistant/applog.py (153 lines, 5429 bytes)
- assistant/builds.py (107 lines, 2554 bytes)
- assistant/catalog.py (1063 lines, 58428 bytes)
- assistant/cli.py (530 lines, 20318 bytes): The prompt, the command loop, the error handling and the one-command mode.
- assistant/commands/__init__.py (43 lines, 880 bytes): The list of command modules that get loaded.
- assistant/commands/ai_cmd.py (877 lines, 38981 bytes): The ask and models commands.
- assistant/commands/appnote_cmd.py (65 lines, 2703 bytes): The appnote commands: add, list, remove and clear notes for one app.
- assistant/commands/apps.py (210 lines, 8102 bytes): Opening programs, folders and web addresses.
- assistant/commands/core.py (687 lines, 29554 bytes): Help, version, settings, the voice switch, exit, and the not-yet notes.
- assistant/commands/doctor_cmd.py (197 lines, 7639 bytes): The self-check: what works on this machine, and what to install.
- assistant/commands/files_cmd.py (158 lines, 5785 bytes): Listing folders, finding files, and careful deletion.
- assistant/commands/install_cmd.py (239 lines, 9092 bytes)
- assistant/commands/menu_cmd.py (489 lines, 19748 bytes): The settings screen, and the list of voices.
- assistant/commands/notes_cmd.py (68 lines, 2696 bytes): The note commands.
- assistant/commands/openclo_cmd.py (201 lines, 9990 bytes)
- assistant/commands/report_cmd.py (142 lines, 5208 bytes)
- assistant/commands/skills_cmd.py (207 lines, 8129 bytes)
- assistant/commands/system.py (249 lines, 8075 bytes): Time, battery, disk space, network address, volume, and the guarded power commands.
- assistant/commands/text_cmd.py (76 lines, 2825 bytes): Speaking typed words, and typing into other windows.
- assistant/commands/timers_cmd.py (121 lines, 3780 bytes): The timer commands.
- assistant/commands/todo_cmd.py (58 lines, 2311 bytes): The to-do list.
- assistant/commands/tools_cmd.py (401 lines, 13276 bytes): Counting, arithmetic, folders, processes and the network.
- assistant/commands/voiceaccess_cmd.py (540 lines, 18174 bytes)
- assistant/commands/web.py (89 lines, 2547 bytes): Web search.
- assistant/config.py (173 lines, 5545 bytes): Settings, their safe defaults, validation, and the JSON file they live in.
- assistant/context.py (59 lines, 1903 bytes): The object every command receives: settings, voice, notes, timers, input and output.
- assistant/dictation.py (163 lines, 5815 bytes)
- assistant/documents.py (175 lines, 8357 bytes)
- assistant/gate.py (270 lines, 11415 bytes): Allow, ask or deny before a command runs: the dangerous commands, and the controls that ask first.
- assistant/hearing.py (877 lines, 34556 bytes)
- assistant/interrupt.py (362 lines, 13022 bytes): Escape twice to stop, real input pausing the plan, and one assistant acting at a time.
- assistant/inventory.py (131 lines, 4922 bytes)
- assistant/listening.py (108 lines, 4123 bytes)
- assistant/live.py (333 lines, 13596 bytes)
- assistant/modeltools.py (212 lines, 8381 bytes)
- assistant/news.py (61 lines, 2324 bytes)
- assistant/nlu.py (751 lines, 37122 bytes): Understanding ordinary sentences and turning them into commands.
- assistant/notes.py (76 lines, 2384 bytes): Notes stored in one JSON file.
- assistant/openclo.py (437 lines, 17999 bytes)
- assistant/perapp.py (220 lines, 7690 bytes): Instructions for one app only, kept in one JSON file and unable to change the safety rules.
- assistant/place.py (203 lines, 8291 bytes)
- assistant/planner.py (220 lines, 9882 bytes)
- assistant/proc.py (131 lines, 4682 bytes)
- assistant/registry.py (155 lines, 5001 bytes): The command registry and the line parser.
- assistant/result.py (33 lines, 943 bytes): What a command hands back: text, spoken text, and whether it worked.
- assistant/roles.py (132 lines, 5139 bytes)
- assistant/safety.py (16 lines, 688 bytes): The yes or no question, and the typed confirmation word.
- assistant/sendlog.py (100 lines, 3981 bytes)
- assistant/shortcuts.py (225 lines, 7990 bytes)
- assistant/skillbook.py (279 lines, 12176 bytes)
- assistant/skills.py (243 lines, 8817 bytes)
- assistant/speech.py (1676 lines, 64175 bytes): The voice, its queue, and the fallbacks when no voice exists.
- assistant/style.py (139 lines, 5013 bytes)
- assistant/thirdparty/__init__.py (1 lines, 76 bytes)
- assistant/thirdparty/config.py (18 lines, 730 bytes)
- assistant/thirdparty/freefall_redact.py (353 lines, 15081 bytes)
- assistant/timers.py (195 lines, 6850 bytes): Countdown timers and the words used to describe a duration.
- assistant/uia.py (767 lines, 30716 bytes)
- assistant/understanding.py (124 lines, 4983 bytes)
- assistant/updateflow.py (225 lines, 9158 bytes)
- assistant/updates.py (479 lines, 18767 bytes): Reading the project's releases and comparing versions.
- assistant/voiceaccess.py (487 lines, 22907 bytes)
- assistant/watchdog.py (103 lines, 3740 bytes)
- assistant/weather.py (111 lines, 4583 bytes)
- assistant/whatsnew.py (132 lines, 4652 bytes)
- assistant/window.py (1728 lines, 83154 bytes)
- assistant/winutil.py (414 lines, 16189 bytes): Safe wrappers around Windows: PowerShell, opening files, starting programs, the local address.

## docs/

- docs/ANDROID-LIVE-LISTENING.md (94 lines, 4424 bytes)
- docs/ANDROID.md (112 lines, 5505 bytes)
- docs/API-SETUP.md (168 lines, 8546 bytes)
- docs/COMMANDS.md (433 lines, 11703 bytes): Every command with its usage line, generated from the code.
- docs/EVERYTHING.md (137 lines, 10638 bytes)
- docs/FEATURE-PARITY.md (324 lines, 16196 bytes)
- docs/INSTALLER.md (119 lines, 5328 bytes): How the Windows installer is built, and the one manual step.
- docs/PUSH-TO-GITHUB.md (96 lines, 3553 bytes): How to publish the project on GitHub, with the keyboard.
- docs/README.md (35 lines, 1590 bytes)
- docs/TESTING.md (266 lines, 16709 bytes): What has been tested, what has not, and how to check the Windows parts.
- docs/google78d04e375c9e4507.html (1 lines, 54 bytes)
- docs/index.html (61 lines, 4360 bytes)
- docs/social-preview.png (149 lines, 42596 bytes)

## installer/

- installer/All-in-One-Assistant-Pro.iss (125 lines, 5604 bytes): The Inno Setup script that builds the Windows installer.

## tests/

- tests/__init__.py (1 lines, 49 bytes): Marks the tests folder as a package.
- tests/helpers.py (79 lines, 2562 bytes): Shared test tools: a recording voice and scripted keyboard input.
- tests/test_ai.py (1485 lines, 67572 bytes): Tests for the local AI layer, against a server of their own.
- tests/test_android.py (317 lines, 14821 bytes)
- tests/test_announcements.py (92 lines, 4150 bytes)
- tests/test_appdetect.py (154 lines, 7876 bytes)
- tests/test_applog.py (271 lines, 12487 bytes)
- tests/test_chatterbox.py (291 lines, 12470 bytes)
- tests/test_cli.py (160 lines, 6218 bytes): Tests for the command loop and the one-command mode.
- tests/test_commands.py (498 lines, 22686 bytes): Runs every command, and checks every safety gate.
- tests/test_config.py (141 lines, 5506 bytes): Tests for settings and notes.
- tests/test_dictation.py (159 lines, 6866 bytes): Tests for one dictation: voice off, microphone heard, microphone closed.
- tests/test_docs.py (196 lines, 8597 bytes)
- tests/test_doctor.py (128 lines, 5443 bytes): Tests for the self-check.
- tests/test_gate.py (143 lines, 6927 bytes): Tests for the safety gate, through the command loop.
- tests/test_gated_commands.py (131 lines, 6278 bytes)
- tests/test_guide_defects.py (195 lines, 8696 bytes)
- tests/test_hearing.py (361 lines, 15856 bytes)
- tests/test_install.py (178 lines, 7657 bytes)
- tests/test_instant.py (112 lines, 4647 bytes): Tests for the instant commands that need no model.
- tests/test_interrupt.py (168 lines, 6654 bytes): Tests for the stop, the pause and the acting lock.
- tests/test_inventory.py (83 lines, 3696 bytes)
- tests/test_live.py (284 lines, 11868 bytes)
- tests/test_macos_intel.py (140 lines, 6586 bytes)
- tests/test_macos_run.py (168 lines, 7176 bytes)
- tests/test_menu.py (286 lines, 14318 bytes): Tests for the settings screen and the voice list.
- tests/test_nlu.py (281 lines, 12690 bytes): Tests for the sentence layer.
- tests/test_old_defects.py (196 lines, 9175 bytes): Tests for File Explorer by name, the weather words, and retired model names.
- tests/test_openclo.py (424 lines, 20511 bytes)
- tests/test_perapp.py (154 lines, 7256 bytes): Tests for the app notes, including that they cannot turn off a question.
- tests/test_phone_here.py (146 lines, 6641 bytes)
- tests/test_phone_refusals.py (66 lines, 3060 bytes)
- tests/test_phone_routes.py (93 lines, 4135 bytes)
- tests/test_phone_voice.py (134 lines, 6092 bytes)
- tests/test_phrase_match.py (168 lines, 8689 bytes)
- tests/test_place.py (133 lines, 5840 bytes)
- tests/test_planner.py (157 lines, 6129 bytes)
- tests/test_pointer_verbs.py (178 lines, 8418 bytes)
- tests/test_proc.py (68 lines, 3125 bytes)
- tests/test_registry.py (85 lines, 3521 bytes): Tests for the registry and the line parser.
- tests/test_repeat.py (74 lines, 3047 bytes): Tests for repeating the last answer, and for the sentence list.
- tests/test_repeats.py (113 lines, 4339 bytes)
- tests/test_report.py (90 lines, 3962 bytes)
- tests/test_responsive.py (126 lines, 5138 bytes)
- tests/test_roles.py (381 lines, 17062 bytes)
- tests/test_second_wave.py (118 lines, 5144 bytes)
- tests/test_setup.py (216 lines, 10599 bytes)
- tests/test_shortcuts.py (196 lines, 8219 bytes)
- tests/test_skillbook.py (172 lines, 7745 bytes)
- tests/test_skills.py (344 lines, 15656 bytes)
- tests/test_speech.py (287 lines, 9943 bytes): Tests for the voice queue and its fallbacks.
- tests/test_thirdparty.py (73 lines, 3167 bytes)
- tests/test_timer_restore.py (160 lines, 6530 bytes): Tests for timers that survive a restart.
- tests/test_timers.py (151 lines, 5678 bytes): Tests for timers and duration wording.
- tests/test_tools.py (243 lines, 10283 bytes): Tests for the everyday tools and the to-do list.
- tests/test_understanding.py (127 lines, 5880 bytes)
- tests/test_updateflow.py (217 lines, 9653 bytes)
- tests/test_updates.py (447 lines, 20501 bytes): Tests for the update check, with no network.
- tests/test_v668.py (294 lines, 12885 bytes)
- tests/test_v669.py (75 lines, 3234 bytes)
- tests/test_v669_speech.py (247 lines, 10628 bytes)
- tests/test_voice_engines.py (250 lines, 10043 bytes)
- tests/test_voice_stop.py (156 lines, 4819 bytes): Tests that stopping the voice really stops it, including a child process.
- tests/test_voiceaccess.py (217 lines, 10098 bytes)
- tests/test_window.py (932 lines, 44115 bytes)
- tests/test_window_verbs.py (167 lines, 7083 bytes)
- tests/test_windows_run.py (58 lines, 2204 bytes)
- tests/test_workflow.py (164 lines, 7570 bytes)

## third_party/

- third_party/freefall/LICENSE (21 lines, 1078 bytes)
- third_party/freefall/NOTICE.md (71 lines, 3820 bytes)

## tools/

- tools/audit.py (160 lines, 5521 bytes)
- tools/make_command_list.py (39 lines, 1179 bytes): Rebuilds the command list in README.md and docs/COMMANDS.md from the code.
- tools/make_documents.py (60 lines, 1729 bytes)
- tools/make_inventory.py (115 lines, 4000 bytes)
- tools/make_manifest.py (145 lines, 8847 bytes): Rebuilds this file.
- tools/make_parity.py (94 lines, 3959 bytes)

Total: 295 files, 68350 lines.
