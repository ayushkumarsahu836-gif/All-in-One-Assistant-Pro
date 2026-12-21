# All-in-One Assistant Pro

An assistant you talk to with your keyboard. You type a command, press Enter,
and it answers out loud and on the screen at the same time.

It is written in Python, it is free, and it is meant to be changed by the
people who use it.

## Why it exists

A screen reader makes a computer usable. This project tries to make it
quicker. Instead of hunting through menus for the battery level, the time, a
timer, a folder or a program, you type one short word and hear the answer.

Everything works from the keyboard. Nothing needs a mouse. Nothing needs you
to see the screen.

## What it does today

- Answers out loud through the Windows voice, and prints the same words so
  NVDA or JAWS can read them.
- 35 commands: help, notes, timers, opening programs, listing folders,
  searching the web, battery, disk space, network address, volume, and
  carefully guarded power actions.
- `help` is built from the code, so it cannot drift out of date with the
  commands.
- When something is missing, the command says what is missing instead of
  failing quietly.
- When a command crashes, the assistant stays open, says what happened, and
  writes the details to a log file.
- Anything destructive is off until you turn it on, and even then it asks for
  a typed word.

## What is tested, and what is not tested yet

Read this part before you trust the assistant with anything.

### Tested, and passing

112 automated tests, run with Python 3.10.12 on Linux:

- the command registry: adding, aliases, duplicate protection, suggestions
- the line parser, including Windows paths with backslashes and quoted words
- settings: safe defaults, validation, saving, recovery from a broken file
- notes: add, list, show, delete, clear
- timers: reading "10", "90s", "1h30m", counting down, cancelling
- speech: the queue, the text fallback when no voice exists, and a voice that
  fails halfway
- every one of the 35 commands answers with words and does not crash when run
  with no arguments
- every safety gate: delete, shutdown, restart, lock and typing are refused by
  default, and each one asks for its typed word before it acts
- the command loop: a blank line, an unknown command, an unreadable quotation
  mark, a command that throws an exception, and Control C pressed once and
  twice

### Not tested yet

The project was built and tested on Linux, because that is the machine it was
written on. The Windows-only parts are written carefully but have never been
run on Windows:

- the Windows voice: SAPI through pywin32, and the PowerShell fallback
- opening programs: Notepad, Calculator, Word, Excel, PowerPoint, Task Manager,
  Windows Settings
- the battery level on Windows
- the volume keys
- shutdown, restart and lock
- typing into another window
- deleting a file to the Recycle Bin
- the .exe that build_exe.bat produces

If one of these does not work, open an issue. Say the command you typed and
the words you got back. That is enough to start.

## What you need

- Windows 10 or Windows 11
- Python 3.9 or newer. Version 3.11 or 3.12 is a good choice. Only 3.10 has
  been tested.
- A screen reader if you want one: NVDA or JAWS. The assistant prints every
  answer, so the screen reader reads it.
- No other package is needed. Optional extras add battery details, Recycle Bin
  deletion and typing.

## Install, step by step, with no mouse

1. Download the project. On the GitHub page press the Code button and choose
   Download ZIP.
2. Open the folder where the zip was saved. Press the Windows key, type
   Downloads, press Enter.
3. Select the zip file, press the Context Menu key (between the right Windows
   key and the right Control key), choose Extract All, press Enter, press Enter
   again.
4. Install Python if it is not there. Download it from python.org, run the
   installer, and on the first screen press Space on "Add python.exe to PATH",
   then choose Install Now.
5. Open a Command Prompt. Press the Windows key, type cmd, press Enter.
   If you have just installed Python, open a new Command Prompt so it is found.
6. Check Python. Type one of these and press Enter:

       python --version

   If that says "not recognized", use this instead:

       py -3 --version

7. Go into the project folder. For example:

       cd %USERPROFILE%\Downloads\All-in-One-Assistant-Pro

   If you extracted somewhere else, type cd, a space, and that path.
8. Start it:

       python main.py

   or, if python is not on the PATH:

       py -3 main.py

9. You will hear: "All in One Assistant Pro is ready. Type help for the
   command list, or exit to quit."

Next time you can start it with run.bat in the project folder, which finds
Python for you.

## How to use it

Type a command, press Enter. For example:

- `time` reads the date and the time
- `timer 10 tea` sets a ten minute timer that speaks when it ends
- `note add call the trainer on Monday`
- `help` lists every command
- `exit` closes the assistant

One command at a time, without the prompt:

    python main.py battery

The voice:

- `speak off` prints answers without speaking them
- `speak on` turns the voice back on
- `bolo this is a test` speaks any words you type
- `version` tells you which voice is in use

### If you hear everything twice

Your screen reader reads the console, and the assistant speaks the same words.
Some people like that, some do not. To keep only the screen reader, type
`speak off`. To keep only the assistant's voice, tell NVDA to stop reading new
console output. Either way the words stay on the screen.

### Long answers

Answers longer than about 700 characters are spoken only in part, and the
voice ends with "The rest of the answer is on the screen". The full text is
always printed.

## The command list

### Apps

- `app <name>`
  Opens a program by name, for example app notepad.
  Also: `openapp`, `start`

- `apps`
  Lists the programs this assistant can open.
  Also: `programs`

- `browser`
  Opens the web browser.

- `calculator`
  Opens Calculator.

- `excel`
  Opens Microsoft Excel.

- `notepad`
  Opens Notepad.

- `open <path or web address>`
  Opens a folder, a file or a web address in the usual program.
  Also: `kholo`

- `powerpoint`
  Opens Microsoft PowerPoint.

- `taskmanager`
  Opens Task Manager.

- `word`
  Opens Microsoft Word.

### Files

- `delete <path to one file>`
  Moves one file to the Recycle Bin. Off by default.
  Also: `remove`

- `files [folder]`
  Lists what is in a folder, or in your home folder.
  Also: `dir`, `ls`

- `find <part of the name> [folder]`
  Finds files by part of their name.
  Also: `khojo`

### Help

- `exit`
  Closes the assistant.
  Also: `quit`, `bye`, `band`

- `help [command | all]`
  Lists every command, or explains one command.
  Also: `commands`, `?`

- `version`
  Shows the version, the voice in use and where the settings live.
  Also: `about`

### Not-yet

- `mic`
  Explains why the microphone is not on yet.
  Also: `microphone`, `voiceinput`

- `update`
  Explains why automatic updates are off.
  Also: `upgrade`

### Notes

- `note add <text> | note list | note show <n> | note delete <n> | note clear`
  Adds a note, lists notes, shows or deletes one: note add milk
  Also: `notes`, `yaad`

### Power

- `lock`
  Locks the screen. Off by default.
  Also: `lockpc`

- `restart`
  Restarts the computer, after a typed confirmation. Off by default.
  Also: `reboot`

- `shutdown`
  Shuts the computer down, after a typed confirmation. Off by default.
  Also: `poweroff`

### Settings

- `settings [set <name> <value>]`
  Shows the settings, or changes one: settings set allow_file_delete yes
  Also: `config`

- `speak [on | off]`
  Turns the voice on or off, or shows whether it is on.
  Also: `voice`

### System

- `battery`
  Reads out the battery level.
  Also: `charge`

- `disk`
  Shows how much space is free on the drive that holds your files.
  Also: `storage`, `space`

- `ip`
  Shows this computer's address on the local network.
  Also: `ipaddress`, `network`

- `time`
  Reads out the date and the time.
  Also: `date`, `samay`

- `volume [up | down | mute]`
  Turns the sound up, down or off, a few steps at a time.
  Also: `sound`, `awaaz`

### Timers

- `canceltimer <number>`
  Cancels one timer by its number.
  Also: `stoptimer`

- `timer <minutes | 90s | 1h30m> [label]`
  Starts a countdown that speaks when it ends. Minutes by default.
  Also: `countdown`

- `timers`
  Lists the timers that are still running.

### Voice

- `bolo <text>`
  Speaks the words you type, so you can test the voice.
  Also: `say`, `speaktext`

- `type <text>`
  Types text into the window that has focus. Off by default.
  Also: `typeinto`

### Web

- `search <words>`
  Searches the web in your browser.
  Also: `google`, `dhundo`

Total: 35 commands.

## Safety: what is off by default

Off until you turn it on, and each still asks for a typed word:

- `shutdown`, `restart`, `lock`. Turn them on with
  `settings set allow_power_actions yes`, then type SHUTDOWN, RESTART or LOCK
  to confirm.
- `delete`. Turn it on with `settings set allow_file_delete yes`. It deletes
  one file at a time, never a folder, never a Windows system folder, and it
  needs the send2trash package so the file goes to the Recycle Bin instead of
  vanishing.
- `type`. Turn it on with `settings set allow_typing yes`. It types into
  whichever window has focus, so it asks first.

Never enabled in this version:

- The microphone. The command `mic` explains why: an always-listening
  microphone can mishear one word and run the wrong command, and that is not
  safe to ship before the command list has been tested on Windows.
- Automatic updates. The command `update` explains why: this version never
  downloads or replaces anything by itself.

Settings live in `%APPDATA%\AllInOneAssistantPro\config.json`. Notes live
beside them in `notes.json`. Nothing is sent anywhere.

## Making a Windows .exe

An exe has to be built on Windows, so this is a job for your own laptop.

1. Install Python (see above).
2. Open a Command Prompt in the project folder.
3. Run:

       build_exe.bat

   It installs PyInstaller, builds the exe and tells you where it is:
   `dist\All-in-One-Assistant-Pro.exe`.
4. Or do the same by hand:

       py -3 -m pip install --upgrade pyinstaller
       py -3 -m PyInstaller --noconfirm --clean --onefile --name All-in-One-Assistant-Pro --console main.py

Notes:

- The exe contains only what is installed in that Python. Install psutil and
  send2trash first if you want battery details and Recycle Bin deletion inside
  the exe.
- A one-file exe takes a few seconds on its first start while it unpacks
  itself. That is normal.
- The exe has not been built or run here. If it fails, the console window
  shows why; put that text in an issue.

## Running the tests

    python -m unittest discover -s tests -t . -v

112 tests. They need no Windows, no network and no extra packages. One test is
skipped when send2trash is already installed, because it checks the message
shown when that package is missing.

## Troubleshooting

- `python` is not recognized. Install Python and tick "Add python.exe to
  PATH", then open a new Command Prompt. Or type `py -3 main.py`.
- No voice, only text. Type `version`. If it says Voice: none, Windows had no
  voice to offer. Look in Settings, Time and Language, Speech. Text output
  still works.
- A command says it needs Windows. That command is Windows only, and this copy
  is running on another system.
- A command failed. The answer says so, and the details are in
  `%APPDATA%\AllInOneAssistantPro\errors.log`.
- Nothing happened at all. Every command answers something. If the window
  stays quiet, it may have lost focus: press Alt+Tab.

## Project layout

- `main.py` starts the assistant.
- `assistant/cli.py` is the prompt, the loop and the error handling.
- `assistant/registry.py` is where commands are declared.
- `assistant/speech.py` is the voice and its fallbacks.
- `assistant/commands/` holds the commands, one module per area.
- `tests/` holds the automated tests.
- `tools/make_command_list.py` rebuilds the command list above.
- `docs/` holds the testing notes and the publishing steps.
- `build_exe.bat` makes a Windows exe.

## Contributing

Yes please. See CONTRIBUTING.md. Bug reports are as welcome as code, especially
from Windows users and screen reader users.

## Licence

MIT. See LICENSE. Use it, change it, share it.
