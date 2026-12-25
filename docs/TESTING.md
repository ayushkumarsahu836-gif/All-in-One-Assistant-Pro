# Testing notes

This file says exactly what has been run, what has not, and how to check the
untested parts on a Windows machine.

## What was run

Environment: Linux, Python 3.10.12. No Windows, no screen reader, no optional
packages needed.

    python -m unittest discover -s tests -t . -v

Result: the whole suite passes; the run prints the current number, so no count
is written down here where it could go stale. One test is skipped when the
send2trash package happens to be installed, because that test checks the
message shown when the package is missing.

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
- The sentence layer, in `tests/test_nlu.py`: plain questions, timers in
  words ("ten minutes", "half an hour", "an hour and a half"), opening
  programs and folders, search, notes, volume and voice, unknown sentences
  left alone, and a check that no destructive command can be reached from a
  sentence.
- The settings screen, in `tests/test_menu.py`: every numbered choice, saving
  to the file, an out-of-range speed, an empty answer, a machine with no voice
  list, and choosing a voice from a list.
- The update check, in `tests/test_updates.py`: newer, newest, no release yet,
  offline, an unreadable answer, a 404 and a 500 from GitHub, and version
  comparison. The network is replaced in every test, so the suite still runs
  with no connection.
- Timers that survive a restart, in `tests/test_timer_restore.py`: written
  down when started, removed when cancelled, picked up again, reported when
  they finished while the assistant was closed, the next number after a
  restore, a broken file ignored, and a restored timer that really fires.
- The self-check, in `tests/test_doctor.py`: every line of the report, a voice
  that is missing, a settings folder that cannot be written, GitHub
  unreachable, no release yet, and a reachable GitHub with a version.
- Repeating, in `tests/test_repeat.py`: nothing to repeat, repeating the last
  answer, repeating twice without losing the original, and every sentence in
  the `phrases` list being understood.
- Code formats and explanations, in `tests/test_ai.py`: the extension he names
  is used, Enter means txt, a basic explanation comes from the model and says
  so, no explanation means no second request, and code that would create a file
  does not create one because nothing is executed.
- No dead ends and code, in `tests/test_ai.py`: a failed model still answers a
  local question and offers a retry, a failed model with nothing local says how
  to retry, code is shown and saved to a path, Enter alone saves nothing, and an
  existing file is not replaced without a yes. `setup ollama` prints the steps
  and installs nothing.
- The name, the role and the greeting, in `tests/test_roles.py`: the default
  name, a chosen name in the prompt, the greeting and the window title, the
  numbered role question, a number or a name choosing the role, an empty answer
  choosing general, the question not being asked twice, the role line reaching
  the model, and `help` naming the commands worth starting with for a role.
- Spoken commands, in `tests/test_roles.py`: `listen` refusing plainly where
  there is no Windows speech recognition, the microphone announced when it
  opens, what was heard repeated before anything runs, a phrase that is not a
  command, an empty phrase, every stop phrase, and a microphone that never
  answers closing after three tries. No real microphone was opened.
- Where the model runs, in `tests/test_setup.py`: both routes named with their
  key pages, a small local model chosen and saved without downloading anything,
  the provider route asking for a key, an empty answer changing nothing, a small
  machine never being a dead end, and the remote route appearing in `ask` and
  `code` when no model is set.
- The what-is-new notice, in `tests/test_updates.py`: the right changelog
  section, Markdown turned into words, notes that cannot be read, a release with
  no entry, the notice not returning in a session once closed, `update notes`
  showing it again, the three choices, copying, a copy that fails, and the
  download page opening only when chosen.
- OpenClaw channels and connecting, in `tests/test_openclo.py`: the documented
  channel list, the channel list read from OpenClaw's own answer, a send refused
  for a channel OpenClaw does not list, the exact arguments handed to
  `openclaw message send` with no shell, a queued delivery not called a failure,
  nothing sent without a yes, the install line shown and not run without a yes,
  the installer run once on a yes, and the gateway start needing its own yes.
- The window, in `tests/test_window.py`: the answer area, the command field and
  the buttons are labelled and named, a typed command answers in the window, the
  menu carries Ctrl+U, Ctrl+, and F1, every settings control has an accessible
  name, Tab reaches them in the documented order, the role is a list saved as a
  word, the name is a text field, and `--console` and a command on the command
  line both stay in the console. These run headless with Qt's offscreen
  platform, so no screen is needed; what they cannot show is how a screen
  reader announces the controls on Windows.
- The build matrix, in `tests/test_workflow.py`: every runner is asked for,
  every artifact name carries its architecture, the `.deb` is built, and a cell
  that cannot build is allowed to fail instead of being faked.
- The setup program, in `tests/test_workflow.py`: the licence page, the privacy
  page and PRIVACY.md, the version in the title, every wizard page enabled, the
  desktop icon and the launch entry, no custom pages, no silent default, and an
  uninstall list that never names the person's data folder.
- The tool self-check, in `tests/test_shortcuts.py`: the read-only tools are
  really run and return words, `doctor` reports them, and the models view says
  no voice engine needs a key.
- The verified model names, in `tests/test_ai.py`: Gemma 4 is listed by its own
  model card names, Muse Glimmer 1.5 carries its documented memory need, Gemini
  carries the current model codes, an unknown size says unknown instead of
  guessing, and GitHub Models lists nothing when no name was confirmed.
- Key pages and locality, in `tests/test_ai.py`: every provider has a page, a
  cost and a where, only Ollama is local, every model line starts with
  `[remote]` or `[local]`, a model that cannot run on a small laptop says so,
  a local model that fits says what it needs, and every local option names what
  to install and how much memory and disk it takes.
- Shortcuts and the model line, in `tests/test_shortcuts.py`: the keys are the
  documented ones, they are unmodified function keys only, the list says why,
  F2 repeats, F3 stops, F5 clears, F10 quits, a key with no command is ignored,
  reading keys is skipped when there is no terminal, and `model` says live,
  unconfirmed, documented or nothing chosen. No real keypress was sent: the loop
  was driven with the key names it reads.
- The OpenClaw bridge, in `tests/test_openclo.py`: nothing installed is reported
  as not found with the documentation link, a reachable gateway is reported with
  the models it lists, a closed port is not answering, a fake `openclaw` program
  on the path is found and its version read, no token means nothing is sent, a
  task reaches the gateway's `/v1/chat/completions` with the bearer token and
  the answer comes back, a refused token is a plain message, a gateway that is
  not running says how to start it, and the source only names OpenClaw's own
  documented install lines and talks to nothing but the loopback address and
  openclaw.ai. No real OpenClaw was installed or
  contacted.
- The model's own commands, in `tests/test_ai.py`: the allowlist contains only
  the eight safe names, nothing destructive is reachable from it, an unknown
  tool is refused, arguments become a command line, the runner really runs a
  command and really adds a note, the tools are offered to the model in the
  request, a fake model's tool call is run and its words go back to the model,
  a model that only asks for tools gives up, the allowance can be switched off,
  and the local provider is never given the list.
- `setup` and `models`, in `tests/test_ai.py`: the token page and the one-line
  command are shown, a pasted token is saved and masked, Enter alone saves
  nothing, an existing token is not asked for again, `setup again` does go
  through it, and the model list falls back to the documented names with a note
  saying where the list came from.
- The two newer providers, in `tests/test_ai.py`: their addresses, their setup
  lines and where each key comes from, the key arriving as a bearer token at a
  fake server, a refused key being a plain message, and the key staying masked
  in the status. No real OpenRouter or Gemini request was made.
- The AI layer, in `tests/test_ai.py`, against a fake provider this suite starts
  on 127.0.0.1 that speaks the OpenAI-compatible addresses: an answer coming
  back, the key going out as a bearer token, a refused key (401), a missing
  model (404), a provider that never answers, an answer that is not JSON, an
  empty answer, a missing key, the local provider's own addresses, key masking,
  chat history and `chat clear`, and `pull` refusing for a remote provider.
  This proves the request, the headers, the JSON and the failure paths. It
  proves nothing about GitHub Models or a real model's answers.
- The everyday tools, in `tests/test_tools.py`: counting, arithmetic with its
  refusals (letters, unclosed brackets, dividing by zero, a huge power), the
  folder names, the process list, the network lines, the day, and the to-do
  list as its own file.
- The settings screen additions, in `tests/test_menu.py`: the engine list, an
  engine that is not ready, choosing an engine, the model list from the
  server, no model list, and the server address check.
- `install`, in `tests/test_install.py`: what line it would run for each kind
  of file, that a Windows installer is refused on Linux, that a disk image, an
  archive, an empty file, a folder, a missing file and anything in the skills
  staging folder are refused with a reason, that a plain yes is not enough and
  the word INSTALL is asked for every time, that a failing installer's code and
  output are shown, and that nothing in the command goes through a shell. A
  small shell script stands in for a real installer: no real installer is run.
- Chatterbox, in `tests/test_chatterbox.py`: the two engines are in the list and
  are never chosen automatically, the language codes (hi, Hindi, hi-IN), the
  300-character split for the hosted service including a Hindi sentence split on
  the danda, the missing-package and missing-key messages, a refused key, no
  network, an answer with no audio, and the memory guard below 3.5 GB. The
  weights were downloaded (3.21 GB) and the package installed, but no sound was
  produced: this build machine has 1.9 GB of memory, which the guard now reports
  instead of being killed while loading.
- The voice engines that come from other programs, in
  `tests/test_voice_engines.py`: small fake programs on the path stand in for
  `espeak-ng`, `spd-say`, `say` and `piper`, so the tests prove the assistant
  finds the program, hands over the sentence as an argument or on standard
  input, keeps shell characters as plain words, reports a failing program with
  its reason, gives up on one that never finishes, and falls back to another
  engine when the chosen one is missing. No real voice engine is installed
  here and no sound is played.
- Skills, in `tests/test_skills.py`: reading a candidate's header without
  running it, a bad name, an enormous file, a risky import being pointed out,
  code being taken out of a fenced answer, staging that never lands in the live
  folder, installing, removing, a broken file being skipped, the plain
  description, a skill never being allowed to take over a real command, and the
  one-approval flow: one yes installs, registers the command in the same
  session, answers it straight away, says in one line what was added and how to
  use it, and a removal takes it out of the list at once.
- The loop, in `tests/test_cli.py`: blank lines, unknown commands, exceptions,
  exit, one-command mode, and Control C pressed once and twice.

The commands test is the important one. It runs all 61 commands with no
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
9. The installer from `installer/All-in-One-Assistant-Pro.iss`, and the
   installed program starting.
10. Choosing a voice by name: `voices`, then `menu`, then 2. The list comes
    from PowerShell, and the chosen name is passed to the Windows voice.
11. `update` on Windows. The reading of GitHub's answer is tested here with a
    replaced network, but the request itself has only been made from Linux.
12. `doctor` on Windows. Every line is tested here with the real checks, but
    the voice line can only say something useful where a voice exists.
13. `ask` against GitHub Models or any real provider. The client is tested here
    against a fake server, but no real model has answered and no real key has
    been used.
14. The Kokoro voice engine, which has never run anywhere.
15. `processes` on Windows (tasklist) and `network` on Windows (netsh). Only
    the Linux paths have run.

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
10. `build_exe.bat`, then run `dist\All-in-One-Assistant-Pro.exe` and repeat
    steps 1 to 4 on the exe.
11. `voices`, then `menu`, then 2, and choose a different voice. Say something
    with `bolo` and listen for the change.
12. `update`. With a connection it should answer in one sentence. With the
    network off it should say it could not check, without a long pause.
13. The installer: download it from the releases page, install it, and start
    it from the Start Menu. Then uninstall it.

Write down the command, the words you heard, and what happened. That is a
complete bug report.
