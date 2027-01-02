# Every command

Generated from the code with `python tools/make_command_list.py`.

### Ai

- `aimodel`
  Shows which provider and model the assistant would use, and whether the key is set.
  Also: `aistatus`, `provider`

- `ask <question>`
  Asks the model you chose, and speaks the answer.
  Also: `question`, `poocho`

- `chat <message> | chat clear`
  Talks with the model, remembering the conversation: chat how do I ...
  Also: `talk`, `baat`

- `code <what the code should do>`
  Asks the model for code, shows it, and offers to save it to a file. It is never run.
  Also: `writecode`, `generate`

- `download [model name]`
  Downloads a model, sets it up by itself, and says whether it answers.
  Also: `downloadmodel`, `getmodel`

- `keys`
  Lists, for each provider, the page a key comes from, what it costs, and whether the model runs remotely or here.
  Also: `keypages`, `wherekeys`

- `model`
  Says which provider and model would answer, and whether that name was confirmed live or only read in the docs.
  Also: `whichmodel`, `currentmodel`

- `models`
  Lists what each model is for: the generation models from the provider, and the speech models on this machine.
  Also: `aimodels`, `llms`

- `openclo [connect | ask <task> | channels | send <channel> <who> <text>]`
  Checks OpenClaw, connects it, hands it a task, lists its channels, or sends a message.
  Also: `openclaw`, `claw`

- `plan <what you want done>`
  Turns one instruction into a short list of steps, shows the plan, and runs it on a yes.
  Also: `steps`, `chain`

- `pull <model name>`
  Downloads a model onto this computer. Only for the local provider, and it asks first.
  Also: `pullmodel`

- `setup [again | ollama]`
  Chooses where the model runs and sets it up: a small one here, or a provider with a key.
  Also: `firstrun`, `getstarted`

- `use [light | heavy | download | api] [model name]`
  Chooses a light model or a heavy one, and sends it where it can actually run.
  Also: `weight`, `pick`

### Apps

- `app <name>`
  Opens a program by name, for example app notepad.
  Also: `openapp`, `start`

- `appnote add <app> <text> | appnote list | appnote remove <app> [n] | appnote clear`
  Keeps instructions for one app only, followed while that app is in front.
  Also: `appnotes`

- `apps`
  Lists the programs this assistant can open.
  Also: `programs`

- `browser`
  Opens the web browser.

- `calculator`
  Opens Calculator.

- `excel`
  Opens Microsoft Excel.

- `install <path to the installer>`
  Runs an installer file you name, after showing exactly what it will run and asking each time.
  Also: `installer`

- `notepad`
  Opens Notepad.

- `open <path, web address or program>`
  Opens a folder, a file, a web address or a program by name.
  Also: `kholo`

- `powerpoint`
  Opens Microsoft PowerPoint.

- `taskmanager`
  Opens Task Manager.

- `word`
  Opens Microsoft Word.

### Everyday

- `convert <number> <from> to <to>`
  Converts a number between units, or a temperature between scales.
  Also: `conversion`
  Example: convert 10 km to miles

- `faster`
  Makes the voice speak more quickly, a step at a time.
  Also: `speakfaster`, `speedspeech`

- `percent <n> of <m>  |  percent <n> out of <m>`
  Works out a percentage of a number, or what percentage one number is of another.
  Also: `percentage`
  Example: percent 15 of 2400

- `random [coin | dice | <one> or <another> ...]`
  Flips a coin, rolls a die, or picks one of the things you list.
  Also: `dice`, `coin`
  Example: pick tea or coffee

- `slower`
  Makes the voice speak more slowly, a step at a time.
  Also: `speakslower`, `slowspeech`

- `spell <word>`
  Says a word letter by letter, so a word you cannot see can be checked.
  Also: `spelling`
  Example: spell necessary

- `until <date>`
  Says how many days there are between today and a date, or between two dates.
  Also: `daysuntil`, `howlong`
  Example: until 23 january

- `worldtime <city>`
  Says the time in another city, and how far ahead or behind it is.
  Also: `clock`, `timein`
  Example: worldtime london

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

- `folder <name>`
  Opens a folder you name, or says which folders are there.
  Also: `opendir`

### Help

- `doctor`
  Checks what works on this machine, and what to install.
  Also: `checkup`, `selftest`

- `everything [group]`
  Lists everything it can do, in groups, with the build each command arrived in.
  Also: `inventory`, `allcommands`

- `offline`
  Says what still works with no internet, and what needs it.
  Also: `offline?`, `no internet`

- `exit`
  Closes the assistant.
  Also: `quit`, `bye`, `band`

- `feedback`
  How to report a problem or ask for something, with the address and the link.
  Also: `contact`

- `help [command | all]`
  Lists every command, or explains one command.
  Also: `commands`, `?`

- `licence`
  Shows the licence this program is released under. licence third shows the notices for the one module taken from another project.
  Also: `license`

- `phrases`
  Lists the sentences you can say instead of commands.
  Also: `sentences`, `whatcanisay`

- `privacy`
  Shows the privacy policy: what stays on this computer and what is sent away.
  Also: `privacypolicy`

- `repeat`
  Says the last answer again.
  Also: `again`, `saythatagain`

- `report`
  Builds a short report about a problem, ready to paste into a GitHub issue.
  Also: `problem`, `bug`, `bugreport`

- `sendlog`
  Puts the log in one file on the Desktop, says the full path, and opens the folder with it selected. Nothing is sent anywhere, ever.
  Also: `log`, `send log`, `sharelog`

- `shortcuts`
  Lists the keyboard shortcuts that work in the prompt, and reads them aloud.
  Also: `hotkeys`

- `version`
  Shows the version, the voice in use and where the settings live.
  Also: `about`

### Notes

- `note add <text> | note list | note show <n> | note delete <n> | note clear`
  Adds a note, lists notes, shows or deletes one: note add milk
  Also: `notes`, `yaad`

- `todo add <task> | todo list | todo done <n> | todo clear`
  Adds to your to-do list, lists it, or marks one done: todo add call the trainer
  Also: `task`, `tasks`, `kaam`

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

- `apikey`
  Opens the page where the chosen provider makes API keys, and says how to set one.
  Also: `keypage`, `getkey`

- `intro`
  Says who it is and what it does, in two sentences.
  Also: `introduce`, `whoareyou`, `yourself`

- `menu`
  Opens the settings screen: numbered choices, spoken prompts, keyboard only.
  Also: `configure`

- `preview [language or voice]`
  Speaks a short sample in a voice, so it can be heard before it is chosen.
  Also: `sample`, `hear`

- `role [student | developer | writer | researcher | general]`
  Shows or changes what the assistant assumes you do, which changes how answers are written.
  Also: `aboutme`

- `settings [set <name> <value>]`
  Shows the settings, or changes one: settings set allow_file_delete yes
  Also: `config`

- `speak [on | off]`
  Turns the voice on or off, or shows whether it is on.
  Also: `voice`

- `stop`
  Stops the voice at once, and leaves the words on the screen.
  Also: `shutup`, `silence`

- `update [notes]`
  Checks for a newer version, shows what changed, and installs nothing.
  Also: `upgrade`, `updatecheck`

- `voices`
  Lists the voices this machine offers, and which voice engines are ready.
  Also: `voicelist`

### Skills

- `propose <what you want it to do>`
  Asks the model to write a new skill, and shows it without running it.
  Also: `newskill`, `writeskill`

- `skills [install <name> | remove <name> | fetch <address> | show <name> | run <name> | forget <name>]`
  Lists the skills on this computer, and any waiting to be installed.
  Also: `extensions`, `addons`

### System

- `battery`
  Reads out the battery level.
  Also: `charge`

- `brightness <up | down> [steps]`
  Turns the screen brightness up or down.

- `clear`
  Clears the screen and says so, so the next answer starts at the top.
  Also: `cls`, `clearscreen`

- `clipboard`
  Reads out what was last copied.
  Also: `whatiscopied`, `readclipboard`

- `disk`
  Shows how much space is free on the drive that holds your files.
  Also: `storage`, `space`

- `ip`
  Shows this computer's address on the local network.
  Also: `ipaddress`

- `network`
  Says whether this computer is on a network, its address, and the Wi-Fi name.
  Also: `net`

- `processes`
  Lists the programs using the most memory right now.
  Also: `procs`, `running`

- `sleep`
  Puts the computer to sleep.
  Also: `hibernate`

- `time`
  Reads out the date and the time.
  Also: `date`, `samay`

- `today`
  Reads out today's date and day of the week.
  Also: `weekday`, `aaj`

- `volume [up | down | mute]`
  Turns the sound up, down or off, a few steps at a time.
  Also: `sound`, `awaaz`

- `wifi <on | off>`
  Turns the wireless adapter on or off.
  Also: `wireless`

### Timers

- `canceltimer <number>`
  Cancels one timer by its number.
  Also: `stoptimer`

- `timer <minutes | 90s | 1h30m> [label]`
  Starts a countdown that speaks when it ends. Minutes by default.
  Also: `countdown`

- `timers`
  Lists the timers that are still running.

### Tools

- `calc <expression>`
  Works out a sum: calc 12 * 8 + 3
  Also: `maths`, `calculate`, `sum`

- `count <text>`
  Counts the words, characters and lines in what you type.
  Also: `words`, `countwords`

### Voice

- `bolo <text>`
  Speaks the words you type, so you can test the voice.
  Also: `say`, `speaktext`

- `click <number or name>`
  Clicks a control by its number from numbers, or by its name.
  Also: `tap`, `choose`

- `closewindow <window name>`
  Closes the window with that name, after a yes.
  Also: `closeapp`

- `doubleclick <number or name>`
  Double clicks a control by its number or name, which is how an item in a list is opened.
  Also: `dblclick`

- `front`
  Says which window has focus, so you know where the next command acts.
  Also: `infront`, `whichwindow`

- `hearing [install | status]`
  Says whether the hearing engine is installed, or installs its model.
  Also: `installhearing`

- `keyboard <show | hide>`
  Shows or hides the on-screen keyboard, for typing with the pointer.
  Also: `osk`

- `listen`
  Listens for spoken commands until you stop it. Nothing listens unless you type this.
  Also: `listening`, `microphone`

- `media <play | pause | next | previous | stop>`
  Plays, pauses or skips what is playing, with the media keys.
  Also: `playback`

- `mic`
  Says whether spoken commands can work here, and how to start them.
  Also: `voiceinput`

- `names [add <name> | remove <name> | reset]`
  Lists the names the microphone is told to expect, or adds one to that list.
  Also: `vocabulary`
  Example: names add Unigram

- `numbers [hide]`
  Numbers everything on screen, so anything can be chosen by saying its number.
  Also: `shownumbers`, `shownumbershere`

- `press <keys> [times]`
  Presses keys in the window that has focus, for example press control s.
  Also: `hotkey`

- `readwindow`
  Reads out the window that has focus: its title, then what is on it.
  Also: `readout`

- `rightclick <number or name>`
  Right clicks a control by its number or name, which opens its menu.
  Also: `contextmenu`

- `screenshot [window]`
  Takes a picture of the screen, or of the window in front, and says where it is.
  Also: `screengrab`

- `scroll <up | down> [times]`
  Scrolls the window that has focus, up or down.

- `switchto <window name>`
  Brings the window with that name to the front.
  Also: `switch`, `activate`, `focus`

- `tripleclick <number or name>`
  Triple clicks a control by its number or name, which selects a whole line or paragraph.
  Also: `threeclick`

- `type <text>`
  Types text into the window that has focus. Off by default.
  Also: `typeinto`

- `typein <text>`
  Types text and presses Enter, in one step, for a search box or a chat.
  Also: `typeenter`, `typeandenter`

- `voiceaccess`
  Lists the Voice Access words this assistant understands.
  Also: `vacommands`

- `window <minimise | maximise | restore | snap left | snap right | task view | show desktop | switch>`
  Minimises, maximises, restores, snaps, switches or shows the desktop.
  Also: `windowaction`

### Web

- `news`
  Reads a few headlines, when you have turned news on.
  Also: `headlines`, `samachar`

- `place [place name]`
  Says the place the weather uses for you, or sets it.
  Also: `myplace`

- `search <words>`
  Searches the web in your browser.
  Also: `google`, `dhundo`

- `weather [city]`
  Says the weather now, for your place or one you name.
  Also: `mausam`, `temperature`

Total: 113 commands.
