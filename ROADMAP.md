# What is done, what is next, and what is not going to happen

This is the honest list. Something is only under "done" when it has been run,
not when it has been written.

## Done, and run

- A keyboard-first command prompt with 64 commands, spoken and printed.
- Plain sentences: "what is the time", "set a timer for ten minutes", "open
  notepad", and about fifty more phrasings.
- A settings screen driven by numbers, with spoken prompts.
- A voice that falls back: pywin32, pyttsx3, the Windows PowerShell voice, and
  text only when nothing else works.
- Timers that survive closing the window.
- Notes and a to-do list, kept in files on your own computer.
- A self-check (`doctor`) and a problem report (`report`).
- An update check that reads this project's releases and never installs.
- A local AI layer through Ollama, standard library only.
- A Windows installer, built and attached to every release by GitHub Actions.
- Skills: `propose` writes a candidate command into a staging folder, and one
  yes installs it, registers it and says how to use it. `skills install` does
  the same for a skill left in staging.
- Nine voice engines, five of them from programs already on the machine.
- A Linux job and a macOS job in the workflow that run the tests and build a
  single file, kept with the run.
- An `install` command that runs one installer file the person names, after
  showing the exact line, the size and the SHA-256 and asking for the word
  INSTALL each time.
- Five providers: GitHub Models by default, OpenRouter, Gemini, any
  OpenAI-compatible address, and local Ollama.
- A `models` view that groups generation models and speech models, with one
  line about each and a note when the list came from documentation.
- A `setup` command that walks through the one GitHub token, once.
- A model may run eight safe assistant commands from an answer, and nothing
  else.
- An optional `openclo` bridge that checks a separately installed OpenClaw
  gateway and hands it a task over its own loopback API.
- A one-line `model` command that says which model answers and whether that
  name is live or only documented.
- A documented set of function-key shortcuts that no screen reader claims.
- A `keys` view naming the page, the cost and the locality for every
  provider, and a remote-or-local label on every model.
- Five more optional local voices, none of them downloaded by the assistant.
- A model catalogue checked against current releases, with an unknown size
  marked unknown instead of guessed.
- A screen-reader setup guide per provider in docs/API-SETUP.md.
- A `doctor` check that runs the read-only model tools and reports them.
- A Windows setup wizard with a licence page, a privacy page and an
  uninstaller that keeps the person's data.
- A build matrix for x64, x86 and arm64 on Windows, Linux and macOS, with the
  architecture in every artifact name.
- NVIDIA's open Nemotron 3.5 family in the catalogue, and a `code` command
  that shows code and saves it without ever running it.
- A fallback so a failed model still answers a local question and offers a retry.
- A name of the person's choosing, used in the prompt, the greeting and the
  window title, and one first-run question about what they mostly do, which
  changes how a model is asked to answer and which commands `help` names first.
- A `listen` mode for spoken commands through the speech recognition Windows
  already has, opened only by typing `listen` and closed by saying "stop
  listening". The logic is tested here with a fake recogniser; it has not been
  run with a real microphone.
- An update check that opens the release page when there is something newer,
  and a README note that installing the newer setup over the old one keeps the
  person's settings.
- A what-is-new notice inside the assistant, read from this project's own
  CHANGELOG at the release tag, with copy, close and open-the-download-page as
  its only three choices.
- A single-file build that actually contains the command modules: the missing
  `--collect-submodules assistant` flag is what stopped every earlier
  installer from starting, and the flag is now in the workflow and in
  build_exe.bat.
- A setup that asks where the model runs, with the requirements of each model
  in memory, disk, GPU or NPU, and the provider named when it is remote.
- OpenClaw channels: listing them, and sending one message through one of them
  with the exact text and recipient shown before a typed yes.
- `openclo connect`: OpenClaw's own install command shown and run only on a
  yes, its gateway started only on a second yes, and the steps only the person
  can take (a Telegram bot token, WhatsApp QR pairing) named plainly.
- Both model routes offered wherever a model is needed, not only in setup.
- A "Check for updates" choice on the settings screen and on F8, so the check
  can be asked for by hand, and a fix for F7, F9 and F10 never firing on
  Windows.
- A real window with standard controls, a menu bar, Tab order, arrow-key lists
  and the settings inside it, with the console kept as a fallback.
- 574 automated tests, run on Linux and on Windows.

## Next

- More of Ollama's own abilities as commands: pulling a model, chat with
  history, and the rest of what the local API offers.
- More local voice engines besides Kokoro, each with a clear "not installed"
  line.
- A Linux build and a macOS build from the same workflow.
- Hearing a real microphone. `listen` is written and tested against a fake
  recogniser; it needs a run on a real Windows machine before the words
  "spoken commands work" can be said.
- Wake-word listening, which would mean a microphone that is always on. Not
  until `listen` has been used and trusted, and not by default even then.


## Not going to happen

- An assistant that rewrites its own source and runs it. An assistant that can
  change itself cannot be checked by the person relying on it. If something is
  wrong, `report` collects what a maintainer needs and you decide what changes.
- Downloading code and running it automatically.
- Anything that spends money, sends messages to other people, or changes a
  setting on a website, without you asking for that exact thing.
- Booking, buying, emailing or filling forms on websites. This is a local
  console program with no browser session and no logged-in accounts. An
  assistant that books a ticket or sends mail on its own is a different system
  with different safety, and pretending this one can do it would be a story.
- An Android application. This is a Python program for a desktop; a phone
  assistant would be a different program with a different interface, and
  calling this one portable would be a story rather than a fact.
- A promise that the Windows-only parts work. They are written carefully and
  the test suite runs on Windows, but nobody has yet used the voice, the
  battery reading, the volume keys or the installer on a real Windows machine
  and said so.
