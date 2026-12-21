# Changelog

All notable changes to this project are written here.
The format follows Keep a Changelog, and the version numbers follow
Semantic Versioning.

## 1.1.0 - 2026-12-21

### Added

- Understanding ordinary sentences. "what is the time", "how much battery is
  left", "set a timer for ten minutes", "open notepad", "search for train
  times" and about forty other phrasings now reach the command that already
  does the work. Anything not understood gets the same suggestion message as
  before, and nothing destructive is ever guessed: shutting down, restarting,
  locking, deleting and typing still need their own command and confirmation.
- The settings screen: `menu` opens numbered choices, spoken as well as
  printed, with voice on or off, which voice, speaking speed and a spoken
  summary of every setting. No mouse, no menus, and an empty answer closes it
  without changing anything.
- Choosing a voice: `voices` lists the voices this machine offers, and the
  chosen name is stored and passed to the Windows voice. The setting is
  `speech_voice`.
- `update` now really checks: it reads the project's public releases, falls
  back to the tags, compares the newest with the running version, and gives the
  exact link. Offline it says it could not check. It never downloads or
  installs anything.
- `version` shows the project page and points at `update`.
- An Inno Setup script, `installer/All-in-One-Assistant-Pro.iss`, and a GitHub
  workflow that builds the exe and the installer on a Windows runner and
  attaches the installer to the release for a pushed tag.
- 55 more automated tests: the sentence layer, the settings screen and the
  update check. 167 in total.

### Changed

- `update` moved from the not-yet commands to the settings commands.
- Settings gained `speech_voice`, so the settings file has one more entry.
- The voice can now change speed, volume and voice name while the assistant is
  running, without a restart.

### Not in this version

- Microphone input. The command `mic` explains why.
- Automatic installation of updates. The check only looks.

## 1.0.0 - 2026-12-21

First public version. Python only, MIT licence.

### Added

- A command prompt you drive from the keyboard: type a command, press Enter.
- Spoken answers through the Windows voice, with text output at the same time.
  The voice falls back from pywin32 to pyttsx3 to the built-in PowerShell voice,
  and to text only when no voice exists.
- A command registry: every command is declared once with a summary, a usage
  line and an example, and `help` builds itself from that.
- 35 commands: help, settings, notes, timers, apps, files, web search,
  battery, disk, network address, volume, power actions and more.
- Optional one-command mode: `python main.py battery` runs one command and exits.
- Safety gates that are off by default: shutdown, restart, lock, file deletion
  and typing into other windows.
- A typed confirmation word (SHUTDOWN, DELETE and so on) for every action that
  changes the computer.
- An error log at `%APPDATA%\AllInOneAssistantPro\errors.log`, so a failure is
  never silent.
- `build_exe.bat` to turn the project into a Windows executable with PyInstaller.
- 112 automated tests covering the registry, the parser, settings, notes,
  timers, speech fallbacks, the command loop and every safety gate.

### Not in this version

- Microphone input. The command `mic` explains why.
- Automatic updates. The command `update` explains why.
- Any use of the mouse.
