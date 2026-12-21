# Changelog

All notable changes to this project are written here.
The format follows Keep a Changelog, and the version numbers follow
Semantic Versioning.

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
