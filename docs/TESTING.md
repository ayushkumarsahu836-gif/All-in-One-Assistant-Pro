# Testing notes

This file says exactly what has been run, what has not, and how to check the
untested parts on a Windows machine.

## What was run

Environment: Linux, Python 3.10.12. No Windows, no screen reader, no optional
packages needed.

    python -m unittest discover -s tests -t . -v

Result: 112 tests, all passing. One test is skipped when the send2trash
package happens to be installed, because that test checks the message shown
when the package is missing.

### What the tests cover

- Registry and line parser, in `tests/test_registry.py`: adding a command,
  aliases, duplicate names, alias clashes, suggestions, grouping, quoted
  words, Windows paths with backslashes, unreadable quotes.
- Settings, in `tests/test_config.py`: safe defaults, range checks, saving,
  a broken file, unknown keys.
- Notes, in `tests/test_config.py`: add, list, show, delete, clear, broken
  file.
- Speech, in `tests/test_speech.py`: queue order, trimming, no voice, a voice
  that raises, waiting for the queue to finish.
- Timers, in `tests/test_timers.py`: duration parsing, wording, firing,
  cancelling.
- Commands, in `tests/test_commands.py`: every command answers, help lists
  everything, and every safety gate refuses by default.
- The loop, in `tests/test_cli.py`: blank lines, unknown commands, exceptions,
  exit, one-command mode, and Control C pressed once and twice.

The commands test is the important one. It runs all 35 commands with no
arguments and fails if any of them raises an exception or answers with
nothing. That is how "no silent failures" is enforced.

## What has not been run

Everything below needs Windows. None of it has been executed:

1. The Windows voice. Two paths exist: SAPI through pywin32, and the
   PowerShell fallback using System.Speech.
2. Opening programs: `notepad`, `calculator`, `word`, `excel`, `powerpoint`,
   `taskmanager`, `browser`, and `app <name>`.
3. `battery` on Windows. The PowerShell branch reads Win32_Battery.
4. `volume up`, `volume down`, `volume mute`. These press the Windows media
   keys through user32 keybd_event.
5. `shutdown`, `restart`, `lock` after enabling them.
6. `delete` with send2trash, moving a real file to the Recycle Bin.
7. `type` with pyautogui.
8. The exe from `build_exe.bat`.

The code paths are written to fail with words rather than exceptions, and the
tests prove that on Linux. They do not prove that Windows does what the code
asks.

## How to check the Windows parts, in order

Do these in order, because each one tells you whether the next will work.

1. Start it: `python main.py`. You should hear the greeting. If you hear
   nothing but see text, type `version` and read the Voice line.
2. `bolo testing one two three`. This tests the voice on its own, with no
   other machinery.
3. `version`. It names the voice: windows-sapi, pyttsx3, windows-powershell,
   or none.
4. `time`, `disk`, `ip`. These use nothing Windows-specific and should work
   anywhere.
5. `battery`. If it says it could not read the battery, install psutil
   (`pip install psutil`) and try again.
6. `notepad`, then `calculator`. If they do not open, note the exact message.
7. `volume up`. Listen for a change in the Windows volume.
8. `settings set allow_power_actions yes`, then `lock`, then type LOCK. Make
   sure you can sign back in before testing `shutdown` and `restart`.
9. `pip install send2trash`, `settings set allow_file_delete yes`, then
   `delete` a throwaway file and confirm it is in the Recycle Bin.
10. `build_exe.bat`, then run `dist\All-In-One-Assistant-Pro.exe` and repeat
    steps 1 to 4 on the exe.

Write down the command, the words you heard, and what happened. That is a
complete bug report.
