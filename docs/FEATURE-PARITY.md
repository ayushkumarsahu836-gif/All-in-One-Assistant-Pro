# Feature parity list

Every option and feature in this app must exist in the app on every
operating system: Windows, macOS, Linux and Android. Only the
architecture, the structure and the code differ; what a person can do
must not. This file is that list, generated from the Windows app at
version 8.0.0 by `tools/make_parity.py`, so it is never a
description of an older build.

A platform app is at parity when every command below exists there with
the same meaning, and every capability below behaves the same way. The
words may be adapted to the platform; the outcomes may not.

## Commands (113)

### ai

- `aimodel` - Shows which provider and model the assistant would use, and whether the key is set.
  Aliases: aistatus, provider.
- `ask <question>` - Asks the model you chose, and speaks the answer.
  Aliases: question, poocho.
  Example: `ask what is a good way to practise typing`.
- `chat <message> | chat clear` - Talks with the model, remembering the conversation: chat how do I ...
  Aliases: talk, baat.
  Example: `chat how do I practise typing`.
- `code <what the code should do>` - Asks the model for code, shows it, and offers to save it to a file. It is never run.
  Aliases: writecode, generate.
  Example: `code a Python function that reverses a string`.
- `download [model name]` - Downloads a model, sets it up by itself, and says whether it answers.
  Aliases: downloadmodel, getmodel.
  Example: `download llama3.2:1b`.
- `keys` - Lists, for each provider, the page a key comes from, what it costs, and whether the model runs remotely or here.
  Aliases: keypages, wherekeys.
- `model` - Says which provider and model would answer, and whether that name was confirmed live or only read in the docs.
  Aliases: whichmodel, currentmodel.
- `models` - Lists what each model is for: the generation models from the provider, and the speech models on this machine.
  Aliases: aimodels, llms.
- `openclo [connect | ask <task> | channels | send <channel> <who> <text>]` - Checks OpenClaw, connects it, hands it a task, lists its channels, or sends a message.
  Aliases: openclaw, claw.
  Example: `openclo ask what is on my calendar tomorrow`.
- `plan <what you want done>` - Turns one instruction into a short list of steps, shows the plan, and runs it on a yes.
  Aliases: steps, chain.
  Example: `plan open chrome and tell me the weather and the time`.
- `pull <model name>` - Downloads a model onto this computer. Only for the local provider, and it asks first.
  Aliases: pullmodel.
  Example: `pull llama3.2`.
- `setup [again | ollama]` - Chooses where the model runs and sets it up: a small one here, or a provider with a key.
  Aliases: firstrun, getstarted.
  Example: `setup`.
- `use [light | heavy | download | api] [model name]` - Chooses a light model or a heavy one, and sends it where it can actually run.
  Aliases: weight, pick.
  Example: `use api gemma3:4b`.
### apps

- `app <name>` - Opens a program by name, for example app notepad.
  Aliases: openapp, start.
  Example: `app word`.
- `appnote add <app> <text> | appnote list | appnote remove <app> [n] | appnote clear` - Keeps instructions for one app only, followed while that app is in front.
  Aliases: appnotes.
  Example: `appnote add notepad sign with Best, Sam`.
- `apps` - Lists the programs this assistant can open.
  Aliases: programs.
- `browser` - Opens the web browser.
- `calculator` - Opens Calculator.
- `excel` - Opens Microsoft Excel.
- `install <path to the installer>` - Runs an installer file you name, after showing exactly what it will run and asking each time.
  Aliases: installer.
  Example: `install C:\Users\you\Downloads\thing-setup.exe`.
- `notepad` - Opens Notepad.
- `open <path, web address or program>` - Opens a folder, a file, a web address or a program by name.
  Aliases: kholo.
  Example: `open "C:\Users\Me\Documents"`.
- `powerpoint` - Opens Microsoft PowerPoint.
- `taskmanager` - Opens Task Manager.
- `word` - Opens Microsoft Word.
### everyday

- `convert <number> <from> to <to>` - Converts a number between units, or a temperature between scales.
  Aliases: conversion.
  Example: `convert 10 km to miles`.
- `faster` - Makes the voice speak more quickly, a step at a time.
  Aliases: speakfaster, speedspeech.
  Example: `faster`.
- `percent <n> of <m>  |  percent <n> out of <m>` - Works out a percentage of a number, or what percentage one number is of another.
  Aliases: percentage.
  Example: `percent 15 of 2400`.
- `random [coin | dice | <one> or <another> ...]` - Flips a coin, rolls a die, or picks one of the things you list.
  Aliases: dice, coin.
  Example: `pick tea or coffee`.
- `slower` - Makes the voice speak more slowly, a step at a time.
  Aliases: speakslower, slowspeech.
  Example: `slower`.
- `spell <word>` - Says a word letter by letter, so a word you cannot see can be checked.
  Aliases: spelling.
  Example: `spell necessary`.
- `until <date>` - Says how many days there are between today and a date, or between two dates.
  Aliases: daysuntil, howlong.
  Example: `until 23 january`.
- `worldtime <city>` - Says the time in another city, and how far ahead or behind it is.
  Aliases: clock, timein.
  Example: `worldtime london`.
### files

- `delete <path to one file>` - Moves one file to the Recycle Bin. Off by default.
  Aliases: remove.
  Example: `delete "C:\Users\Me\Downloads\old.txt"`.
- `files [folder]` - Lists what is in a folder, or in your home folder.
  Aliases: dir, ls.
  Example: `files Downloads`.
- `find <part of the name> [folder]` - Finds files by part of their name.
  Aliases: khojo.
  Example: `find invoice Documents`.
- `folder <name>` - Opens a folder you name, or says which folders are there.
  Aliases: opendir.
  Example: `folder downloads`.
### help

- `doctor` - Checks what works on this machine, and what to install.
  Aliases: checkup, selftest.
  Example: `doctor`.
- `everything [group]` - Lists everything it can do, in groups, with the build each command arrived in.
  Aliases: inventory, allcommands.
  Example: `everything programs and windows`.
- `exit` - Closes the assistant.
  Aliases: quit, bye, band.
- `feedback` - How to report a problem or ask for something, with the address and the link.
  Aliases: contact.
- `help [command | all]` - Lists every command, or explains one command.
  Aliases: commands, ?.
  Example: `help battery`.
- `licence` - Shows the licence this program is released under. licence third shows the notices for the one module taken from another project.
  Aliases: license.
- `offline` - Says what still works with no internet, and what needs it.
  Aliases: offline?, no internet.
  Example: `offline`.
- `phrases` - Lists the sentences you can say instead of commands.
  Aliases: sentences, whatcanisay.
- `privacy` - Shows the privacy policy: what stays on this computer and what is sent away.
  Aliases: privacypolicy.
- `repeat` - Says the last answer again.
  Aliases: again, saythatagain.
- `report` - Builds a short report about a problem, ready to paste into a GitHub issue.
  Aliases: problem, bug, bugreport.
  Example: `report`.
- `sendlog` - Puts the log in one file on the Desktop, says the full path, and opens the folder with it selected. Nothing is sent anywhere, ever.
  Aliases: log, send log, sharelog.
  Example: `sendlog`.
- `shortcuts` - Lists the keyboard shortcuts that work in the prompt, and reads them aloud.
  Aliases: hotkeys.
- `version` - Shows the version, the voice in use and where the settings live.
  Aliases: about.
### notes

- `note add <text> | note list | note show <n> | note delete <n> | note clear` - Adds a note, lists notes, shows or deletes one: note add milk
  Aliases: notes, yaad.
  Example: `note add call the trainer on Monday`.
- `todo add <task> | todo list | todo done <n> | todo clear` - Adds to your to-do list, lists it, or marks one done: todo add call the trainer
  Aliases: task, tasks, kaam.
  Example: `todo add pay the electricity bill`.
### power

- `lock` - Locks the screen. Off by default.
  Aliases: lockpc.
- `restart` - Restarts the computer, after a typed confirmation. Off by default.
  Aliases: reboot.
- `shutdown` - Shuts the computer down, after a typed confirmation. Off by default.
  Aliases: poweroff.
### settings

- `apikey` - Opens the page where the chosen provider makes API keys, and says how to set one.
  Aliases: keypage, getkey.
- `intro` - Says who it is and what it does, in two sentences.
  Aliases: introduce, whoareyou, yourself.
  Example: `intro`.
- `menu` - Opens the settings screen: numbered choices, spoken prompts, keyboard only.
  Aliases: configure.
  Example: `menu`.
- `preview [language or voice]` - Speaks a short sample in a voice, so it can be heard before it is chosen.
  Aliases: sample, hear.
  Example: `preview hindi`.
- `role [student | developer | writer | researcher | general]` - Shows or changes what the assistant assumes you do, which changes how answers are written.
  Aliases: aboutme.
  Example: `role developer`.
- `settings [set <name> <value>]` - Shows the settings, or changes one: settings set allow_file_delete yes
  Aliases: config.
  Example: `settings set speech_rate 2`.
- `speak [on | off]` - Turns the voice on or off, or shows whether it is on.
  Aliases: voice.
- `stop` - Stops the voice at once, and leaves the words on the screen.
  Aliases: shutup, silence.
- `update [notes]` - Checks for a newer version, shows what changed, and installs nothing.
  Aliases: upgrade, updatecheck.
  Example: `update`.
- `voices` - Lists the voices this machine offers, and which voice engines are ready.
  Aliases: voicelist.
### skills

- `propose <what you want it to do>` - Asks the model to write a new skill, and shows it without running it.
  Aliases: newskill, writeskill.
  Example: `propose a command that tells me the day of the week in Hindi`.
- `skills [install <name> | remove <name> | fetch <address> | show <name> | run <name> | forget <name>]` - Lists the skills on this computer, and any waiting to be installed.
  Aliases: extensions, addons.
  Example: `skills fetch https://example.invalid/morning-brief.json`.
### system

- `battery` - Reads out the battery level.
  Aliases: charge.
- `brightness <up | down> [steps]` - Turns the screen brightness up or down.
  Example: `brightness down`.
- `clear` - Clears the screen and says so, so the next answer starts at the top.
  Aliases: cls, clearscreen.
- `clipboard` - Reads out what was last copied.
  Aliases: whatiscopied, readclipboard.
  Example: `clipboard`.
- `disk` - Shows how much space is free on the drive that holds your files.
  Aliases: storage, space.
- `ip` - Shows this computer's address on the local network.
  Aliases: ipaddress.
- `network` - Says whether this computer is on a network, its address, and the Wi-Fi name.
  Aliases: net.
- `processes` - Lists the programs using the most memory right now.
  Aliases: procs, running.
- `sleep` - Puts the computer to sleep.
  Aliases: hibernate.
- `time` - Reads out the date and the time.
  Aliases: date, samay.
- `today` - Reads out today's date and day of the week.
  Aliases: weekday, aaj.
- `volume [up | down | mute]` - Turns the sound up, down or off, a few steps at a time.
  Aliases: sound, awaaz.
- `wifi <on | off>` - Turns the wireless adapter on or off.
  Aliases: wireless.
  Example: `wifi off`.
### timers

- `canceltimer <number>` - Cancels one timer by its number.
  Aliases: stoptimer.
- `timer <minutes | 90s | 1h30m> [label]` - Starts a countdown that speaks when it ends. Minutes by default.
  Aliases: countdown.
  Example: `timer 10 tea`.
- `timers` - Lists the timers that are still running.
### tools

- `calc <expression>` - Works out a sum: calc 12 * 8 + 3
  Aliases: maths, calculate, sum.
  Example: `calc (12 + 8) * 3`.
- `count <text>` - Counts the words, characters and lines in what you type.
  Aliases: words, countwords.
  Example: `count this sentence has six words`.
### voice

- `bolo <text>` - Speaks the words you type, so you can test the voice.
  Aliases: say, speaktext.
  Example: `bolo this is a test`.
- `click <number or name>` - Clicks a control by its number from numbers, or by its name.
  Aliases: tap, choose.
  Example: `click 4`.
- `closewindow <window name>` - Closes the window with that name, after a yes.
  Aliases: closeapp.
  Example: `closewindow notepad`.
- `doubleclick <number or name>` - Double clicks a control by its number or name, which is how an item in a list is opened.
  Aliases: dblclick.
  Example: `doubleclick 4`.
- `front` - Says which window has focus, so you know where the next command acts.
  Aliases: infront, whichwindow.
  Example: `front`.
- `hearing [install | status]` - Says whether the hearing engine is installed, or installs its model.
  Aliases: installhearing.
  Example: `hearing install`.
- `keyboard <show | hide>` - Shows or hides the on-screen keyboard, for typing with the pointer.
  Aliases: osk.
  Example: `keyboard show`.
- `listen` - Listens for spoken commands until you stop it. Nothing listens unless you type this.
  Aliases: listening, microphone.
- `media <play | pause | next | previous | stop>` - Plays, pauses or skips what is playing, with the media keys.
  Aliases: playback.
  Example: `media next`.
- `mic` - Says whether spoken commands can work here, and how to start them.
  Aliases: voiceinput.
- `names [add <name> | remove <name> | reset]` - Lists the names the microphone is told to expect, or adds one to that list.
  Aliases: vocabulary.
  Example: `names add Unigram`.
- `numbers [hide]` - Numbers everything on screen, so anything can be chosen by saying its number.
  Aliases: shownumbers, shownumbershere.
  Example: `numbers`.
- `press <keys> [times]` - Presses keys in the window that has focus, for example press control s.
  Aliases: hotkey.
  Example: `press control s`.
- `readwindow` - Reads out the window that has focus: its title, then what is on it.
  Aliases: readout.
  Example: `readwindow`.
- `rightclick <number or name>` - Right clicks a control by its number or name, which opens its menu.
  Aliases: contextmenu.
  Example: `rightclick 4`.
- `screenshot [window]` - Takes a picture of the screen, or of the window in front, and says where it is.
  Aliases: screengrab.
  Example: `screenshot`.
- `scroll <up | down> [times]` - Scrolls the window that has focus, up or down.
  Example: `scroll down 3`.
- `switchto <window name>` - Brings the window with that name to the front.
  Aliases: switch, activate, focus.
  Example: `switchto notepad`.
- `tripleclick <number or name>` - Triple clicks a control by its number or name, which selects a whole line or paragraph.
  Aliases: threeclick.
  Example: `tripleclick 4`.
- `type <text>` - Types text into the window that has focus. Off by default.
  Aliases: typeinto.
- `typein <text>` - Types text and presses Enter, in one step, for a search box or a chat.
  Aliases: typeenter, typeandenter.
  Example: `typein weather in baripada`.
- `voiceaccess` - Lists the Voice Access words this assistant understands.
  Aliases: vacommands.
- `window <minimise | maximise | restore | snap left | snap right | task view | show desktop | switch>` - Minimises, maximises, restores, snaps, switches or shows the desktop.
  Aliases: windowaction.
  Example: `window snap left`.
### web

- `news` - Reads a few headlines, when you have turned news on.
  Aliases: headlines, samachar.
  Example: `news`.
- `place [place name]` - Says the place the weather uses for you, or sets it.
  Aliases: myplace.
  Example: `place Baripada`.
- `search <words>` - Searches the web in your browser.
  Aliases: google, dhundo.
  Example: `search weather in Bhubaneswar`.
- `weather [city]` - Says the weather now, for your place or one you name.
  Aliases: mausam, temperature.
  Example: `weather Bhubaneswar`.

## Capabilities

- **answer a question**: writes an answer to what he asked; changes nothing It only reads or adds, and says what it did.
- **hold a conversation**: keeps the last turns in chat.json so it can follow on It only reads or adds, and says what it did.
- **call a read command**: reads the time, the battery, the disk or finds a file, and the answer says so It only reads or adds, and says what it did.
- **call an add command**: saves a note or starts a timer he asked for; adds only It only reads or adds, and says what it did.
- **open a program or folder**: opens one of the known programs, or a folder by name It acts, so it needs permission.
- **write a skill file**: propose writes a candidate into the staging folder; it runs only after his yes It acts, so it needs permission.
- **hand work to OpenClaw**: sends the words he typed to a separately installed OpenClaw gateway It acts, so it needs permission.

## Behaviour every platform must match

- A model is reached two ways where both exist: downloaded and run on the
  device, or asked over an API. `models` states both, or says which one is
  missing, and `use download` / `use api` pick the route on purpose.
- A downloaded model that will not run is not a dead end: the app says it
  cannot run here, names the same model over the API, and moves there when
  a key is set.
- Every listed model is either wired and tried, or described plainly as
  what it is; a model is never called working because it is listed.
- Answers are spoken, in the person's language, and every screen is
  reachable with a screen reader and the keyboard alone.
- Settings live in one place, are readable one by one, and every change is
  confirmed out loud.
- Updates are checked in the app and installed from the app.
- On the phone, the Chatterbox API voice speaks if it is chosen in Settings and a fal.ai key is set; the downloaded Chatterbox cannot run on a phone, and says so.
