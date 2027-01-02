# All-in-One Assistant Pro

[![the newest release](https://img.shields.io/github/v/release/ayushkumarsahu836-gif/All-in-One-Assistant-Pro?label=release)](https://github.com/ayushkumarsahu836-gif/All-in-One-Assistant-Pro/releases)
[![the Windows build](https://img.shields.io/github/actions/workflow/status/ayushkumarsahu836-gif/All-in-One-Assistant-Pro/build-installer.yml?label=windows%20build)](https://github.com/ayushkumarsahu836-gif/All-in-One-Assistant-Pro/actions/workflows/build-installer.yml)
[![the licence](https://img.shields.io/github/license/ayushkumarsahu836-gif/All-in-One-Assistant-Pro)](LICENSE)
[![Python 3.9 or newer](https://img.shields.io/badge/python-3.9%2B-blue)](https://www.python.org/)
[![open issues](https://img.shields.io/github/issues/ayushkumarsahu836-gif/All-in-One-Assistant-Pro)](https://github.com/ayushkumarsahu836-gif/All-in-One-Assistant-Pro/issues)

**A screen-reader-first voice assistant for Windows.** Type a sentence, it does
the thing, and it says what it did out loud and on the screen at the same time.

It is for people who work by ear: NVDA and JAWS users, and anyone who would
rather type one short word than hunt through menus. Everything is keyboard only,
every answer is spoken and printed, and anything that changes the computer asks
first.

Install it with the Windows setup program from the
[newest release](https://github.com/ayushkumarsahu836-gif/All-in-One-Assistant-Pro/releases/latest);
you do not need Python installed. Then type `help`.

What works today: the time and date, battery, disk space, notes, to-dos, timers
that speak, files and folders, opening programs, calculations, the voice with
twenty-one engines, one of them with a key of your own, and no key for the rest, a name of your own choosing, one question about
what you mostly do that changes how answers are written, spoken commands through
Windows' own speech recognition, a settings screen, an installer that asks before
it runs, skills you install with one yes, and `ask` with the models of
ten providers - with eight safe commands a model may run and nothing else. It also
keeps working when the model does not.

It is written in Python, it is free, and it is meant to be changed by the people
who use it. If it is useful to you, a star helps other people find it; if it is
not, the issue tracker is a good place to say why.


## On an Android phone

The same assistant runs on Android as a real app, written in Kotlin with Jetpack
Compose, carrying the same `assistant` package this repository ships. The APK is
attached to each release, named `All-in-One-Assistant-Pro-<version>-android.apk`.

It is built for TalkBack and Jieshuo: every control has words on it, headings are
headings, and the answer is announced without moving focus. Install it by
allowing installs from the app you open the file with, then pressing **Install
anyway** when Play Protect says it does not recognise the app; that warning comes
with every app that is not in the Play Store.

`docs/ANDROID.md` covers the screens, what the phone cannot do and why, and what
has been proven about it.

## Skills that come from the internet

A skill is a list of this app's own commands, saved as a small JSON file. Nothing
in it is code, so a skill can only do what the app can already do:

```json
{
  "name": "morning-brief",
  "summary": "Reads the headlines, the weather and the time",
  "steps": ["news", "weather", "time"]
}
```

`skills fetch <address>` reads one from a web address or a file and shows it as a
plan first: its name, where it came from, and every step with the command's own
words. It is saved only when the answer is yes. `skills show <name>` shows it
again, `skills run <name>` runs the steps in order, and `skills forget <name>`
drops it. A step that fails stops the skill, so the rest never runs in the wrong
state. A file carrying anything to run - a script, a function, a module - is
refused, and the reason is said plainly.

The safety gate that decides what a step may do, and the idea of recording a task
as a bounded list of steps, are modelled on the open-source
[Freefall](https://github.com/walidboulanouar/freefall) project, which is
credited here for that design.

One module from that project is used as it is: its credential scrubber, which
takes keys, tokens and passwords out of a provider's own error text before the
program shows or writes it down. Freefall is MIT licensed, its licence text
travels inside every build, and `licence third` shows the notice. What was taken
and what was not is written down in `THIRD-PARTY-NOTICES.md`.

## What changed recently

- **8.0.0**: the words are put right by sound, not by spelling, so kloj, क्लोज़
  and klos all reach close and vedar reaches weather; Hindi word order is read
  properly, a program name said without a verb opens it, the sound is
  conditioned before the recogniser hears it, his names are given to the
  recogniser as words to expect, and a phrase with no command in it is heard
  again in the other language. GitHub Models was closed on 30 July 2026 and is
  no longer used; with no provider and key set, nothing leaves the machine.
- **7.11.0**: a model sits behind the correction, for what the rules cannot
  settle - a word that could be two things, or "open" followed by a name the app
  does not know. It is asked one closed question with the list of names the app
  already has, and may answer only with one of those or "none", so it cannot
  invent a command. It uses the model already set up for `ask` and `chat`
  (Ollama on this computer, or the provider whose key you entered), so there is
  nothing new to configure, and a machine with no model, no key or no network
  behaves exactly as before. When it answers, you hear what it took the word to
  be before the answer.

- **7.10.0**: it puts the words right before it acts on them. Every phrase is
  compared with what the app knows - its commands, the programs it can open, the
  folders, the screen readers, the names you added - and a word one letter out,
  two letters swapped, or a name split in two is put right before anything runs:
  "exel" is Excel, "timres" is timers, "uni gram" is Unigram. It says which
  command it took when it does that. A word that could be two things is left as
  heard and the phrase is read back and asked about, so it never quietly runs a
  different command from the one you meant. Dictation and ordinary sentences are
  never rewritten. A program it cannot find now asks one question - "did you mean
  Excel?" - instead of only refusing.

- **7.9.0**: it hears the names you say. The programs and screen readers you open by
  name are given to the recogniser before it listens, so a name it has never seen
  written down is a name it expects. What comes back is put right against the
  same list: "uni gram" is Unigram, "nvdia" is NVDA, "file exploer" is File
  Explorer. The Hindi ear is no longer allowed to overrule a correct English
  reading just because it wrote in Hindi letters - that is what turned "open
  Unigram" into "open" and a letter. A phrase whose program name was cut to one
  letter is not acted on at all, and the app says so instead of opening whatever
  that letter found. The microphone is chosen properly too: a virtual cable or a
  stereo mix is skipped when a real microphone is there, a microphone that will
  not open at 16 kHz is opened at 48 kHz and read across, and a quiet phrase is
  lifted before it is read. A new `names` command adds your own words by voice.
  It also listens in the language you are speaking with nothing to set - the
  language switch is gone, and each phrase is read in the language it was spoken
  in - every language it can hear, with the Hindi-only ear never overruling a
  correct reading in another language - takes one clean reading of the whole
  sentence instead of acting on the middle of it, and asks what you want to do
  in the program it just opened, in that program's own words, with closing said
  in the same terms. The release now carries Linux and macOS builds alongside
  the Windows setup, all three attached to the same tag.

- 7.8.1: it acts sooner after you stop speaking. The streaming ear is read from
  its files once instead of for every phrase, both ears are read in when live
  listening starts so your first sentence is not the slow one, and a reading
  that plainly reads as a command is acted on at 0.35 of a second instead of
  0.55. The Windows builds now carry the world's time zone database inside
  them, so the time in another city is the real clock everywhere, Casablanca
  included.

- 7.8.0: it goes by its own name again - "All-in-One Assistant Pro" by default,
  and any name you set in the settings is the name it uses everywhere, because
  the model is now told what it is called instead of inventing one. Eight
  everyday commands are new: spell a word, convert units and temperatures, days
  until a date, the time in another city, a coin or a die or a choice from your
  own list, percentages, and "speak slower" or "speak faster".

- 7.7.9: the screen reader's voice no longer gets into your command - when you
  talk over NVDA, the copy of its voice that comes back through the microphone
  is subtracted before the words are worked out, and when the app cannot match
  the two closely enough it subtracts nothing and behaves as before. The live
  listening button says its state in words: on, off, or on and asleep. And a
  command no longer needs the name in front of it, so a sentence in the room that
  happens to be a command will run it.

- 7.7.8: it hears you while you are still talking - a strip that fills with your
  voice, the words appearing as they are recognised, and the command running as
  soon as the words have settled instead of after a fixed gap of silence. A
  command no longer needs the name in front of it: "explorer kholo" opens it,
  and "Jarvis, explorer kholo" does too. "Go to sleep" collapses the window to a
  ring and says so afterwards; the name brings it back.

- 7.7.7: you can interrupt it while it speaks - talk over the answer, in Hindi
  or English, and it stops where it is and listens to you instead.

- 7.7.6: live listening answers a question out loud instead of going silent, and
  Hindi is heard by a Hindi model of its own, so a sentence in Hindi comes back
  as the command it names; the screen reader no longer lands in your commands,
  and nothing you say is left in the command field waiting for Enter.
  Interrupting an answer while it is being spoken is next, not in this one.

- 7.7.5: the update button finishes - the setup now closes the running copy by
  force instead of asking it politely, so Download and install replaces the app
  and brings it back on the new version.

- 7.7.4: live listening hears you as soon as the window opens - the microphone
  waits only while an answer is being spoken, so the name is heard, the command
  runs when you stop, and nothing waits for Enter; a doubtful phrase can be run
  by saying yes.

- 7.7.3: live listening keeps listening after a quick command such as "open
  word", Dictate no longer starts a second recording over it, and an answer is
  never spoken into an open microphone.

- 7.7.2: the assistant stays silent while you speak, the end of your speech runs
  the command with no Enter, and live listening has its own button in the
  window, on by default.

- 7.7.1: an update that cannot finish says so on the next start - what the
  installer answered, the version you are still on, and that nothing was
  replaced - instead of coming back on the old version in silence.

- 7.7: live listening is how it works now and it is on when the app opens - say
  the assistant's name, speak, and it answers as soon as you stop, then keeps
  listening until you say stop; it says its name and asks for your command
  before it listens, calls you Sir, and Download and install in Check for
  updates finishes and brings the app back on the new version.

- 7.5: live listening behind a switch in Settings - the microphone waits for
  the name, opens for one sentence, acts and closes again - plus five new
  commands: `front`, `readwindow`, `screenshot`, `clipboard` and `typein`.

- 7.4: weather answers for your own place and says which place it used, with
  `place` to set it; after a dictation you hear "dictated" and then "corrected"
  or one short sentence, never a paragraph; window commands to close, switch,
  restore and snap; and `everything`, which reads out every command the app
  knows.

- 7.3: Check for updates works from the settings screen as well as the main
  window, so an update can be found and installed from either one, and Voice
  Access learns double click and right click by number or by name, plus
  scrolling left and right.

- 7.2: the Chatterbox API voice speaks on Android, chosen in Settings with a
  fal.ai key, and the phone's four commands that ask before they act refuse in
  plain words instead of naming Windows.

- **7.1** adds Chatterbox Multilingual as two more voices: one that runs on this
  computer from about 3.2 GB of weights, in 23 languages including Hindi, and one
  that reaches the same model at fal.ai with a key. Neither is ever chosen
  automatically; you pick one. Windows builds are 64-bit only from this version.
- **6.6.24** makes every command reachable by saying what you want, including a
  sum in words, and lets a gated command be reached when the sentence names it,
  with its own confirmation still in the way.
- **6.6.23** puts the log's zip in the log folder it names, makes the log folder
  on the phone at launch, and keeps the log and its zip readable only by you.
- **6.6.22** records the log all the time from the first moment, in a plainly
  named folder in your home folder, so a crash leaves everything up to that point
  on disk.
- **6.6.21** understands a plain sentence by its words rather than one exact
  phrasing, keeps a rotating log on this machine of what was said, what was
  understood, what ran and any error, and `sendlog` puts that log in one file on
  the Desktop and says where it is. Nothing is ever uploaded.
- **6.6.20** finds a program that is installed even when the PATH does not know
  it, says where it looked when it cannot find one, speaks nothing at all while
  the microphone is open, runs a repeated phrase once, and keeps answering while
  a slow command runs instead of freezing into Windows' "not responding".
- **6.6.18** uses Freefall's MIT-licensed credential scrubber, with its licence
  inside every build, and gives `plan` the real command list so a step is never an
  invented name.
- **6.6.17** adds `plan`, which turns one instruction into a short list of steps
  and runs it after showing what it will do; it makes the update check say plainly
  whether there is an update, names the version when there is one, shows real
  download progress, and says "Updated to version X." when the new copy starts.
  It fixes dictation on Windows. Every phrase used to fail with "open()
  got an unexpected keyword argument 'metadata_errors'", which comes from the
  hearing engine's own audio decoder asking PyAV for an argument PyAV 19 removed;
  the sound is now read here and the decoder is not used at all. It also stops the
  window greeting him out loud while the microphone is opening, and a failure to
  hear is now one plain sentence instead of the engine's technical text.

- **6.6.15** is the one to install: it carries everything since 6.6.13. It waits
  for him to finish speaking before it answers, understands Hindi and Hinglish in
  the order he speaks them ("chrome kholo", "mausam batao", "timer lagao 10
  minute"), knows Chrome, Google Chrome, Firefox and Brave, reaches more commands
  in plain English, has less to listen to, and can install a skill that comes
  from the internet - as a list of this app's own commands, shown as a plan
  first, saved only on a yes, and refused outright if the file carries code.

- **6.6.14** makes the assistant wait for him to finish. A phrase now ends when he
  stops talking: the recorder learns the level of the room first, so a fan or a hum
  is not speech, and it ends a whole second after the voice stops instead of at a
  timer. A dictation can run to thirty seconds, and a breath in the middle of a
  sentence no longer cuts it. Plain English reaches more commands ("how much
  battery do i have left", "what is the weather like today", "increase the volume",
  "help me", "take a note that ..."), a please on the end is no longer part of an
  app name, and there is less to listen to: his words are shown rather than read
  back, the invitation is the one word "Listening.", and a silent microphone is
  left open instead of being announced and closed.

- **6.6.13** gives one Mac file for both kinds of Mac: the Mac build is a
  universal program, Apple silicon and Intel inside it, built with the last
  toolkit that still runs on macOS 11, so an older Mac and a new one download the
  same file. Check for updates on a Mac now offers that one file to either kind
  of Mac instead of telling an Intel Mac there is nothing for it. The window's
  three menus are kept on the window itself, so they cannot vanish. The Mac
  build is the one that uses Python 3.11 with the pinned toolkit; Windows and
  Linux stay on Python 3.12 with the current one.

- **6.6.12** makes the window take turns by itself, the way the console already did:
  a phrase it hears runs at once, it says "Tell me, I am listening." and listens
  again, the microphone stays closed while it speaks, and both spoken announcements
  now play in the window as well as the console.

- **6.6.11** makes the two spoken lines name the action: "OK sir, opening Notepad."
  and then "Notepad is open, sir.", for every task command that has a name of its
  own, with no repeated line and no invented phrase.

- **6.6.10** makes the microphone one held sequence - hold, hear, convert, hold the
  words, then act - with one short sound so he knows his words were caught, and the
  listening loop takes turns by itself: it answers, invites the next turn out loud,
  and listens again without a button between turns. Help and feedback and the privacy
  policy are in the settings screen, the address shown, selectable, copyable and a
  button opens a new email to it, and the whole policy reads inside the window.

- **6.6.9** makes it silent while it listens, updates itself from inside the app,
  greets him by the clock, calls him sir or ma'am, reads a few headlines on request,
  introduces itself, and lists three small local models.

- **6.6.8** makes the assistant silent while it listens, opens File Explorer, adds a
  real `weather` command, and adds Cohere and NVIDIA as providers with their models.

- **6.6.7** fixes ten defects the guide turned up: `wifi` and `setup` can be typed
  again, `use` accepts the model names `models` lists, `mic` and `listen` agree about
  the microphone, one setting lost its explanation, and four README lines now match
  the app.

- **6.6.6** gives the update button the file for the machine it runs on: the
  Windows setup, the macOS build, the Linux build or the phone's APK, never the
  wrong one. A Mac or a Linux copy opens the release page instead of downloading
  a setup it cannot run, and the phone app is no longer treated as a Linux
  desktop. Windows behaviour is unchanged.

- **6.6.5** runs the app itself on Windows from the test suite, so the Windows
  build is exercised on a real Windows machine by the workflow that already runs.

- **6.6.4** makes sure the number in the code is the number that gets built, so a
  release can no longer disagree with its own parity list.

- **6.6.3** sends a local model that will not run to the same model over the API
  even when no fallback provider is set, which is the setting most people never
  touch.

- **6.6.2** fixes the Android build's race with the copy of `assistant/`, keeps
  the desktop build green when the workflow file cannot be pushed, and carries
  the parity list at its own version.

- **6.6.1** keeps the build green while the Android workflow file cannot be
  pushed from here: the APK is attached to the release as an asset instead.

- **6.6.0** brings the assistant to Android as a real Kotlin and Compose app that
  carries the same `assistant` package as the desktop, with every screen built
  for TalkBack and Jieshuo, a model picker that offers both routes, and an honest
  page for what the phone cannot do.

- **6.5.13** adds `docs/FEATURE-PARITY.md`, the generated list of everything the
  app can do, which every other platform's app is measured against.

- **6.5.12** offers both routes for every model that has both, names the
  provider's own model for the API route, and lets `use download` or `use api`
  pick the route on purpose.

- **6.5.11** sends a remote model under the provider's own name for it, so
  `use heavy` no longer picks a model the provider would answer 404 to.

- **6.5.10** says what a free-tier Gemini key does now, rather than what it did
  once: the models that answer say so, and the ones refused for quota say that.

- **6.5.9** says which OpenRouter models can also be downloaded and run here,
  and turns a model that will not run into a route to the same model over the
  API instead of a dead end.

- **6.5.8** puts OpenRouter in the catalog with the models it really has,
  including six that cost nothing, and replaces a Gemma model OpenRouter has
  dropped with one it has and gives away.

- **6.5.7** makes the message shown when a downloaded model will not run say
  what to do, in the same words the settings screen uses.

- **6.5.6** lists the Gemini models that actually answer on a free-tier key,
  says which ones a free-tier key is refused for, stops calling a downloadable
  model API-only, and says which models the eight safe commands are offered to.

- **6.5.5** names a Gemini model that still exists: the setup line, the error
  hint and the menu offered gemini-2.0-flash, which Google has retired and now
  answers with a 404, and they offer gemini-flash-latest instead.

- **6.5.4** reads a unit word after the number as the unit, so `timer 2 minutes
  tea` is a two minute timer labelled "tea"; makes one-shot `timers` and
  `canceltimer` see the timers that are saved; asks before running a phrase the
  hearing engine was unsure about in the console `listen` loop; gives `doctor`
  a Hearing line; says when a model's tool call left out an argument it needs,
  instead of calling the tool unknown; and sends OpenClaw's own questions to
  OpenClaw's gateway again instead of an empty address.

- **6.5.3** makes the slim setup small enough to send as one file by leaving
  out the parts of the window toolkit the program never uses.

- **6.5.2** adds a second 64-bit setup, ending in `-slim`, without the hearing
  engine inside it so it is small enough to send as a file; Install hearing
  fetches the engine on first use. The full setup stays on the release too.

- **6.5.1** makes Install hearing fetch the engine itself on any platform, with
  no pip and no command line, and keeps every platform published while sending
  him the 64-bit setup only.

- **6.5.0** puts the hearing engine inside the 64-bit installer, so hearing
  works as soon as it is installed, adds **Install hearing** for the model, and
  makes a fallback to the Windows recogniser say so out loud instead of
  happening quietly.

- **6.4.0** offers every language the engine knows, all ninety-nine, says so
  plainly when no installed voice speaks the chosen one, and puts every
  OpenClaw module on the voice path.

- **6.3.3** restores `assistant/__init__.py`, which the 6.3.2 commit carried
  blanked, and sets the version to 6.3.3.

- **6.3.2** adds the spoken **close** (which shuts the program down completely,
  like the Close button), OpenClaw by voice, and seventy-six named languages.

- **6.3.1** sets the version number inside the program, which the 6.3.0 build
  had left at 6.2.0.

- **6.3.0** makes Windows' own Voice Access words the floor: numbers on screen
  and clicking by number or name, keys and shortcuts, editing, scrolling,
  switching and closing windows, volume, brightness, Wi-Fi, settings, lock,
  sleep, restart, search and typing, with his own phrases beside them.

- **6.2.0** gives him the flow he asked for: the microphone is a switch he
  turns on and off, what he says lands in the command field and is spoken back,
  Stop stops the microphone and Send ends the capture and runs the words.
  Nothing said out loud runs until Send. Unknown commands no longer refuse:
  they repeat what was heard, name the nearest commands, offer Dictate and
  offer to add the thing asked for. The voice speaks the chosen language, reads
  UTF-8 text so Hindi arrives intact, and reports a failure instead of going
  quiet.

- **6.1.1** tidies the hearing line in the settings into one sentence when no
  engine is installed yet.

- **6.1.0** makes Close close: listening, the microphone, the voice, the timers,
  every child process and the process itself all stop, so nothing is left
  running. Hearing moves to faster-whisper on this computer (small model, Hindi,
  English or auto), with an API as the fallback and the Windows recogniser as
  the last resort; every phrase is shown and spoken back, a doubtful one is
  asked for again, and anything that changes something waits for a spoken yes.
  OpenClaw joins the model list with both of its routes.

- **6.0.0** closes the model table: every model has a download here or a
  provider that serves it, each row names the host, and `use light` or `use
  heavy` picks one and sends it where it can actually run.

- **5.9.0** wires Bark, MeloTTS, StyleTTS2 and Parler-TTS as speaking engines,
  so every voice in the list except four that need hardware this project cannot
  set up is now either ready or ready once its package is installed.

- **5.8.0** puts Help and feedback, the licence and the privacy policy inside the
  window's Help menu, each shown in the app, with the issues page a button away
  and the address ayushkumarsahu836@gmail.com. Both documents travel inside the
  program now, so every build can show them.

- **5.7.0** wires Qwen's voice: `qwen-tts` speaks through Alibaba's service with
  a key of your own, on any laptop, and CosyVoice speaks locally once its
  package and model folder are installed.

- **5.6.0** gives every model a plain answer to whether it is downloaded here,
  through an API, or both, printed by `models` under each one and always
  visible, and adds Qwen's voice models and the rest of the multilingual speech
  field to the voices list.

- **5.5.0** fills out the model table to the whole families and adds voice
  preview: `preview hindi` speaks a sample in that language, and the settings
  have a Preview this voice button. Thirteen models can be downloaded inside
  the app; the rest are listed with what they need and marked as not runnable
  here yet.

- **5.4.2** stops the PowerShell windows. Every child process the program
  starts is created with the hidden-window flags, through one module,
  `assistant/proc.py`, PowerShell is called with `-WindowStyle Hidden`, and the
  voice list is cached so opening the settings does not start it again.

- **5.4.0** puts Help and feedback inside the program: `feedback`, the licence
  and the privacy policy, in the console and in the window's Help menu, with
  the address ayushkumarsahu836@gmail.com and the issue page that goes straight
  to GitHub.

- **5.3.1** fixes a test I broke in 5.3.0, which made three of the five build
  jobs fail before they produced anything. 5.3.0 itself is the 32-bit window.

- **5.3.0** gives the 32-bit Windows build a real window. It uses Qt5 through
  PySide2, which is the only Qt with a 32-bit package, while the 64-bit build
  keeps Qt6. Both builds are now checked for a window at build time.

- **5.2.2** is the first round of an audit I now run before every release
  (`python3 tools/audit.py`). It found that F3 and F5 did nothing when typed,
  that the microphone switch claimed to be on where speech recognition is
  missing, that the window froze while a model downloaded, and that the update
  wording was out of date. All four are fixed, and `stop` and `clear` are real
  commands now.

- **5.2.1** makes the Windows program a windowed application with no console
  window behind it, and the build now checks the executable's own header so a
  console build cannot be published by mistake. It adds **Download a model** in
  the window (Ctrl+D, F11, `download`): the model is downloaded, made the chosen
  model, and tried with a short question. Check for updates can now download and
  install the new version from inside the app, after a yes. Enter presses the
  focused button as well as Space. The Start menu entry is the plain name,
  All-in-One Assistant Pro.

- **5.2.0** adds the three switches he asked for: the microphone on or off, the
  model, and the provider, each changeable in the settings, plus a **How to get
  the API** button beside the provider that opens that provider's own key page.
  Anthropic joins as a sixth provider. A model installed on this computer can
  now fall back to a provider over the internet when it will not run, and that
  provider and model are settings of their own. The voice list now names every
  open source voice model that is worth using, with which ones this assistant
  can drive today.

- **5.1.1** puts the role description back under the role, above the microphone setting. **5.1.0** opens the microphone with the window, so it can be spoken to without switching anything on, with a Start/Stop listening button and a setting to turn that off. **5.0.0** is a window, not a console. Standard labelled controls, a menu bar,
  Tab and Shift+Tab between fields, arrows inside a list, Enter or Space to
  activate, and the settings inside the window: voice, voice to use, speed,
  engine, model, provider, its name, the role, check for updates, read every
  setting, close. The console stays as a fallback.

- **4.3.0** put the update check on the settings screen, item 11 today, and on F8,
  and fixed F7, F9 and F10 never firing on Windows. **4.2.2** swept the documentation: the command count, a shortcut table with
  the typed command beside each key, this section, the model requirements and
  both routes, the OpenClaw bridge and connect flow, and 15 tests that check
  the docs against the code. **4.2.1** fixed a test that asked for the Linux install line on every system.
  **4.2.0** added `openclo connect`, which installs and starts nothing without
  a yes, and put both model routes in front of every command that needs one.
- **4.1.0** added the question about where the model runs, the requirements for
  every model (memory, disk, GPU or NPU, provider), and OpenClaw channels with
  `openclo send`.
- **4.0.2** stopped `listen` from looping when a microphone never answers.
  **4.0.1** fixed the single-file build that could not start at all, and added
  the what-is-new notice. **4.0.0** added the name, the first-run role question
  and `listen`.

The whole history, one version at a time, is in [CHANGELOG.md](CHANGELOG.md).

## Why it exists

A screen reader makes a computer usable. This project tries to make it
quicker. Instead of hunting through menus for the battery level, the time, a
timer, a folder or a program, you type one short word and hear the answer.

Everything works from the keyboard. Nothing needs a mouse. Nothing needs you
to see the screen.

## What it does today

- Answers out loud through the Windows voice, and prints the same words so
  NVDA or JAWS can read them.
- Understands ordinary sentences as well as command words: "what is the
  time", "set a timer for ten minutes", "open notepad", "how much disk space
  is free".
- 84 commands: notes, a to-do list, timers, arithmetic, counting, opening
  programs and folders, searching the web, the battery, disk space, the
  network, running programs, the settings screen, the update check, a
  self-check, and carefully guarded power actions.
- It can be given a name of your own, and it asks once what you mostly do
  here, then writes its answers for that: short for studying, precise for
  code, longer for writing, sourced for research.
- `listen` turns spoken commands on for as long as you want them. Hearing uses
  faster-whisper on your own computer (the small model, in Hindi, English or
  whichever it hears), with a speech-to-text API as the fallback and the
  Windows recogniser only as a last resort. Every phrase is shown and spoken
  back before anything is done, a phrase it is unsure about is asked for
  again, and anything that changes something is confirmed with a yes. Nothing
  listens until you type it, and saying "stop listening" closes the microphone
  at once.
- `ask` and `chat` send a question to a model that lives somewhere else, over
  a link, and speak the answer. Nothing large is downloaded to your computer,
  and with no provider set up it says so instead of making something up.
- A settings screen driven by numbers: voice on or off, which voice, speaking
  speed, and a spoken summary of everything. No mouse, no menus.
- `update` asks GitHub whether a newer version exists and gives you the link.
  It never downloads or installs anything by itself.
- Timers keep running when the assistant is closed, and one that finished
  while it was closed is announced the next time it starts.
- `repeat` says the last answer again, for when the voice was missed.
- `doctor` checks what works on this machine and what to install, so a bug
  report can start with one command.
- `offline` says what still works with the network unplugged and what needs it,
  phrase by phrase, from what is actually installed here.
- `phrases` reads out the sentences that work, so the plain-language layer can
  be found without reading this file.
- Skills: `propose` asks the model to write a new command into a staging folder,
  `skills` lists them, and `skills install` puts one in place after you have
  seen what it does. Nothing written by a model runs before that.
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

909 automated tests, run with Python 3.10.12 on Linux:

- the command registry: adding, aliases, duplicate protection, suggestions
- the line parser, including Windows paths with backslashes and quoted words
- settings: safe defaults, validation, saving, recovery from a broken file
- notes: add, list, show, delete, clear
- timers: reading "10", "90s", "1h30m", counting down, cancelling
- speech: the queue, the text fallback when no voice exists, and a voice that
  fails halfway
- every one of the 84 commands answers with words and does not crash when run
  with no arguments
- the sentence layer: plain questions, timers in words, opening programs and
  folders, volume and voice, and a check that nothing destructive is ever
  understood from a sentence
- the settings screen: every numbered choice, saving, and a refusal of values
  that are out of range
- the update check: newer, newest, no release yet, offline, and an answer that
  cannot be read
- timers that survive a restart: written down, picked up again, reported when
  they finished while the assistant was away, and a broken file ignored
- the self-check: every line, a voice that is missing, a folder that cannot be
  written, and GitHub unreachable
- `repeat`: nothing to repeat, repeating, and repeating twice without losing
  the original answer
- the AI layer, against a fake provider this suite starts on this machine that
  speaks the OpenAI-compatible addresses: an answer coming back, the key going
  out as a bearer token, a refused key, a missing model, a provider that never
  answers, an answer that is not JSON, an empty answer, a missing key, the
  local provider's own addresses, key masking, chat history, and `pull`
  refusing for a remote provider
- the everyday tools: counting, arithmetic with its refusals, finding a folder,
  the process list, the network lines, the day, and the to-do list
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
- the installer that installer/All-in-One-Assistant-Pro.iss builds
- choosing a voice by name on Windows: the list comes from PowerShell, and the
  chosen voice is passed to the Windows voice
- the update check on Windows. The reading of GitHub's answer is tested here;
  the request itself has only been made from this Linux machine
- `ask` against GitHub Models or any real provider. The client is tested
  against a fake server that speaks the same addresses; no real model has
  answered, and no real key has been used
- the Kokoro voice engine, which has never been run at all
- the window itself: it is built and started here on Linux with the same
  toolkit it uses on Windows, and its widgets, labels, tab order and settings
  are covered by tests, but it has never been opened on Windows or heard
  through NVDA or JAWS
- `listen`, the spoken-command mode. It drives the speech recognition built
  into Windows through PowerShell. The logic around it is tested here with a
  fake recogniser; no microphone has ever been opened by this project
- `processes` on Windows, which reads tasklist, and `network` on Windows, which
  reads netsh. Both are written but only the Linux paths have run
- the Anthropic route. The request it sends is tested against a fake answer of
  the shape Anthropic returns, and the address and headers are checked, but no
  real Claude model has been asked anything and no Anthropic key has been used
- the fallback from a local model to a provider. The choice is tested with a
  fake failing model and a fake provider; no real installed model has failed
  over to a real provider here
- the **How to get the API** button opening a browser. The address it asks for
  is tested; whether a browser opens on Windows is not
- the four voice models that are implemented but have never been run here:
  Bark, StyleTTS2, MeloTTS and Parler-TTS. The code for each one is in this
  program, and none of them has spoken on this machine, because their files are
  large and none of them is installed here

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

## What it needs to run, exactly

Not "any Windows". The real minimums:

| Platform | Minimum | What is built |
| --- | --- | --- |
| Windows | Windows 10 version 1809 or newer, or Windows 11; x64 | the setup wizard with the window, and a single .exe with the window. 64-bit only from 7.1; the 32-bit build stopped after 6.6.24 and its old files are still on the releases page |
| Linux | a 64-bit distribution from about 2020 onwards (glibc 2.28 or newer), x64 or arm64 | a single file, and a .deb |
| macOS | macOS 11 (Big Sur) or newer, Apple silicon or Intel | one file that runs on both kinds of Mac: the release's universal file carries the x86_64 and arm64 architectures, and its arm64 part records macOS 11.0 as the oldest system it runs on |

Nothing needs Python installed, and nothing needs a package. Older than that and
the honest answer is: it may work, but it has not been built or run there, and
the table above is the line.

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

## Its name, and what you mostly do

The first time it starts, it asks one question, with numbers, and speaks it as
well as printing it:

    What do you mostly do on this computer? Type the number and press Enter.
      1. student: studying: short answers, plain words, and the steps shown
      2. developer: writing code: precise answers, and code it can save for you
      3. writer: writing: longer answers, tone and structure matter
      4. researcher: reading and checking: sources, and answers that say what is uncertain
      5. general: a bit of everything: short answers, plain words
    You can change this later with: settings set role <name>

The answer changes how a model is asked to answer `ask`, `chat` and `code`,
and it puts the commands worth starting with first in `help`. An empty answer
chooses general, and nothing is asked again once it has been answered.

The name is what it calls itself: in the prompt, in the first line it says,
and in the console window title. The default is the project name. To change
either one without the settings screen:

    settings set assistant_name Gita
    settings set role developer

`role` on its own shows the role and the choices. `menu` shows both as numbers
7 and 8, and the change is saved the moment it is made.

## Spoken commands

Type `listen` and press Enter. What happens next is said out loud as well as
printed, in this order:

1. "The microphone is open. Say a command, or say stop listening."
2. It listens for one phrase, then says what it heard, so a misheard word is
   caught before anything runs.
3. If the phrase is a command, it says what it is doing, does it, and speaks
   the answer.
4. Saying "stop listening", or pressing Control C, closes the microphone and
   says "The microphone is closed. Nothing is listening."

Hearing is done by the best engine the machine has, in this order:

1. **faster-whisper, on this computer.** The 64-bit Windows installer carries
   the engine itself, so nothing has to be installed and no command line is
   ever needed. The model it reads is downloaded once by **Install hearing** in
   the window, or `hearing install` in the console, into the program's own
   folder, with the progress shown and spoken; the small model is the default.
   It is accurate on an accent, which is why it comes first. In a copy of the
   program that does not carry the engine, **Install hearing** fetches the
   engine as well: it downloads the packages and unpacks them into the program's
   own folder, with no pip, no Python and no command line from the person using
   it.
2. **A speech-to-text API**, when one is set: `settings set stt_api_url
   https://your-address/v1` and `settings set stt_api_key YOUR_KEY`. Audio for
   that phrase is sent to that address and nowhere else.
There is no third engine. The Windows recogniser is not used for listening at
all: it does not understand an accent or Hindi well enough, so it has been
taken out of the listening path rather than kept as a fallback. If neither of
the two above can hear, the app says why in plain words, offers **Install
hearing**, and nothing listens.

The language is `auto`, which lets the engine name the language of each phrase
itself, or any language by name or code: the settings list all ninety-nine the
engine knows, from Afrikaans, Amharic and Arabic through Hindi, Bengali,
Marathi, Telugu, Tamil, Gujarati, Urdu, Kannada, Malayalam, Punjabi, Odia and
Assamese to Cantonese, Chinese, Japanese, Korean, Sanskrit, Welsh and Yiddish.
Any other code can be typed by hand (`settings set stt_language kn`). If no
installed voice speaks the language chosen, the app says so and lists the
voices it does have, rather than reading the answer in a voice that speaks
something else.

A phrase ends when he stops speaking, not when a timer does: sound is read in
tenths of a second and the phrase closes half a second after the voice stops,
so there is no fixed wait before the answer. Anything quieter than 3 out of 100
is treated as room noise and never counts as speech, so a fan or a door does
not start a command.

**Dictate** is the way out when a phrase was not understood. It listens once,
puts the words in the command field, and leaves them there to be sent; it never
runs anything by itself. It is a button beside Send, a **Settings** menu item,
and Ctrl+Shift+D. When the phrase ends you hear a short sound, then the single
word "dictated". The app then reads the words the way it reads a typed command:
if they are a command it can run, it says "corrected" and waits for you to send
them, and if they are not, it says the one thing that is wrong instead. No line
tells you to press Enter.

**Live listening** is the mode where the microphone is open and the app waits for
its name. You say "assistant" (or "computer", or the name you gave it) on its
own, and the microphone opens for exactly the next thing you say: a command runs,
and anything else is answered the way a typed line would be. Then it closes
again, and waits for the name. Nothing is said between commands, and a sentence
that is not for the app leaves no trace at all, so a room with a television in
it is silent. It is off until you turn it on, from the Settings menu, and the
setting is remembered. Two things it cannot do yet: tell your voice from another
person's, and hear the name reliably every time on every machine.

When the name opens it, it says "All-in-One Assistant Pro. Active. What is your
command, sir?" and only then opens the microphone, so it never talks over the
command it just asked for. That line is fixed text, not something a model writes,
so it is the same with a model on this machine, a hosted one, or no network at
all. The setting `wake_line` chooses the whole line, the single word "Active.",
or nothing at all.

**Live listening** is how it works, and it is on when the app opens: speak, and
it answers as soon as you stop - no Send, no second button. A command needs no
name in front of it; a question does, because a question answered out loud is
the one thing a room must not set off. The microphone opens again by itself and it says the one word
"Listening." each time, so you know it is still there without seeing the window.
A pause in the middle of a sentence does not end it. It stops when you say
"stop" or press Stop, and then it waits for the name again; turn live listening
off in Settings to stop it listening altogether.

The microphone stays open for the whole turn, up to two minutes, so anything said
in the room while it is open becomes part of what you said. End the turn as soon
as you have finished, with Stop or with the word "stop".

Nothing the assistant does not understand is answered with "I cannot do that".
A phrase it has no command for comes back as what it heard, the nearest
commands it does have, the offer of Dictate, and an offer to add the thing he
asked for.

The voice is picked to speak the chosen language: a named voice if he chose one,
otherwise the first installed voice that speaks that language, so Hindi is not
read out by an English voice. The Windows voice reads its text as UTF-8, so
Hindi and every other script reach it intact instead of arriving as rubbish.
When a voice fails, it is tried once more with the plain default voice, and if
it still fails it says what went wrong and keeps the answers on the screen
instead of going quiet.

The microphone is a switch he works himself: **Microphone off** turns it on,
**Microphone on** turns it off, and **Stop** stops listening. While it is on,
every phrase he says is put in the command field and spoken back, with the
microphone level beside it, and nothing runs until he presses **Send**. Send
also ends a capture in progress: it stops the microphone, keeps the words that
were already heard and runs them. A phrase the engine is less than sure about
says so once, and the first Send asks before running it; the second Send runs
it. On a machine where neither engine is set up, `listen` says so in plain
words, offers **Install hearing**, and leaves you typing.

Said plainly: here, the engines are tested with fakes and the window is
rendered, not spoken into. The microphone level, the accuracy of the small
model on his voice, and how Hindi and English switch are the parts that need
his Windows machine to prove.

### Say what Voice Access says

Windows' own Voice Access words work here as well, because those are the words
he already knows. `voiceaccess` reads the list out, and `help` lists every
command. What is covered:

- **Opening and closing:** `open notepad`, `switch to chrome`, `close notepad`,
  `start menu`, `task view`, `show desktop`, `minimise`, `maximise`,
  `next window`, `close this window`.
- **Clicking anything:** `show numbers` numbers every control in the window that
  has focus and reads them out, `click 4` clicks number four, `click save`
  clicks the control whose name says save, and `hide numbers` takes them away.
  A click is confirmed first, because a control called delete is still a delete.
- **Keys and editing:** `press control s`, `press alt tab`, `select all`,
  `copy`, `paste`, `cut`, `undo`, `redo`, `save`, `delete that`, `press enter`,
  `press escape`, `find on this page`, `print`, `new tab`.
- **Scrolling:** `scroll up`, `scroll down three times`.
- **The machine:** `volume up`, `volume down`, `volume mute`, `brightness up`,
  `brightness down`, `wifi on`, `wifi off`, `settings`, `lock`, `sleep`,
  `restart`, `shut down`.
- **Searching and typing:** `search the web for train times`, `type hello`.

His own phrases sit beside these, not instead of them: `kholo`, `band karo`,
`awaaz badhao`, `awaaz kam karo`, `numbers dikhao`, `upar karo`, `neeche karo`,
`agla window`.

Saying **close**, **quit**, **goodbye** or **band karo** closes the assistant
completely, through the same shutdown path as the Close button. **ask openclaw
to ...** hands a task to OpenClaw on either of its two routes, and **openclaw
status** checks it.

How it works, said plainly: the screen is read through Windows' own UI
Automation, so the numbers and the names are what Windows reports, not a guess
from a picture. A number always means the control that was read out a moment
before; asking for the numbers again renumbers what is there now. Clicks,
closing a window, Wi-Fi and sleep ask for a yes first, and sleep stays off until
`allow_power_actions` is turned on. On anything but Windows every one of these
says so in words and does nothing.

### Ask in your own words

You do not have to remember the command words. These all work:

- "what is the time" and "what time is it"
- "what's the battery" and "how much battery is left"
- "how much disk space is free"
- "open notepad", "launch calculator", "open the downloads folder"
- "set a timer for ten minutes", "remind me in half an hour"
- "search for train times"
- "make a note that the exam is on Monday", "list my notes"
- "turn the volume up", "stop talking"
- "check for updates", "what can you do", "what can i say"
- "say that again", "check everything"

If a sentence is not understood, the assistant says so and suggests the
command it thinks you meant. It never guesses at anything that changes or
deletes something: shutting down, restarting, locking, deleting a file and
typing into another window still need their own command, and their own
confirmation.

One command at a time, without the prompt:

    python main.py battery

## Offline, or over the internet

Two different things, and the difference matters on a small laptop:

- The **voice** always runs on your machine, offline, with no API and no key,
  ever. Windows speaks with the voice built into Windows; Linux and macOS use
  what is on the machine.
- The **model that answers questions** runs either over the internet at a
  provider, or offline on your machine if you install Ollama and download an
  open model.

Every model line in `models` starts with `[over the internet]` or
`[offline, on this machine]`, and the open-weight ones say so too. The models
that can be downloaded and run offline with no account and no key are the open
ones: Google's Gemma 4 (`google/gemma-4-E2B-it`, `-E4B-it`, `-26B-A4B-it`,
`-31B-it`, or `gemma4:12b` and `gemma4:26b-a4b` through Ollama), Meta's
open-weight Muse Glimmer 1.5 (`meta/muse-glimmer-1.5`), and NVIDIA's open
Nemotron 3.5 family (`nvidia/NVIDIA-Nemotron-3.5-Bolt-E2B-2GB` and the larger
ones). You fetch those weights with your own tool; the assistant never downloads
them.

## It keeps working when the model does not

A model is an extra, not a requirement. If the provider is unreachable, out of
quota, or refuses the key, `ask` does not stop there: it tries the question as
one of the assistant's own commands, shows what it found, and offers a retry. So
`ask what time is it` still answers when the network is down.

Everything else works with no model at all: time, date, battery, disk, notes,
to-dos, timers, files, folders, calculations, the voice, the settings, the
shortcuts and the skills you installed. `doctor` says what is working right now.

## Getting a key for the provider you chose

Each provider makes its keys on its own page. The settings dialog has a **How
to get the API** button beside the provider list, and `apikey` does the same
from the console: both open the page for the provider that is chosen right
now, in the ordinary browser.

| Provider | Page where its key is made |
| --- | --- |
| GitHub Models | https://github.com/settings/tokens |
| OpenRouter | https://openrouter.ai/keys |
| Google Gemini | https://aistudio.google.com/apikey |
| OpenAI, or a gateway | https://platform.openai.com/api-keys |
| Anthropic | https://console.anthropic.com/settings/keys |
| Ollama, on this computer | https://ollama.com/download, and no key at all |

Nothing is filled in on that page and nothing is created for him: he makes or
copies the key there himself, pastes it into the settings with Control V, and
the assistant keeps it in the settings file, masked whenever it is shown.
`apikey` never prints the key, only its masked form.

## Asking a model that lives somewhere else

The models are not on this computer, and they are not downloaded to it. Many of
the people this is for have two to four gigabytes of memory and no neural
chip, where a multi-gigabyte model would not fit at all. So the model runs
somewhere else and only its answer comes back.

    ask what is a good way to practise typing with a screen reader

Five providers can be used, and the assistant sends the same request to each.
The key always lives in your settings file, is masked wherever it is shown, and
is never written to the log or to `report`.

| Provider | Address | Where the key comes from |
| --- | --- | --- |
| `github` (the default) | https://models.github.ai/inference | a GitHub token with the models permission, from your GitHub settings |
| `openrouter` | https://openrouter.ai/api/v1 | https://openrouter.ai/keys |
| `gemini` | https://generativelanguage.googleapis.com/v1beta/openai | https://aistudio.google.com/apikey |
| `openai` | any address that speaks the same way, such as a company gateway | whoever runs that gateway |
| `ollama` | a model running on this computer | no key; nothing leaves the machine |

Model names that were checked against the provider or the model's own page on
21 December 2026, and nothing older is listed as current:

- Meta's Muse Glimmer 1.5, released 18 December 2026: `meta/muse-glimmer-1.5`
  at OpenRouter. A 30B dense multimodal model built for agentic work on one
  machine, which needs about 32 GB of memory on a Mac or a PC with one RTX 4090.
- Google's Gemma 4, the current open family (Apache 2.0, 2 April 2026), by its
  own model card names: `google/gemma-4-E2B-it` (2.3B effective parameters),
  `google/gemma-4-E4B-it` (4.5B), `google/gemma-4-26B-A4B-it` (26B total, 4B
  active) and `google/gemma-4-31B-it` (31B). With Ollama: `gemma4:12b` and
  `gemma4:26b-a4b`. The published pages do not give a memory figure for each
  variant, so the memory need is marked unknown rather than guessed.
- Gemini, by the model codes on Google's API models page: `gemini-3.5-flash-lite`
  and `gemini-flash-latest`, which answer on a free-tier key, `gemini-helium`,
  which answered on a free-tier key in our own run, and `gemini-4-carbon` and
  `gemini-4-neon`, for which a free-tier key is refused with a quota error. On a
  free-tier key Google also answers 503 when it is busy, so a model that works
  one minute can refuse the next; the app reports exactly what came back.
- GitHub Models: no name was confirmed on 21 December 2026, so none is listed.
  When the provider answers, its own list appears in `models`; `model` says
  whether the chosen name is live.

Nothing about the model is baked in: `ai_model` is whatever name your provider
uses, and `ai_base_url` overrides the address for any provider except GitHub.

Setting it up, for the default:

1. Make a GitHub token that can use models, from your GitHub settings.
2. In the assistant: `settings set ai_key YOUR_TOKEN`
3. Choose a model: `settings set ai_model openai/gpt-4o-mini`
4. `aimodel` shows the provider, the address, the model and whether the key is
   set. The key is always shown masked.

`menu`, then 6, changes the provider and takes the key, and the same single
answer sets it up: ask, explain, then do it; `menu`, then 5, chooses
the model. With no key, or with no connection, `ask` says in one line what is
missing and how to set it up. It never hangs and never invents an answer.

The key lives in your settings file on your computer, which is readable only by
you. It is never written to the error log, never printed in full, and never
included in `report`. Nothing is sent anywhere except to the provider you
chose, with the question you typed.

A local model is still possible, and it is the one case where something large
lands on your disk. `pull` only works when the provider is `ollama`, it says
how much disk and memory a model needs, and it asks before downloading.

`chat` keeps a conversation, in `chat.json` beside the settings. `chat clear`
starts again.

## Asking for code

    code a Python function that reverses a string

The model writes it and the code is shown in full. Then three questions:

1. **Which format** - py, js, ts, html, css, json, sh, ps1, bat, java, c, cs, go,
   rs, sql, md or txt. Enter means txt, and the extension you name is used even
   when the path you type has none.
2. **Whether to explain it** - basic for a few plain sentences, detailed for a
   step-by-step walk through each part, or Enter for none. The explanation is the
   model's own, and the reply says so.
3. **Where to save it** - Enter keeps it on screen only, and an existing file
   needs a yes before it is replaced.

After saving, if Visual Studio Code is installed (a `code` command on the path),
it offers to open the file there, with a yes. If it is not installed it says so
plainly, with the page to get it from, and does not pretend. You can also ask for
a VS Code snippet - a `launch.json` or a settings snippet - which the model
writes as text, shown for you to save, and never written into a project for you.

Nothing is ever run: the file is written as text, the assistant says so, and a
test checks that code which would create a file does not create one.

## Everyday tools

- `today` reads the day and the date, and which day of the year it is.
- `todo add pay the bill`, `todo list`, `todo done 1`, `todo clear`. The list
  is a file on your computer, separate from the notes.
- `count how many words this is` gives words, characters, characters without
  spaces, and lines.
- `calc (12 + 8) * 3` works out arithmetic. It reads numbers, brackets, plus,
  minus, times, divide, percent and powers, and refuses anything else, so it
  cannot be talked into running code.
- `folder downloads` opens a folder you name, and lists the folders that are
  there when the name does not match one.
- `processes` lists the ten programs using the most memory. It only looks;
  nothing is closed.
- `network` says whether this computer is on a network, its address, and the
  Wi-Fi name.
- `weather` says the weather for your place, and `place` says or sets which
  place that is. The next section explains how the place is chosen.

## Which place the weather uses

Asking the weather service with no place at all is what makes it answer with
the town of your internet connection rather than the town you live in. So the
place is worked out here, in this order, and the answer always names the place
it used:

1. the place you name in the command, as in `weather Baripada`;
2. the place Windows says this computer is, when location is switched on for
   desktop programs, which is the one that follows you when you travel;
3. the place you saved once, which starts as the town this copy came with, so
   the first answer is already your own district;
4. only when there is none of those, a guess from your internet connection,
   which the answer says out loud is a guess and tells you what to say to fix.

`place` says which place is in use and how it was chosen. `place Baripada` or
`my place is Baripada, Mayurbhanj` saves one, and it can also be typed on the
settings screen as "Your place". Nothing is guessed silently: the sentence
names the place, and the weather service reports the district it found, so the
answer reads like "Baripada, Orissa: 24 degrees, clear."

## Voice engines

Twenty-three engines can speak, and every extra one is optional: nothing is
downloaded by the assistant, and an engine that is not installed says so and the
assistant falls back to the next one. Coqui TTS (the open source Python
library), F5-TTS (MIT, from https://github.com/SWivid/F5-TTS), Piper, pico2wave,
flite, festival and mimic3 join the ones below. `models` gives each engine's
languages and whether it is ready. The assistant uses the first one that is ready on your
machine, and falls back instead of going quiet:

1. `windows-sapi`, the Windows voice through pywin32. The fastest.
2. `windows-powershell`, the built-in Windows voice. No package needed.
3. `pyttsx3`, if you installed that package.
4. `kokoro`, an open source voice that runs on your own machine.
5. `piper`, another voice that runs here, from a voice file you point it at.
6. `espeak-ng`, and 7. `espeak`, the small voices that come with most Linux
   systems.
8. `spd-say`, the speech-dispatcher voice on Linux desktops.
9. `say`, the voice built into macOS.

The newest are Qwen TTS, which speaks through Alibaba's service with a key of
your own and therefore works on a small laptop, CosyVoice, Alibaba's open model,
and Bark, MeloTTS, StyleTTS2 and Parler-TTS, which speak here once their
packages and weights are installed. Each of those says on its line what it needs
and how big it is, and none of them downloads anything by itself.

Chatterbox Multilingual is the newest, Resemble AI's MIT licensed model in 23
languages including Hindi, and it comes in two forms, both in the engine list.
`chatterbox` runs it on this computer: about 3.2 GB of weights, fetched on the
first sentence, plus PyTorch, and about 4 GB of memory while it speaks.
`chatterbox-api` reaches the same model over the internet with a fal.ai key at
0.025 dollars per 1000 characters, for a machine that cannot run the weights.
Neither is ever chosen automatically, because one is large and the other costs
money: automatic choice skips them, and they run only when `speech_backend`
names one. On a machine with less than 3.5 GB of memory the local one refuses in
words, and says to use the hosted one, instead of being killed while it loads.

The last five are programs that are already on the machine: nothing is
downloaded and nothing is installed. If a program is not there, that engine
says so and the assistant tries the next one. The sentence is handed to the
program as an argument or on standard input, never through a shell, so nothing
in a sentence can be read as a command.

`voices` lists the engines and says which are ready, and why the others are
not. `menu`, then 4, chooses one; automatic choice is the default.

### Voice models worth having

`models` lists these, with their languages and whether this assistant can drive
them today. Nothing is downloaded and no weights are in this project.

| Voice model | Languages | Ready here |
| --- | --- | --- |
| Kokoro | English and a few others | yes |
| Piper | over 30 languages, one file each | yes |
| Coqui TTS, including XTTS-v2 | many, and it can clone a voice | yes |
| F5-TTS | English and Chinese in the released models | yes |
| Mimic3 | several, through its voices | yes |
| eSpeak NG | over 100 languages | yes |
| Festival | English mainly | yes |
| Bark | many, including Hindi | yes, once its package and weights are installed |
| StyleTTS2 | English mainly | yes, once its folder and a reference voice are set |
| MeloTTS | English, Spanish, French, Chinese, Japanese, Korean | yes, once its package and weights are installed |
| Chatterbox Multilingual | 23 languages, Hindi among them | yes, once its package and weights are installed, on a machine with about 4 GB to spare |
| Chatterbox, hosted | the same 23 languages | yes, with a fal.ai key and nothing installed |
| Parler-TTS | English mainly | yes, once its package is installed |
| Microsoft Hemant and Kalpana | Hindi | yes, through the Windows voice |
| Microsoft David, Zira, Mark | English and the languages Windows adds | yes, through the Windows voice |
| macOS voices, including Lekha | English and Hindi among many | yes, through the macOS voice |
| Speech Dispatcher voices | whatever the desktop has | yes, on Linux with a Hindi voice installed |
| XTTS-v2 Hindi | Hindi, English and 15 more | yes, through Coqui TTS |
| MMS, Meta's multilingual model | over 1,100 languages, Hindi among them | not wired yet |
| VITS and YourTTS | Hindi, English, many more; voice cloning | not wired yet |
| IndicTTS | Hindi and the other Indian languages | not wired yet |
| Qwen-TTS | Chinese, English and more | yes, with a key of your own (qwen_tts_key) |
| Qwen2.5-Omni and Qwen3-TTS | Chinese, English and more | not wired yet |
| CosyVoice and CosyVoice 2 | Chinese, English, Japanese, Korean and more | yes, once its package and model folder are installed |
| ChatTTS | Chinese and English | not wired yet |
| OpenVoice | English, Spanish, French, Chinese, Japanese, Korean | not wired yet |
| Fish Speech | a dozen languages including Hindi | not wired yet |
| Tortoise TTS | English mainly | not wired yet |
| Zonos | English and a few others | not wired yet |
| Dia | English mainly | not wired yet |
| Kani-TTS | English, Hindi and other Indian languages | not wired yet |

"Ready here" means the engine is written and will be used when its files are
present; the ones marked not wired yet are named so the list is honest rather
than short. Every one of them speaks while it works: the sentence it is saying
is spoken, not printed and left silent.

The Piper engine needs two paths in the settings file, `piper_binary` and
`piper_model`, and the Kokoro engine needs `kokoro_model` and `kokoro_voices`.
Chatterbox needs `chatterbox_language`, a code or a name such as `hi` or
`hindi`, and `chatterbox_api_key` for the hosted form; `chatterbox_model` points
at weights already downloaded, and `chatterbox_t3` asks for v3 or v2 where the
installed package offers a choice.
No model weights are included in this project and nothing is fetched for you.
On the machine this was written on, none of the five program-based engines
except the fake ones used in the tests was installed, so what is proven is that
the assistant finds the program, hands over the sentence and handles a missing
program or a failing one; not that any particular machine's voice sounds right.

The Kokoro engine is written but has never been run here: the package and its
model files were not on the machine it was written on, and no model weights are
included in this project. If you install `kokoro-onnx` and set `kokoro_model`
and `kokoro_voices` to the two files it needs, the assistant will try it; if
anything is missing it reports itself unavailable and uses another voice. The
settings screen says "not available" with the reason rather than failing.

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

That list is every command, flat. For the same thing grouped the way a person
thinks about it, with the build each command arrived in, say `everything`: it
gives the groups, and `everything` and a group name gives the commands in that
group. The groups are programs and windows, the screen and the pointer, typing
and editing, speaking and hearing and sound, the machine, files and notes and
timers, the web and the weather, asking a model, and the app itself. The same
list is in `docs/EVERYTHING.md`, generated by `python3 tools/make_inventory.py`
from this project's own tags, so it cannot drift from the code.

## The window

Starting the assistant opens a window. It is a normal desktop application, not
a console: the answer area at the top, a command field below it, and buttons
for Send, Stop speaking, Settings, Check for updates and Close. There is a menu
bar with File, Settings and Help.

Everything is done from the keyboard, in the usual way:

- **Tab and Shift+Tab** move between the answer area, the command field and the
  buttons. **Enter** in the command field sends it. **Space** presses a button.
- **Alt+F, Alt+S, Alt+H** open the menus; the arrow keys move inside them;
  **Enter** chooses. Every item shows its key beside it.
- In the settings, the voice, the voice to use, the engine, the provider and the
  role are lists you move through with the **arrow keys** or by typing the first
  letters. Speed is a number box you change with the arrows or by typing. The
  name and the model are text fields you type into. No number is ever the only
  way to choose something.
- Every control has a label in front of it and an accessible name, so NVDA and
  JAWS announce what has focus and what it is set to.

The microphone opens by itself when the window opens, if speech recognition is available and the setting to listen on start is on. The window says so out loud, repeats what it heard before doing anything, and a Stop listening button, or saying stop listening, closes it at once. If the microphone never answers, it closes itself and says so.

The microphone is his to switch off as well: in the settings dialog the
**Microphone** checkbox turns it off so that nothing opens with the window, and
**Listen as soon as the window opens** decides whether it starts by itself when
it is on. In the console the same switch is `menu`, then 9.

Beside the provider in the settings dialog there is a **How to get the API**
button. It opens that provider's own page, the one where its keys are made, in
the ordinary browser: GitHub's tokens page, OpenRouter's keys page, Google AI
Studio, the OpenAI keys page, the Anthropic console, or the Ollama download
page. Nothing is filled in and nothing is created for him; he makes or copies
the key there himself and pastes it into the settings. `apikey` does the same
from the console.

Keys in the window: **Ctrl+U** checks for updates, **Ctrl+,** opens the
settings, **Ctrl+K** opens the page where the chosen provider makes API keys,
**Ctrl+Shift+V** turns the voice on or off, **Ctrl+M** turns the microphone on
or off, **Ctrl+Shift+D** dictates one command into the command field,
**Ctrl+R** reads every setting out, **F1** lists the commands, **F9**
reads the version, **Ctrl+Q** closes. In the console the same things are F4 for
the API page, F6 for the voices, F7 for the settings, F8 for the update check
and F9 for the version.

The window needs PySide6 (`pip install pyside6-essentials`). The Windows setup
program installs it for you. On a machine without it the assistant falls back to
the console, and `python main.py --console` always gives the console even where
the window exists.

## Keyboard shortcuts

The prompt reads one key at a time. Every shortcut has a typed command that
does exactly the same thing, so nothing depends on a key working.

| Key | What it does | Type this instead |
| --- | --- | --- |
| F1 | lists every command, or explains the one you name | `help` |
| F2 | says the last answer again | `repeat` |
| F3 | stops the voice at once | `stop` |
| F4 | opens the page where this provider makes API keys | `apikey` |
| F5 | clears the screen and says so | `clear` |
| F6 | lists the voices on this machine | `voices` |
| F7 | opens the settings screen | `menu` |
| F8 | checks for a newer version and says what it found | `update` |
| F9 | reads the version, the voice and where the settings live | `version` |
| F10 | closes the assistant | `quit` |
| F11 | picks a model, downloads it and sets it up | `download` |

These are unmodified function keys on purpose: NVDA owns NVDA plus a letter or
a function key, JAWS owns Insert plus a key, and Windows owns Alt and Control
with the function keys. `shortcuts` prints and reads this same list. Where a
key cannot be read at all, the plain line prompt is used, so nothing breaks.

## OpenClaw: tasks, channels, and sending a message

OpenClaw is a separate program, installed and configured by you, that connects
chat apps to an agent. This assistant can use it if it is there, and works
without it.

What the bridge uses, from OpenClaw's own documentation
([docs.openclaw.ai](https://docs.openclaw.ai), December 2026):

- `openclaw --version`, `openclaw gateway status` and `openclaw doctor`, to say
  what is installed and whether the gateway is answering.
- The gateway on `127.0.0.1:18789`, and its `/v1/models` and
  `/v1/chat/completions` addresses, to list what it serves and to hand it one
  task (`openclo ask <task>`).
- `openclaw channels status --probe`, to list the chat channels you have
  connected (`openclo channels`).
- `openclaw message send --channel <name> --target <who> --message <text>`, to
  send one message through one of those channels (`openclo send ...`).

What it does not use, and will not claim: OpenClaw's `/v1/responses` and
`/tools/invoke` addresses, its internal configuration files, its session
store, and any channel it has not been given. Nothing is installed, started or
configured here, and no token is copied out of OpenClaw.

### Connecting it from here

`openclo connect` walks through it, and asks before every step that changes
anything on the machine:

1. If the `openclaw` program is missing, it shows OpenClaw's own documented
   install command for your system, exactly as written
   (`iwr -useb https://openclaw.ai/install.ps1 | iex` on Windows,
   `curl -fsSL https://openclaw.ai/install.sh | bash` elsewhere), and runs it
   only if you type `yes`. That is the only downloaded installer this
   assistant will ever run, and only there.
2. If the gateway is not running, it offers `openclaw gateway start`, again
   only after a `yes`, and then reports whether it came up.
3. It lists the channels OpenClaw reports, and says plainly what only you can
   do: a Telegram bot token from BotFather, WhatsApp pairing with a QR code you
   scan, and Discord, Slack or Signal linking.

It never reads or writes OpenClaw's own configuration, never copies your
token, and never connects a channel for you, because those steps need your
account and your eyes.

Sending is the one action that reaches another person, so it works like this:

    openclo send telegram @mychat the exam is on Monday

The assistant prints and speaks the channel, the exact recipient and the exact
text, says plainly that a message from your account cannot be unsent, and waits
for you to type `yes`. Anything else sends nothing. The text is yours: the
assistant adds nothing to it. Channels OpenClaw lists are discord, googlechat,
imessage, matrix, mattermost, msteams, signal, slack, telegram and whatsapp,
and each one has to be connected in OpenClaw first (`openclaw channels add`).

## Where the model runs, and what each one needs

`setup` asks this first, and never leaves you at a dead end: a small model on
this computer, or a provider over the internet. Everything a local model can do
here also works through a provider, so a small machine is not a wall.

A model can be installed on this computer if he chooses, and both paths are
there for every model. If the model that is installed will not run, the app
first offers the **same model over the API**, naming the provider's own name for
it, and switches to that route when a key is set; failing that the question goes
to the provider chosen under **If a local model fails**. The answer says which
way it came. With neither route available nothing is sent anywhere and he is
told plainly that the local model did not answer.

`models` also says, for each model, whether its weights are published, so it can
be downloaded as well as asked over an API. Of OpenRouter's free models,
`liquid/lfm-3-1.7b:free` is small enough for a laptop (about 1.7 GB),
`google/gemma-4-26b-a4b-it:free`, `google/gemma-4-31b-it:free`,
`nvidia/nemotron-3.5-lightning:free` and `meta/muse-glimmer-1.5` run on a big
machine, `z-ai/glm-5.3:free` publishes its weights but Ollama has only a cloud
version, and `openrouter/free` is a router with no weights of its own.

Every model asked about today is in this list: Llama, Gemma, Nemotron, Muse
Glimmer, Claude, Gemini, and anything Ollama serves locally. `models` prints
them, with what each one needs, and says which provider serves it. The
assistant supports all of them; what differs is memory, disk and whether a
provider carries them, which is the table below.

Nothing is hosted by this assistant. A remote model means a provider **you**
have a key for, which serves that model; the question goes to that provider,
not to us, and the key stays in your settings file.

| Model | Memory | Disk | GPU or NPU | Where | Provider |
| --- | --- | --- | --- | --- | --- |
| Llama 3.2 1B | about 2 GB | about 1.3 GB | not needed | local | none |
| Llama 3.2 3B | about 4 GB | about 2 GB | not needed | local | none |
| Llama 3.1 8B | about 8 GB | about 5 GB | one helps | local or remote | Ollama, or a provider serving Llama |
| Llama 3.1 70B, 3.3 70B | about 48 GB | about 40 GB | a workstation GPU | remote | OpenRouter, or a provider serving Llama |
| Gemma 2 2B | about 4 GB | about 1.6 GB | not needed | local | none |
| Gemma 2 9B | about 8 GB | about 5.5 GB | one helps | local or remote | Ollama, Gemini, OpenRouter |
| Gemma 2 27B, Gemma 3 27B | about 20 GB | about 16 GB | one helps a lot | remote or local | Ollama, Gemini, OpenRouter |
| Gemma 3 4B | about 6 GB | about 3.3 GB | not needed | local | none |
| Gemma 3 12B | about 10 GB | about 8 GB | one helps | local or remote | Ollama, Gemini, OpenRouter |
| Qwen 2.5 0.5B | about 1 GB | about 400 MB | not needed | local | none |
| Qwen 2.5 3B | about 4 GB | about 2 GB | not needed | local | none |
| Qwen 2.5 7B | about 8 GB | about 4.7 GB | one helps | local or remote | Ollama, OpenRouter, DeepInfra |
| Qwen 2.5 14B, 32B | about 24 GB | about 20 GB | one helps a lot | remote or local | Ollama, OpenRouter |
| Qwen 2.5 72B | about 48 GB | about 47 GB | several GPUs | remote | OpenRouter, DeepInfra |
| Mistral 7B | about 8 GB | about 4.1 GB | one helps | local or remote | Ollama, OpenRouter |
| Mistral Nemo 12B | about 12 GB | about 7 GB | one helps | local or remote | Ollama, OpenRouter |
| Mixtral 8x7B | about 48 GB | about 26 GB | two workstation GPUs | remote | OpenRouter |
| DeepSeek R1 1.5B | about 3 GB | about 1.1 GB | not needed | local | none |
| DeepSeek R1 8B | about 8 GB | about 4.9 GB | one helps | local or remote | Ollama, OpenRouter |
| DeepSeek R1 32B | about 24 GB | about 20 GB | a workstation GPU | remote or local | Ollama, OpenRouter |
| DeepSeek V3 | a server's worth | about 400 GB | several server GPUs | remote | OpenRouter, DeepSeek's own API |
| Phi 3.5 3.8B | about 6 GB | about 2.2 GB | not needed | local | none |
| Phi 4 14B | about 16 GB | about 9 GB | one helps a lot | local or remote | Ollama, OpenRouter |
| Llama 3.2 3B | about 4 GB | about 2 GB | not needed | local | none |
| Nemotron 3.5 Bolt E2B | about 3 GB | about 2 GB | not needed | local | none |
| Nemotron 3.5 Bolt E4B | about 6 GB | about 4 GB | not needed | local | none |
| Gemma 4 12B | about 8 GB | about 8 GB | not needed, one helps | local | none |
| Gemma 4 26B A4B | about 16 GB | about 16 GB | not needed, one helps | local | none |
| Gemma 4 31B | about 24 GB | about 19 GB | one helps a lot | remote or local | Gemini, OpenRouter |
| Muse Glimmer 1.5 | about 32 GB | about 20 GB | one RTX 4090, or a Mac with 32 GB | remote or local | OpenRouter |
| Nemotron 3.5 Lightning 30B | tens of GB | about 60 GB | a workstation GPU | remote | a provider serving those weights |
| Nemotron 3.5 Super 120B | a server's worth | about 240 GB | several server GPUs | remote | a provider serving those weights |
| Gemini 4 Carbon, Neon, Helium | none here | none | none | remote | Gemini |
| Claude Sonnet 4.5, Opus 4.1, Haiku 4.5 | none here | none | none | remote | Anthropic |

### How each model runs, said plainly

Every model carries one of these answers, and `models` prints it on its own line
under each model, so it can be heard rather than worked out:

- **download it here and it runs on this computer**: Ollama fetches it and the
  assistant runs it locally, with no key and nothing leaving the machine.
- **both: download it here, or through an API**: it can be downloaded and run
  locally, and a provider also serves it.
- **through an API**: it runs at a provider, with your own key.
- **neither yet: listed here, but not wired**: it is a real model, but this
  assistant cannot run it or reach it yet, and the table says so.

Open source, for the ones that are: Llama, Gemma, Nemotron, Qwen, Mistral,
Mixtral, DeepSeek R1 and V3, Phi, Muse Glimmer, Kokoro, Piper, Coqui, F5-TTS,
Qwen-TTS, CosyVoice, ChatTTS, OpenVoice, Fish Speech, Tortoise, Zonos, Dia,
Kani-TTS, MMS and the rest of the speech list. Gemini and Claude are proprietary
and are reached only through their APIs, which the table says too.

OpenClaw is wired, not merely named: `openclo` checks the program, `openclo
connect` sets it up, `openclo ask` hands it a task, `openclo channels` lists what
it can reach, and `openclo send` sends a message, with tests for each path.

Every command that needs a model shows both routes the moment one is missing:
`ask`, `chat` and `code` answer with the same three clean choices, the small
local models and the providers with their key pages, rather than a sentence
telling you to read the setup. Nothing in the app is a paragraph you have to
read to find the way forward.

`models` prints this for every model it knows, with the same five facts, and
says plainly when something is unknown instead of guessing. `setup`, then 1,
offers the three small ones with the exact `ollama pull` line for each; the
assistant never downloads weights itself.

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
- Nothing installs itself. `install` only runs an installer file you name, shows
  the exact line and the file's SHA-256 first, and asks you to type INSTALL
  every time.
- OpenClaw is never installed, started or configured by this assistant, and no
  key of yours is passed to it silently.
- A message sent through OpenClaw shows its exact text and recipient first and
  needs a typed `yes`. Nothing is sent from your account without that.
- A model may run only the eight safe commands named above, and the answer says
  what it ran. Nothing that deletes, changes a setting, spends money or shuts
  down is on that list. Those commands are offered to a model reached over a
  link; a model running on this computer answers in words only, because the
  small ones ask for a command badly.

### What is checked before anything runs

This part is adapted from the [Freefall](https://github.com/walidboulanouar/freefall)
project, which is MIT licensed; what was taken, and what was only read, is
listed file by file in `third_party/freefall/NOTICE.md`.

- Every command passes one check first, in one place, so a line you type, a
  step of a plan and a command a model asked for are treated the same.
  Dangerous shell text is refused outright: deleting, reformatting a disk,
  stopping the computer, turning Windows Defender off, clearing an event log,
  or starting a second copy of this assistant. `type` and `install` are where
  that text can arrive, so they are where it is refused, in plain words.
- Clicking a control whose own name says Delete, Send, Pay, Sign in or Sign
  asks for the typed word first, and clicking by number is checked against the
  name you just heard. A key combination that closes a window or deletes for
  good asks too. Nothing else gains an extra question.
- During a plan, Escape twice stops everything, and using the keyboard or the
  mouse stops it at the next step rather than in the middle of one. Only one
  copy of the assistant may drive the screen at a time.
- `appnote` keeps instructions for one app only: `appnote add notepad sign
  with Best, Sam` applies while Notepad is in front and nowhere else. It cannot
  turn off any of the above, because the check never reads it.

One boundary, stated once: this assistant does not change its own source code,
does not download code and run it, and does not install anything by itself. It
is a program you can read, and every change to it comes from a person who
decided to make that change. An assistant that rewrites itself cannot be
checked by the person relying on it, and that would cost more trust than it
saves. When something is wrong, `report` collects what a maintainer needs, and
the change happens in the open, where you can see it.

What this assistant will not do, and why: it does not shut down, restart,
lock, delete, or type into another window until you turn that on, and even then
it asks for a typed word first. It does not run programs on your behalf, change
its own code, or send anything anywhere without being asked. That is not a
refusal to help; it is what makes it safe to leave open while you work. Every
other command it has runs without asking, because it only reads, counts,
speaks, or opens something you named.

Never enabled in this version:

- A microphone that is always on. `listen` opens it only when you type
  `listen`, says so out loud when it opens, and closes it the moment you say
  "stop listening" or press Control C. `mic` says whether spoken commands can
  work on this machine at all, and when they cannot it says why.
- Automatic updates. The command `update` only looks: it reads the project's
  public releases and tells you a newer version exists. It never downloads,
  never replaces a file and never installs anything.

Settings live in `%APPDATA%\AllInOneAssistantPro\config.json`. Notes live
beside them in `notes.json`. Nothing is sent anywhere.

## The settings screen

Type `menu` and press Enter. The screen is a short list of numbers, read out
as well as printed:

1. Voice: on or off
2. Voice to use: which of the voices on this machine, and `preview hindi` speaks a sample first
3. Speaking speed: minus 10 to 10, zero is normal
4. Voice engine: which one speaks
5. AI model: which model answers `ask`, on this machine or over the internet
6. AI provider: which service answers, and whether its key is set
7. What it calls itself
8. What you mostly do here: student, developer, writer, researcher, general
9. Microphone: on or off, and this switch is his to use whenever he wants
10. If a local model fails, use: which provider answers when a model installed
    here will not run, and which model to ask for there
11. Check for updates
12. Read out every setting, with what each one does
13. Close the settings screen

Type a number, press Enter. Every choice is confirmed out loud, and an empty
answer closes the screen without changing anything. `voices` lists the voices
by name. The same values are in the settings file, and `settings set name
value` still works for everything the screen does not show.

## Timers that keep running

A timer is written down as soon as it starts. If the window closes, or the
laptop is switched off, the timer is picked up again the next time the
assistant starts, with the time that is really left. A timer that finished
while the assistant was closed is not lost either: on the next start it says
"Timer 2 finished while the assistant was closed: exam".

That file is `timers.json`, beside the settings. Deleting it cancels the
timers that were waiting in it.

## When something is wrong

Type `doctor`. It runs a check of everything it can check on this machine and
prints one line for each, marked OK, WARNING or MISSING:

- Python: the version, and whether it is new enough
- Voice: which one was found, and whether it is on
- pywin32, pyttsx3, psutil, send2trash, pyautogui: installed or not, and what
  each one adds
- Settings folder: whether the assistant can write to it
- GitHub: whether the update check can reach it. This is the only check that
  needs a connection, and a failure there is only a warning
- Commands: how many are loaded

If something does not work, run `doctor`, then `repeat` to hear the last answer
again, and send the whole `doctor` report with the bug. It says what is
missing without needing to guess.

## Reporting a problem

Type `report`. It builds a short text you can paste into a GitHub issue: the
version, your Python, the voice engine, what you typed, what you heard, the
checks that are not OK, and the last lines of the error log. Your home folder
is shortened to `%USERPROFILE%` and no address, name or note goes into it.

It also saves the same text to `problem-report.txt` beside the settings, so you
can attach the file instead of pasting.

Add one line at the top saying what you expected and what happened instead.
That is the part only you can write.

## Downloading a model from inside the app

The window has a **Download a model** button, Ctrl+D, a menu item, and the
command `download`, and the console has F11. Choose a model from the list, and
it is downloaded, made the chosen model, and then tried with a short question.
The answer says whether it worked. If it did not, the app names the same model
over the API and switches to it when a key is set; otherwise questions go to the
provider set under If a local model fails.

Ollama has to be installed and running for a model to be downloaded and used on
this computer. If it is not, the assistant says so, gives the download page,
and changes nothing.

## Checking for a newer version

Type `update`, press F8, or choose 9 on the settings screen (`menu`). The
assistant reads the project's public releases on GitHub,
compares the newest one with the version you are running, and answers in one
of three ways:

- a newer version exists, with its exact link, a short summary of what changed
  in that release, and three choices: copy the notes, close the notice, or open
  the download page
- you have the newest version, with the project page
- it could not check, because there is no network, and it says so

The summary comes from this project's own `CHANGELOG.md`, read at that
release's tag, so it matches the release rather than a second description
written by hand. Once you close a notice it does not come back in that session;
`update notes` shows it again on purpose.

Nothing is downloaded, nothing is replaced, and nothing is installed. When
there is something newer, install it the same way you installed this copy: run
the newer setup program over the old one. Your settings, notes, timers and
skills stay where they are, in `%APPDATA%\AllInOneAssistantPro`, which the
uninstaller does not touch. `version` shows the version you are on and where
the settings live.

The button in the window, and item 11 on the settings screen, run that same
check through one shared piece of code, so they cannot disagree. Both of them
can go further than the typed command: when there is a newer version with a
file for this machine, they offer Download and install, which downloads it,
shows the progress, and starts it after you say yes. The typed `update` command
only tells you what it found.

## What is built, for which machine

Every artifact name carries the platform and the architecture, and `version`
prints the architecture it is running on.

| Platform | Architecture | What the run produces | Produced by a run so far |
| --- | --- | --- | --- |
| Windows | x64 | the setup wizard, and the single .exe | the setup wizard up to 2.1.0; newer builds were still queued |
| Windows | x86 (32-bit) | the single .exe | **not built from 7.1: Windows is 64-bit only** |
| Windows | arm64 | nothing | **not built: no generally available runner label** |
| Linux | x64 | a single file and a `.deb` | the single file, yes. The build machine is Ubuntu 22.04 on purpose: a program built on a newer Ubuntu asks for a newer C library than Debian 12 or Ubuntu 22.04 have and will not start there |
| Linux | arm64 | a single file and a `.deb` | yes, the single file. The ARM64 runner is only offered as Ubuntu 24.04, so this file asks for a newer C library than Debian 12 or Ubuntu 22.04 have and needs a matching new system |
| macOS | arm64 (Apple silicon) | a single file, a universal2 file and an Intel build | yes, all three |
| macOS | x64 (Intel) | an Intel build, made on the Apple silicon runner | yes, and the universal2 file runs on Intel Macs too |

One cell is deliberately not attempted. `windows-11-arm` is not a generally
available runner label. The Intel Mac build is made on the Apple silicon runner
with `--target-arch`, so no retired `macos-13` runner is needed. A job whose label does
not exist does not fail: it queues forever, which looks like a slow machine and
is not. So those two are marked not built rather than left waiting.

Nothing in that table is a claim about whether the program runs there. A green
cell means the tests passed on that machine and the build tool produced a file.

## The Windows setup program

The installer is a normal Windows wizard, keyboard only from start to finish: Tab
moves, Space chooses, Enter goes on. Every page is a stock Inno Setup page, so
nothing takes focus from where a screen reader expects it.

1. **Welcome**, with the name and version in the title bar and on the page.
2. **Licence**: the MIT text, with "I accept the agreement". Next stays disabled
   until it is chosen.
3. **Privacy policy**, the same words as [PRIVACY.md](PRIVACY.md).
4. **Install folder**, with a sensible default.
5. **Start menu folder**.
6. **Shortcuts**: a desktop icon if you want one.
7. **Ready to install**, with the version in the summary.
8. **Progress**, then **Finish**, with "Launch All-in-One Assistant Pro" ticked.

It never installs silently unless you pass a silent switch yourself. The
uninstaller removes the program and the documents it copied, and leaves your
settings, notes, to-dos, timers, chats and skills where they are.

The installer is self-contained: **you do not need Python installed.** The build
bundles the interpreter and the standard library into one program, and this
project has no third-party dependencies. It bundles no voice engine, no model and
no weights, because none are needed. On a clean Windows machine the voice it uses
is the one built into Windows, through PowerShell's System.Speech.

## The Windows installer

`installer/All-in-One-Assistant-Pro.iss` is an Inno Setup script. It builds a
normal Windows installer from the exe that `build_exe.bat` produces: a Start
Menu entry, an optional desktop icon, the licence, and an uninstaller.

The build runs on GitHub, because an installer can only be made on Windows:

- `.github/workflows/build-installer.yml` builds the exe with PyInstaller on a
  Windows machine, compiles the installer with Inno Setup, and attaches it to
  the release for that tag.
- Push a tag such as `v1.1.0`, or run the workflow by hand from the Actions
  tab, and the installer appears on the release page a few minutes later.

docs/INSTALLER.md has the steps, including the one manual step and what to do
if the workflow cannot run.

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

## Building the .exe: one flag that matters

The command modules are imported by name at run time, so a single-file build
made without `--collect-submodules assistant` starts and then stops with
`No module named 'assistant.commands.core'`. The workflow and `build_exe.bat`
both pass it. If you build by hand, pass it too:

    python -m PyInstaller --noconfirm --clean --onefile --collect-submodules assistant --name All-in-One-Assistant-Pro --console main.py

## Running the tests

    python -m unittest discover -s tests -t . -v

909 tests. They need no Windows, no internet and no extra packages. The AI
tests start a small server of their own on this machine. One test is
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
- The update check says it could not check. That is the network, not the
  assistant: it needs one connection to read the project's releases. Every
  other command works offline.
- Something is missing or does not work. Type `doctor`. It lists what it found
  and what to install.
- Nothing happened at all. Every command answers something. If the window
  stays quiet, it may have lost focus: press Alt+Tab.

## Project layout

- `main.py` starts the assistant.
- `assistant/nlu.py` understands ordinary sentences and turns them into
  commands.
- `assistant/updates.py` reads the project's releases and compares versions.
- `assistant/ai.py` talks to a remote model, or to a local one if asked.
- `assistant/commands/ai_cmd.py` is `ask` and `models`.
- `assistant/commands/todo_cmd.py` is the to-do list.
- `assistant/commands/tools_cmd.py` is counting, arithmetic, folders,
  processes and the network.
- `assistant/commands/menu_cmd.py` is the settings screen.
- `assistant/commands/doctor_cmd.py` is the self-check.
- `assistant/commands/report_cmd.py` builds the problem report.
- `assistant/skills.py` loads the skills you install, and stages what a model
  writes.
- `assistant/commands/skills_cmd.py` is `skills` and `propose`.
- `assistant/modeltools.py` is the short list of commands a model may run,
  and the check that refuses anything else.
- `assistant/catalog.py` groups the generation models and the speech models for
  the `models` command, with a line on what computer work each model suits.
- `assistant/shortcuts.py` is the function-key handling for the prompt.
- `PRIVACY.md` is what the installer's privacy page shows.
- `installer/All-in-One-Assistant-Pro.iss` is the Windows setup program.
- `assistant/openclo.py` is the thin bridge to OpenClaw, and
  `assistant/commands/openclo_cmd.py` is the `openclo` command.
- `assistant/commands/install_cmd.py` is `install`, which runs an installer you
  name after showing the exact line and asking for the word INSTALL.
- `assistant/cli.py` is the prompt, the loop and the error handling.
- `assistant/registry.py` is where commands are declared.
- `assistant/speech.py` is the voice and its fallbacks.
- `assistant/commands/` holds the commands, one module per area.
- `tests/` holds the automated tests.
- `tools/make_command_list.py` rebuilds the command list above.
- `docs/` holds the testing notes and the publishing steps.
- `build_exe.bat` makes a Windows exe.
- `installer/` holds the Inno Setup script.
- `.github/workflows/` holds the build that makes the installer on GitHub.

## Skills: new commands, added on purpose

A skill is one small Python file in your own folder, with a name, a
description, an example, and a function that does the work. The assistant loads
them at start and lists them with `skills`.

    propose a command that counts the vowels in a word

`propose` asks the model you configured to write the file. It is written to a
staging folder, never to the live one, and it is shown to you in plain words
first: what it says it does, how it is used, how big it is, what it imports, and
whether it uses anything that can start another program. Nothing generated runs
at that point.

Then it asks one question: add it now? A yes does the rest on its own, with no
second or third confirmation. The file moves into the skills folder, the
command is registered while the assistant is still running, and you get one
line back: what was added, what it does, and how to use it.

    Added vowels. It does this: Counts the vowels in the words you type. Use it with: vowels <text>. It works now, and skills lists it.

A no leaves the file in staging, where it cannot run. Install it later with
`skills install <name>`, which shows the same summary and asks the same single
question.

`skills remove <name>` takes one away, and it leaves the command list at once. A
skill file that is broken is skipped at start instead of stopping the assistant.

What this is not: the assistant does not rewrite its own source, does not edit
existing commands, and does not run anything a model wrote until you have said
yes to that exact file. You decide; it proposes.

## Running an installer you already have

`install` runs one installer file that you name. It never fetches anything and
never picks a file for you.

    install C:\Users\you\Downloads\thing-setup.exe

Before anything runs, it shows the full path, the size, the SHA-256 of the file
so you can compare it with the publisher's, and the exact line it would run.
Then it asks you to type INSTALL. A plain yes is not enough, and the answer is
never remembered: the next installer asks again.

It can run Windows `.exe`, `.msi`, `.msix`, `.appx`, `.bat`, `.cmd` and `.ps1`
files on Windows; `.sh`, `.deb`, `.rpm` and `.AppImage` files on Linux; and
`.pkg` and `.command` files on macOS. It refuses a `.dmg`, a `.zip` and an
unknown file type, and it says why. It also refuses anything inside the skills
staging folder, because that is where a model's writing waits for review.

Two things to be clear about. The assistant does not check the file's signature
or scan it; you decide whether to trust the installer, and the SHA-256 is there
so you can compare it with the publisher. And an installer can change the
computer in ways nothing undoes, so the sentence "nothing is undone afterwards"
is on the screen before you type INSTALL.

## Where things are

- docs/README.md lists every document.
- ROADMAP.md says what is done, what is next, and what will not happen.
- SECURITY.md says what the program touches on your computer, and how to report
  a security problem privately.
- CHANGELOG.md says what changed in each version.

## For whoever maintains this repository

**Do not delete `docs/google78d04e375c9e4507.html`.** It is Google's site
verification file for the landing page, it must contain exactly one line and
nothing else, and removing it un-verifies the site. Leave it where it is, and do
not reformat it as HTML.

The social preview card is at [docs/social-preview.png](docs/social-preview.png),
1280 by 640, dark background, the name and one line in large type. GitHub takes
it from Settings, then Social preview, which has no API; upload that file there.

## Maintainer and contact

Maintained by Ayush Kumar Sahu, who can be reached at
ayushkumarsahu836@gmail.com. That address is public on purpose: it is where a
developer, a teacher or anyone using this should write.

For a security problem, please use the address in [SECURITY.md](SECURITY.md)
rather than a public issue.

## Contributing

Yes please. See CONTRIBUTING.md. Bug reports are as welcome as code, especially
from Windows users and screen reader users.

## Licence

MIT. See LICENSE. Use it, change it, share it.

## Setting up a provider, written for a screen reader

The step-by-step guide is [docs/API-SETUP.md](docs/API-SETUP.md): one section per
provider, each saying where the key comes from, where it is pasted, and how to
check it worked with `aimodel`, `model` and `ask`. It is reachable from the
assistant itself with `keys`, and the Ollama steps are also printed by
`setup ollama`.
