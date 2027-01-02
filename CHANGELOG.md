# Changelog

## 8.0.0 - 2027-01-02

### What you gain

- A command word said wrong now reaches the right command. kloj, klos, क्लोज़
  and क्लोज all mean close; vedar and वेदर mean weather; poj and पॉज़ mean pause;
  ple and प्ले mean play. The words are compared by the consonants that carry
  them rather than by spelling, so a recogniser writing Hindi sounds in English
  letters, or English sounds in Hindi letters, no longer loses the command.
- Hindi word order is read properly. "तिमर सेट करो" and "timar set" are both
  "set timer", because the verb that carries the sentence is moved to the front,
  and the करो after it is dropped. "read note open" is "open notepad".
- A program name said without a verb opens the program: "file eksaplorar" and
  "फाइल एक्सप्लोरर" both open File Explorer. It is announced before it happens,
  never done quietly, and only when exactly one program matches.
- The sound is conditioned before the recogniser sees it: the rumble and the
  steady noise of the room are taken out and a quiet phrase is brought up, so a
  microphone with Windows enhancement switched off has less to lose.
- The names and commands he says are now given to the recogniser as words it is
  likely to hear, which is what keeps Excel from coming back as something else.
- A phrase that came back with no command in it is heard again with the language
  forced the other way. It is the same sound, read twice, and the second reading
  is used only if it is a command. Auto by default: on for a command said at the
  microphone, off while live listening, and it can be set with stt_second_ear.
- A phrase is never reported as unheard because the voice gate passed over it:
  the gate is tried again, looser, and then not at all, before anything is said.

### What was wrong

- The model provider the app came with, GitHub Models, was closed by GitHub on
  30 July 2026. Nothing was being sent anywhere and nothing said so. There is no
  substitute default: if a provider and key are set they are used, otherwise the
  assistant works with what is on this computer and says so once, in one
  sentence, the first time a model is asked for. Audio never leaves the machine.
- The clock tests wrote the year down as 2026 and would have gone red on the
  first of January. They ask the clock now.

## 7.11.0 - 2026-12-31

### What you gain

- A model now sits behind the correction, for the words the rules cannot settle.
  He asked for it so that the correction works across languages, not only for the
  misspellings written in English letters.
  - It is only asked when the rules have run out: a word that could be two known
    things, or "open" followed by a name the app does not know at all - which is
    where a Hindi or heavily mangled name lands. Everything the rules settle is
    settled without it, which is nearly every phrase.
  - The question is closed. The model is given what he said and the list of names
    the app already has, and it may answer with one of those or "none". An answer
    outside that list is thrown away, so it cannot invent a command, and it is
    never asked to write one.
  - It runs on the model he has already set up for `ask` and `chat`: Ollama on
    this computer if he runs one, otherwise the provider whose key he entered.
    No new setting, no new key, no new download. Clearing the model turns this off
    with it.
  - When it answers, he hears it: "I heard yoonik goy and took it as Unigram",
    then the answer. When it answers "none", or is wrong, or is too slow, the
    phrase is read back and asked about, as before, and nothing runs.
- A machine with no model, no key or no network behaves exactly as it did before.
  Nothing is said about a network problem, and the phrase is not made slower by
  it: the app looks at the route once, and if it is not there the model is left
  alone for ten minutes. Measured on this machine with the network blackholed: one
  phrase at 0.25 s, then 1.5 ms per phrase.
- The correction line is said once. When he says the same thing again within
  twenty seconds the words are still put right, but the line is not repeated on
  top of the answer.

### What it costs

- Nothing when the rules settle the phrase: the correction adds about 1 ms to a
  phrase. When the model is asked it adds one short round trip, capped at 1.5 s.
- Privacy: what leaves the machine is the text of that phrase, never audio, and
  only for a phrase the rules could not settle.

## 7.10.0 - 2026-12-31

### What you gain

- It puts the words right before it acts on them. This is the thing he reported:
  the microphone hears him and the recogniser writes down something close to what
  he said, and then the app took those words literally - so a name written
  slightly wrong became a command nobody has, and he got no answer at all.
  - Every phrase now passes through one correction step before anything runs.
    The words are compared with what the app actually knows: its commands and the
    other names for them, the programs it can open, the folders it uses, the
    screen readers, and any name he has added with `names add`.
  - A word one letter out, or two letters the wrong way round, or a name split in
    two, is put right: "exel" is Excel, "timres" is timers, "uni gram" is
    Unigram, "google crome" is Google Chrome, "file exploer" is File Explorer.
    A pair that starts with "a", "the" or "my" is never joined, so his own
    sentence keeps its words.
  - It says which command it took. When a word was put right, one short sentence
    comes before the answer - "I heard exel and took it as Excel" - so a
    correction is never silent.
- It does not guess. A word that could be two known things - "timr", which is
  both "time" and "timer" - is left exactly as heard, and the phrase is read back
  and asked about: nothing runs until he says yes. It never quietly runs a
  different command from the one he meant.
- It never edits his own words. Dictation is his text, mis-hearings included, and
  the correction is off for it. Ordinary sentences are left alone too: "the door
  is open" stays as it is, even though "door" is one letter from the command
  "dir".
- A program it cannot find now asks one question instead of only refusing: "I
  could not find a program called xcel. Did you mean Excel? Say open Excel to
  open it." That is the dead end he kept hitting, turned into the next thing to
  say.

### How this was checked, and what it does not prove

- Six phrases were synthesised and read through the same engine and settings the
  app uses: "open excel", "open unigram", "open notepad", "open chrome", "timers"
  and "weather". Every one came back correct and the correction changed nothing -
  which is the honest result, and the reason this work is aimed at the near miss
  rather than at clean speech.
- The repairs themselves are proved by tests: 1584 of them, including that a
  name is never broken into a command ("file" is one letter from "files"), that a
  short word is never touched, that an ambiguous word is reported rather than
  chosen, and that dictation keeps every mis-hearing.
- What it does not prove: that a particular mis-hearing in his room is one letter
  from the right name. A transcript that names a different real thing - the
  recogniser writing "Notepad" when he said "NVDA" - is not a spelling mistake,
  and no spelling rule should turn it into one. That one is answered by the
  program's own name list and by asking, not by this layer.

### What is not in this version, and why

- Driving a program from inside it - filling a sheet, moving between slides,
  using a program's own menus - is still the next version, by his own
  instruction: opening, asking what he wants to do and closing are done properly,
  and the rest needs each program's own accessibility tree and one command per
  thing.

## 7.9.0 - 2026-12-30

### What you gain

- It hears the names you say. You said "Unigram" and it heard "N", then opened
  whatever that letter found. Three things were wrong, and all three are fixed.
  - **The names are given to the recogniser before it listens.** Unigram,
    Telegram, NVDA, JAWS, Notepad, Chrome, File Explorer and the rest, plus the
    folders you open and any name you add yourself, are put in front of it as the
    context for the sentence it is about to read. A word it has been shown is a
    word it is far more likely to write down.
  - **What it hears is put right against the same list.** "uni gram" becomes
    Unigram, "note pad" becomes Notepad, "nvdia" becomes NVDA, "file exploer"
    becomes File Explorer, and each name comes back spelled the way the program
    spells it. Only one name can fit, or nothing is changed: "open code" stays as
    it is, because "code" is one letter from "node" and from "codes" and a
    spelling cannot settle which you said.
  - **The Hindi ear no longer overrules a correct reading.** This is what
    actually happened to "Unigram". The streaming model is a Hindi model: it
    writes an English sentence in Hindi letters, and its reading of "open
    unigram" is "ओपन यूनिक गोय", which is not a word in any language. That
    reading used to be taken whenever it was written in Devanagari - which is
    always - so the correct reading was thrown away and the app acted on the
    Hindi model's guess at it. Now it is used only when the phrase engine heard
    Hindi too, or wrote Hindi letters itself, or heard nothing at all.
- It listens in the language you are speaking, with nothing to set, in every
  language it can hear. The language switch is gone from the settings, and no
  language is handed to the engine any more: each phrase goes over as it was
  recorded, and the language is worked out from that phrase alone. A Hindi
  sentence and an English one in the same minute are each read in their own
  language, and so is a sentence in German, Tamil, Spanish or Russian; a value
  left in an older copy of the settings cannot force one on you. A language the
  streaming model cannot handle is read by the phrase engine, which is the ear
  that can write that language at all - never guessed at by a Hindi model.
- Live listening takes one clean reading of the whole sentence instead of
  answering the middle of it. The reading that arrives while you are still
  speaking is still shown, and it is no longer acted on: the phrase ends when you
  have stopped and a full second of quiet has passed, and the finished phrase is
  read. That gives back about half a second and buys a correct sentence.
- A program name cut down to one letter is not acted on. "Open N" is a word
  lost, not a command: live listening keeps the phrase open instead of opening
  whatever that letter found, and if it does reach the program command it says
  the name was too short rather than searching for it.
- It asks what you want to do in the program it just opened, in that program's
  own words. Open Excel and it asks what you want to do in Excel, with a few
  things that are done in Excel; Word asks about documents, File Explorer about
  files and folders, the calculator offers to do the sum itself. The browser is
  asked the browser's question - an address, a search, or a saved page - and no
  other program is ever asked it.
- Closing a program is said in the same terms: closing Excel says what happens to
  unsaved work, closing the browser says the tabs go with it, and a program it
  does not know is closed with no invented remark.
- The microphone is chosen and read properly, on every system.
  - A virtual cable, a stereo mix or a loopback is skipped when a real
    microphone is there. One of those hears the computer rather than the room,
    and if the system has one as its default input, the app was listening to it.
  - A microphone that will not open at 16 kHz - which plenty of USB ones will
    not - is opened at 48 kHz and then at 44.1 kHz, and the sound is read across
    to 16 kHz as it arrives. Before this, those microphones failed with
    "invalid sample rate" and nothing was heard at all.
  - A quiet phrase is lifted before it is read: to a level the model can work
    with, capped at +18 decibels, and never past full scale, so a quiet
    microphone stops coming back as a guess. A loud phrase is not touched.
  - Each phrase is read on its own. The sentence before it is no longer context
    for it, which is one way a word turns into a different word with no sound
    behind it.
- `names` is a new command: it lists the words the microphone expects, adds one
  ("names add Kumbhakar"), removes one, or puts the list back. The same list is
  in the settings as "Words it should know", and "Microphone" there chooses which
  device to listen to. Both are ordinary labelled controls, reachable by Tab,
  with a spoken name and a tooltip that a screen reader reads.
- The release carries all three systems. The Linux program for both
  architectures and both .deb packages sit on the same tag as the Windows setup
  and the three macOS builds, so one release page has a file for every machine
  the app builds for. The Linux files were attached from that build's own
  output; the workflow step that does it by itself is written and waiting for a
  token allowed to change workflow files, which the one used here is not.
  Nothing in this version is Windows-only: the microphone is chosen and read with
  the same code everywhere, the quiet-phrase lift and the resampling are plain
  arithmetic, the names list and the program questions are text, and every
  Windows-only command already says so in words on another system.

### How this was checked, and what it does not prove

- **Measured.** Twelve spoken phrases were synthesised, each naming a program,
  and read back through the same engine and settings the app uses, on a computer
  with no microphone: every one of the twelve names came back correct with and
  without the name list, so on clean speech the list is not what makes it work.
  What it changes there is the spelling: JAWS instead of Jaws, WhatsApp instead
  of whatsapp. Its cost is 0.2 of a second a phrase (3.97 to 4.17 seconds).
- **Measured, and this is the defect itself.** The streaming Hindi model was run
  over the same audio. It heard "open unigram" as "ओपन यूनिक गोय" and "open
  nvda" as "वो पेन एन पी". The old rule took those readings over the phrase
  engine's correct ones. That is the "N" he reported.
- **Measured, and it is why the guard exists.** With heavy noise under a quiet
  voice every setting failed, and the name list made the failures look like
  names: "open nvda" came back as "Open Notepad". A plausible wrong name is
  worse than none, which is why the confidence gate that reads a doubtful phrase
  back is unchanged, and why a one-letter target is refused outright.
- **Not proved:** how much this helps in his room, with his microphone and his
  accent. That is the one thing only his machine can show.

### What is not in this version, and why

- Driving a program from inside it - filling a sheet, moving between slides,
  using a program's own menus - is not here. Opening, asking what he wants to do,
  and closing are done properly; the rest needs each program's own accessibility
  tree and a command for each thing, and a half-working version is worse for him
  than none, because he cannot see that it went wrong. Every command is one
  function with one decorator, so the next version adds them without touching
  anything else.
- The macOS build is Apple silicon only: GitHub has retired its Intel macOS
  runners, so there is no x64 Mac build to attach. The README says so.

## 7.8.1 - 2026-12-29

### What you gain

- It hears the end of your sentence and acts on it sooner. Three things stood in
  the way, and none of them was the microphone:
  - the streaming ear was read from its files on disk for every phrase, and on a
    cold start that reading is slower than the phrase itself. It is read once
    now, and every phrase uses the one copy.
  - both ears are read in when live listening starts, in the background, so your
    first sentence is not the slow one.
  - a reading that plainly reads as a command is acted on after 0.35 of a second
    instead of 0.55. A reading that trails off on a word that could still be
    growing - "search for", "open the" - keeps the full wait, and anything that
    is not a command still never ends the phrase. Dictation and the words as
    they arrive are untouched.
- The time in another city answers properly on Windows. The program now carries
  the world's time zone database inside it, so the clock it reads is the real
  one, laws and all, rather than only the built-in table. That closes the one
  city the table could not answer for: Casablanca drops an hour for Ramadan,
  which is not a rule that can be written down once.

### How this was checked, and what it does not prove

- The timing is proved on the pipeline, not in a room: the time from the
  microphone closing to the action is written into the log, so builds can be
  compared on your own machine. How it feels by ear is your machine's to show.
- The time zone database is proved on the Windows runner: with no system
  database to read, the build answers London and Casablanca from the package
  that travels inside it, and the bundle is checked to contain it.

## 7.8.0 - 2026-12-29

### What you gain

- It calls itself by its own name. The default is "All-in-One Assistant Pro",
  and you can give it any name you like in the settings: the window title, the
  greeting, the line it says when you wake it, and the answers it gives all use
  that name. Before this, the model was never told what it was called, so when
  you asked it invented a name of its own - which is where "Jarvis" came from.
  It is now told, in the first line of every question, and told never to invent
  a different one.
- Eight everyday commands that were missing, all of them usable by voice:
  - "spell necessary" - says a word letter by letter, in letter names you can
    hear, because a word you cannot see cannot be checked any other way.
  - "convert 10 km to miles" - length, weight, volume, time and temperatures,
    and it refuses to mix two different kinds rather than guessing.
  - "how many days until 23 january" - days until a date, or since one.
  - "what time is it in london" - the time in another city and how far ahead or
    behind it is.
  - "flip a coin", "roll a dice", "pick tea or coffee" - a fair answer from your
    own list.
  - "what is 15 percent of 2400", "45 out of 60" - the sum people do in their
    head and get wrong.
  - "speak slower" and "speak faster" - the voice's speed, without going into
    the settings, and it stays where you leave it.
- "What time is it in london" answers on Windows too. Windows comes with no
  list of the world's time zones, and the command was reading one, so on a
  Windows machine it could only say it did not know. The app now carries the
  clocks itself: the same answer as before on every other machine, and the
  right answer on Windows, summer time included. Every city in its list is
  checked against the world's time zone list, hour by hour, by a test.
- The settings already carry the multilingual speech options: the hearing
  language set to automatic (whichever language it hears, with ninety-nine to
  choose from), the Hindi streaming model for a sentence spoken in Hindi, and
  multilingual voices among the voice engines. Nothing was missing there.

### What is not solved yet

- The screen reader's voice in the one case that is hardest: when you talk
  while NVDA is talking, the copy of its voice is subtracted only when the fit
  is strong enough to be sure of, and a poor fit falls back to the older rule.
  A real room is still the part only your machine can show.
- A command no longer needs the name in front of it, so a sentence in the room
  that happens to be a command will run it. Everything that is not a command
  still leaves no trace.

## 7.7.9 - 2026-12-29

### What you gain

- Your screen reader no longer gets into your command. When NVDA is reading and
  you talk over it, the microphone hears both; the copy of NVDA's voice that
  comes back through the microphone is now subtracted from it before the words
  are worked out, so what is recognised is you. It only does this when it can
  match the two closely enough to be sure of what it is removing. When it
  cannot, it subtracts nothing and behaves exactly as 7.7.8 did, so the worst
  case is the app you already have.
- The live listening button says what it is doing, in words: "Live listening,
  on", "Live listening, off", or "Live listening, on, asleep" while it is in
  standby. A screen reader reads the state with the button, so it is the same
  answer whether you listen or look, and it follows the app when it puts itself
  to sleep or comes back.

### What to know before you use it

- A command no longer needs the name in front of it, which is what you asked
  for. The other side of that: a sentence in the room that happens to be a
  command will run it - "shut the window" closes the window. Everything that is
  not a command still leaves no trace at all. Speaker recognition is what would
  make this stricter later.
- The subtraction is proven on signals built for the test, not in a real room:
  a known sound standing in for the screen reader, at a room's delay and level,
  with a different known sound standing in for you, checking what the recogniser
  was given. Your room - your speakers, your microphone, your NVDA at your
  volume - is the part only your machine can show. If it gets worse rather than
  better, say so: it is meant to be invisible when it cannot help.
- If the output device cannot be read at all on your machine, nothing is
  subtracted and nothing is dropped: the app hears the room as it did before,
  which includes its own voice and NVDA.

## 7.7.8 - 2026-12-29

### What you gain

- It hears you while you are still talking. The window has a strip that fills
  with the sound of your voice, so you can see it is hearing you before you have
  finished the sentence.
- The words appear on the screen as they are recognised, instead of only after
  you stop, so a wrong word is visible before anything is done with it.
- It acts as soon as it has understood you, rather than waiting out a fixed gap
  of silence. When the recognised words stop changing and they are a command,
  that is the end of the sentence and the command runs.
- A command no longer needs the name in front of it. "explorer kholo" opens it,
  and so does "Jarvis, explorer kholo". A question still starts with the name,
  because a question answered aloud is the one thing a room must not set off.
- "Go to sleep" puts it away: the window collapses to a small ring first, and
  the words come after it has happened. "Standby", "sleep mode", "so jao" and
  "band ho jao" work the same way. Say its name, or "wake up", to bring the
  window back.
- The model you choose in the settings is the one that gets installed. Before
  this, pressing Install hearing always fetched the small model, whatever the
  settings said, so the model you had picked was the one left out.

### What is not solved yet, and it is the thing to know before you try it

- The screen reader's voice. NVDA and everything else that plays through the
  speakers is read from the output device and compared with the microphone
  block by block, so NVDA talking on its own does not reach the recogniser and
  does not end up inside your command. What is not solved is you talking while
  NVDA is talking: one moment then contains both voices, and that moment is
  either dropped whole (your words are lost) or kept whole (NVDA's words arrive
  with yours). Echo cancellation - subtracting what the speakers are playing
  from what the microphone hears, so your words survive the overlap - is not in
  this build. It is the next one, and it will be tested with a speech file
  played through the speakers while a different phrase is spoken into the
  microphone, which is the test this build cannot make here.
- If the output device cannot be read at all on your machine, nothing is
  dropped: the app goes back to hearing the room exactly as it did before,
  which includes its own voice and NVDA. That is deliberate, because going deaf
  is the worse fault, and it means the protection above is only as good as the
  loopback on the machine it runs on.

### What is not proven on a test machine

- The strip, the words as they arrive, and acting on the settled reading are
  proven with a scripted microphone and a scripted recogniser on a Windows test
  machine. A real room, a real microphone and your own voice are the part only
  your machine can show: if the strip does not move when you speak, or it acts
  before you have finished, that is the thing to report.
- With a sentence that is not a command the app is silent, as before. A sentence
  in the room that happens to be a command - "shut the window" - will now run,
  because a command no longer waits for the name. That is what you asked for,
  and speaker recognition is the way to make it stricter later.
- Dictate is untouched: it still puts your words in the command field so you can
  check them and send them yourself.

## 7.7.7 - 2026-12-28

### What you gain

- You can interrupt it while it is speaking. In live listening, talk over the
  answer and it stops where it is - mid-word, not at the end of the sentence -
  and listens to what you said. Say "ruko ruko", "bas", "band karo", "stop" or
  "quiet", or just start talking, and the same thing happens.
- It does not cut itself off. The answer it is speaking comes back through the
  microphone, and that sound is recognised as its own voice and ignored, block
  by block, so it stops when it hears you and not when it hears itself.

### What is not proven on a test machine

- The interruption is proven on a Windows test machine with a virtual cable
  standing in for the speaker and the microphone: the app's own voice playing
  back does not stop it, and speech over the top stops it within two tenths of
  a second. A real room - a real speaker, a real microphone, and you talking
  over the top of it - is the part only your own machine can show.
- Dictate is untouched: it still puts your words in the command field so you can
  check them and send them yourself.

## 7.7.6 - 2026-12-28

### What you gain

- A question asked in live listening is answered out loud. It used to get
  silence: anything that was not a command went to the command list, which has
  nothing to say about a question. Now it goes to the model and the answer is
  spoken. The name is needed once at the start of a conversation, not before
  every turn.
- Hindi is heard properly. The old ear got about six words in ten wrong in
  Hindi, so a sentence often came back as a different sentence; the app now has
  a Hindi hearing model of its own that is right about five words in six on
  conversational Hindi. What comes back in Hindi is understood as the command it
  names, so "नोटपैड खोलो" opens Notepad.
- It understands you as you speak rather than after you stop, so the answer can
  begin as soon as you finish.
- The screen reader no longer lands in your commands. The app measures what the
  speakers are playing, waits while anything is playing, and drops sound that is
  only the speakers played back. What you say is still heard, including while
  something is playing.
- In live listening, a phrase the engine is not sure of is read back and held,
  and saying yes runs it; it is never parked in the command field. Dictate is
  unchanged: it still puts your words in the field so you can check them and
  send them when you are ready.
- "Stop", "ruko", "ruko ruko", "bas", "band karo" and "quiet" all end a live
  listening turn.

### What is not in this one

- You cannot interrupt an answer while it is being spoken. Interrupting mid
  answer is the next piece of work, and it needs the echo cancellation that lets
  the microphone listen while the app is talking.
- The Hindi hearing model is fetched once, the first time live listening starts:
  about 28 MB. Until it arrives the app hears with the engine it already has.
- The acoustic side - a microphone hearing a speaker across a desk - is proven
  on your own machine, not on a test machine, where a virtual cable stands in
  for the speaker.

## 7.7.5 - 2026-12-28

### Fixed

- The update button finishes. Download and install downloaded the new setup,
  started it, and then stopped: the setup asked the running copy of the app to
  close, the copy did not close, and the setup waited on its own message box
  saying it could not close every application. In a silent install nobody sees
  that box, so nothing was replaced and the old version stayed open. The setup
  is now told to close the running copy by force, which it does, and the install
  finishes in seconds. Proven on a Windows machine with the installer's own log.
- The console's install path uses the same command line, so both ways of
  installing an update behave alike.

### Not tested

- The window's update button with a person in front of it, on his own machine.
  It is tested on a Windows machine by installing 7.7.5, pressing Check for
  updates and letting 7.7.5 replace itself with a later build, with the buttons
  pressed through the Windows accessibility layer.

## 7.7.4 - 2026-12-27

### Fixed

- Live listening hears you the moment the window opens. The microphone was held
  shut until an answer had finished being spoken, and that wait began before any
  answer was being spoken, so it ran to its limit every time: the name was never
  heard, nothing acted on its own, and the only words that reached the window
  came from the Dictate button, which puts them in the command field and waits
  for Enter. The microphone now waits only while an answer is really being
  spoken, and opens at once otherwise.
- The press-to-talk loop had the same wait with no limit at all, so on a machine
  where live listening is off that loop never opened the microphone either. It
  follows the same rule now, with a limit, so a loop can never sit waiting for
  an answer that is not coming.
- A doubtful phrase can be run by voice. When the engine is not sure of the
  words it reads them back and asks; saying yes runs them, so confirming what it
  heard no longer needs the Enter key. Send still runs it after one warning.
- The microphone is held from the moment a live turn's words are handed to the
  window, not a moment later, so the answer to a command can never be recorded
  as the next command.

## 7.7.3 - 2026-12-27

### Fixed

- Live listening keeps listening after a quick command. It answered "open word"
  and then stopped listening until the window was opened again: a command that
  answers at once never finished the turn, so the microphone stayed shut. Every
  turn ends now, quick or slow, and the microphone opens again with the word
  Listening.
- Dictate and live listening no longer fight over the microphone. Pressing
  Dictate while live listening is on now says that it is already listening and
  how to use it, instead of starting a second recording on the same microphone.
- A command's answer is never spoken into an open microphone, whichever way the
  command was started.
- If an answer never arrives, the microphone opens again after a minute instead
  of staying shut for the rest of the session.

## 7.7.2 - 2026-12-27

### Fixed

- It is silent while you speak. An older listening loop was still running beside
  live listening; that loop heard your words, put them in the command field and
  said its "not sure" line over you. Live listening now owns the microphone
  alone, and while the microphone is open nothing is spoken at all.
- When you stop speaking, the command runs. It was landing in the command field
  and waiting for Enter; the end of your speech is the Send now, through the same
  path Enter uses.
- Live listening has a button of its own in the window, beside Dictate: "Live
  listening", on by default, and pressing it says whether it is on or off. The
  Settings menu entry is still there and the two always agree.

## 7.7.1 - 2026-12-26

### Fixed

- An update that cannot finish now says so. If the setup stops early, or cannot
  replace a file because the old copy is still running, the next start says it
  plainly: what the installer answered, the version you are still on, and that
  nothing was replaced. Until now the app came back on the old version and said
  nothing at all, so a failed update and a finished one looked exactly the same
  from the outside.
- Live listening starts reliably the moment the window opens, and closing the
  window stops it and everything it had running, so nothing of ours is left
  behind.

## 7.7 - 2026-12-26

### Changed

- Live listening is how the assistant works now, and it is on when the app opens.
  Say the assistant's name and then speak: it answers as soon as you stop, with
  no Send and no second button, and it goes on listening. The microphone opens
  again by itself and it says the one word "Listening." each time, so you know
  it is still there without seeing the window. Say "stop", or press Stop, to end
  the turn, and it waits for the name again. Settings has the switch, and on is
  what it comes with: turning it off is the only way to stop it listening.
- Long dictation is gone as a separate thing. It was the same idea under another
  name, so the way it worked is live listening now, on by default. The Dictate
  button is back to one press that puts the words in the field where you can
  check them before they run.

### Kept

- It says its name and asks for your command before it opens the microphone, it
  calls you Sir, it says "Listening." as the microphone opens, and stop works by
  voice and by the Stop button. Download and install in Check for updates still
  finishes and brings the app back on the new version.

### Not tested

- There is no microphone on the machine this was built on, so the live turn is
  tested with a stand-in for the microphone. The door, the word, the stop, the
  quiet window and the answer are all covered; the recogniser is not.
- The install step and the app coming back are Windows-only and are tested with
  the launcher stubbed, not against a real install.

## 7.6 - 2026-12-26

### Added

- The assistant says its name and asks for your command before it opens the
  microphone: "All-in-One Assistant Pro. Active. What is your command, sir?"
  The line is fixed text, so it is the same with a model on this machine, a
  hosted model, or no network at all, and it is said before listening starts so
  it never talks over the command it has just asked for. The setting `wake_line`
  chooses the whole line, the single word "Active.", or nothing.
- It calls you Sir by default, and a title you set yourself still wins.
- Long dictation, off until you turn it on: the microphone stays open for a
  whole instruction, a pause in the middle does not end it, and it finishes on
  the word "stop" or on the Stop button, then runs what you said with no Send to
  press. It says the one word "Listening." as it opens the microphone, so you
  know it is listening without seeing the window.

### Fixed

- Download and install, in the Check for updates window, now finishes what it
  starts: it downloads the setup, starts it, and the app comes back on the new
  version by itself. The progress line and the bar move while it downloads, and
  a download that is not really a Windows setup file is refused out loud instead
  of being run.

### Not tested

- The install step and the app coming back are Windows-only. They are tested
  with the launcher stubbed, not against a real install on this machine.
- Long dictation with your own voice, and the wake word, still need one round of
  your voice before they can be called done.

## 7.5 - 2026-12-25

### Added

- `front` says which window has focus.
- `readwindow` reads the title and the controls of the window in front, through
  the Windows accessibility layer.
- `screenshot` and `screenshot window` save a picture into Pictures, in a folder
  called Assistant screenshots, and say the full path out loud.
- `clipboard` reads what was last copied.
- `typein` types the words and presses Enter, behind the same typed confirmation
  as any other typing.
- Live listening, off until it is turned on in Settings. The microphone waits for
  the name, opens for exactly one sentence, acts on it and closes again. The name
  alone makes no sound, and nothing follows it, the door shuts in silence after
  ten seconds. After the name the sentence is read exactly as a typed line: a
  command runs, and anything else is answered by the model.

### Not tested

- The wake word is heard by the machine's own recogniser, which is the least
  predictable part: it may need the name said twice, or a slightly different
  name, and one round of his voice is needed before it can be called done.
- Everything Windows-only in this build is unproven here: the accessibility
  layer, the screenshot folder, the clipboard, the Windows key and the media
  keys. They have been reasoned about, not run.
- While live listening is on, the microphone is in use: the Dictate button and
  any other program that wants the microphone will not get it until the mode is
  turned off.

## 7.4 - 2026-12-25

### Added

- Weather answers for your own place and says which place it used. The order is
  the place named in the command, then the Windows location service when desktop
  location is on, then the place saved in settings, then a network guess. `place`
  reports which place is in use and how it was chosen, and `place Baripada` or
  `my place is Baripada, Mayurbhanj` sets one. The phone gets its own location
  fix, with its own sentences for permission refused, location off and no fix.
- Window commands: close the focused window, switch to a window by name,
  restore, and snap left, right, up and down.
- `everything` reads out every command the app knows, in the groups a person
  thinks in, with the build each one arrived in.
- More Voice Access commands: triple click, press a key a number of times,
  select, cut, copy and delete the previous or next word, line and paragraph,
  capitalise, upper and lower case, go to the start or end of a line, paragraph
  or document, media play, pause, next and previous, show or hide the touch
  keyboard, and mute or unmute the microphone.

### Changed

- After a dictation the app says one word, "dictated", and then either
  "corrected" when the words read as a command, or one short sentence when they
  do not. It no longer tells you to press Enter.
- On the phone, a turn that reaches no command is not answered at all.

### Not tested

- Everything Windows-only in this build is unproven here: the real Windows key,
  the media keys, the on-screen keyboard, the focused window's title and the
  Windows location service. They have been reasoned about, not run.
- The phone's TalkBack behaviour around the dictated text is unproven until it
  runs on a phone.

## 7.3 - 2026-12-25

### Added

- Voice Access: `double click` and `right click` work by number or by name, and
  `scroll left` and `scroll right` scroll sideways. `select` and `insert` still
  mean click and type, and are now covered by tests. A command that asks before
  it acts still asks, whatever the verb: double clicking Delete, Send, Pay,
  Sign in or Submit asks for the typed word.

### Changed

- Check for updates works from the settings screen. That button used to report
  that a newer version existed and stop there; it now runs the same check,
  download and install as the button in the main window, from one flow that
  holds no window objects.
- The window tests now run in the Windows build job. They used to skip there
  because the toolkit was installed after the tests ran, so the settings dialog
  and the updater were never exercised on the only job that can prove them.

### Not tested

- The pointer clicks are PowerShell that has been reasoned about and not run:
  the two-click timing, the right-button flags and the horizontal wheel are
  unproven until they are used on a real Windows machine.
- No build of this has run on a phone.

## 7.2 - 2026-12-25

### Added

- The Chatterbox API voice now speaks on Android. Choose it in Settings under
  "The voice", put a fal.ai key in the field beside it, and an answer is sent
  to be spoken and played through the phone, cut into pieces the service
  accepts at sentence ends. The phone's own voice stays the default, and the
  setting says what a long answer costs before anything is spent.
- The 23 languages Chatterbox speaks are a labelled list in the same place.
- While the hosted voice is speaking, the answer is not read out by the screen
  reader as well, so it is heard once.

### Changed

- On the phone, the four commands that ask before they act - shut down,
  restart, lock and delete - now refuse in plain words instead of naming
  Windows or asking for a package that cannot be installed on a phone.
- An Android build no longer fails when the version has two parts, so 7.2
  builds and gets version code 70200, above 7.1's 70100.


## 7.1 - 2026-12-25

### Added

- Chatterbox Multilingual, Resemble AI's MIT licensed voice model, as two more
  engines in the list. `chatterbox` runs it on this computer from about 3.2 GB
  of weights, fetched on the first sentence, in 23 languages including Hindi.
  `chatterbox-api` reaches the same model at fal.ai with a key, at 0.025 dollars
  per 1000 characters, for a machine that cannot run the weights; a reply over
  300 characters is split into pieces the service accepts.
- Both are opt-in: they are listed and can be chosen by name, but automatic
  choice skips them, because one is large and the other is paid.
- A memory guard: below 3.5 GB of memory the local engine refuses in words and
  points at the hosted one, instead of being killed by the system while loading.

### Changed

- Windows builds are 64-bit only from this version. The 32-bit job is gone from
  the build workflow; assets already published for older versions stay where
  they are.

### Not tested

- The local engine has not produced a sound yet: this build machine has 1.9 GB
  of memory, and the model is killed while loading. The download (3.21 GB), the
  engine's availability, the language codes and the refusal were all exercised;
  the synthesis itself was not.
- The hosted engine was exercised against a local stand-in for the service, not
  against fal itself, and no key was used.

All notable changes to this project are written here.
The format follows Keep a Changelog, and the version numbers follow
Semantic Versioning.

## 6.6.24 - 2026-12-24

### Changed

- Every command can now be asked for in plain words. A sweep of the whole list
  found the ones a person could not reach by saying what they wanted, and each is
  fixed: a sum said in words ("work out twelve times eight") is worked out; "who
  are you" reaches the introduction; "send me the log" reaches sendlog; "type
  this" reaches typing; "add to my to-do list" reaches the list; "switch to
  notepad" switches to it; "close this window" closes it; "open my documents"
  opens the folder rather than looking for a program called documents; and the
  rest of the list is now a test, so the next command added has to be reachable
  too.
- A gated command is reached when the sentence names it, and only then. "Shut
  down the computer", "restart the computer", "lock the screen" and "delete that
  file" now reach their own commands instead of being refused or, worse, running
  something else. Each still asks for its own confirmation, exactly as before, and
  a vague sentence ("make it go away", "get rid of everything") still never
  reaches one.
- When a phrase matches a command's own name and another command only by what it
  does, the name wins instead of asking which was meant.

## 6.6.23 - 2026-12-24

### Fixed

- `sendlog` looked for the log in the folder the settings live in, not in the log
  folder, so on Windows it said there was no log while the log sat in
  All-in-One-Assistant-Logs, and its zip landed beside the settings where nobody
  had been told to look. It now reads and writes the log folder it names.
- The phone makes the log folder and writes the start line at launch, which the
  desktop does in main() and the phone never reaches, so on the phone the folder
  only appeared after the first command.
- The log folder is 0700, the log files and the zip are 0600. A log of what he
  said is not for anyone else on the machine.

## 6.6.22 - 2026-12-24

### Changed

- The log now records all the time, from the moment the program starts, and it
  lives in a folder named plainly in the home folder: All-in-One-Assistant-Logs.
  It used to sit beside the settings, which on a packaged build is a path under a
  package name that nobody can be told and expected to find, and it was only
  assembled when the send button was pressed, which is too late to hold the error
  that came before. Every line is written as it happens, so a crash or a kill
  leaves everything up to that moment on disk. The send button only collects what
  is already there.
- `sendlog` puts its zip in that same folder, which is the folder it names out
  loud, instead of the Desktop, which may not exist or may be redirected.

## 6.6.21 - 2026-12-24

### Added

- A log on this machine, and a way to hand it over without help. It records the
  version and the machine at start, every line he says or types, what it was
  understood as, what ran, whether it worked, any exception with its full
  traceback, and the freeze watchdog's lines. It rotates at a megabyte, keeping
  three older files, and it is never uploaded: it leaves the machine only when he
  chooses to send it.
- `sendlog` puts every log file into one zip on the Desktop, says the full path
  out loud and on screen, and opens the folder with that zip already selected, so
  handing it over needs no sighted help to find it. If a mail program is there it
  is offered too; if there is none, the path and the file are still there.

### Changed

- A plain sentence now reaches the command that does the thing, instead of only
  the exact phrasing a pattern expected. "Check my battery", "how much battery do
  i have left" and "battery kitni hai" all reach the battery command, because the
  command list itself is the vocabulary: each command's name, its other names and
  its own summary are ways of saying what it does. Two commands a phrase fits
  equally well are put to him as a question rather than a guess or a refusal.
  Dangerous commands - delete, shutdown, restart, lock, type - are still never
  guessed: they keep needing their own words and their own confirmation. A sweep
  of all 88 commands with one plain phrase each went from 48 reachable to 66.

## 6.6.20 - 2026-12-24

### Fixed

- A program that is installed is now found even when the PATH has never heard of
  it. Word is the case he caught: Office installs itself into its own folder and
  registers with Windows, and puts nothing on the PATH, so the old check looked,
  found nothing, and said Word was not installed. The name is now resolved the
  way Windows resolves it - an exact path, then the PATH, then the list Windows
  keeps of installed programs, then the Start Menu shortcut he would click, then
  the folder the program installs to - and a name that is not on the fixed list
  is looked for too, because that list can only ever be a guess. `apps` says
  which of the names are really on this machine. When a program genuinely cannot
  be found, the answer names it and says where it looked, instead of claiming it
  is not installed.
- Nothing is spoken at all while the microphone is open. Not a greeting, not a
  status line, not "I do not hear that", not "Listening." between turns: the
  words go to the screen, the microphone closes as soon as the phrase has been
  converted, and only then does the command run and the answer speak. It is one
  rule in one place, so every line - including the ones added later - obeys it.
- The same words arriving again within three seconds are run once. That is how
  one "open Word" became Word, Word, Word: the microphone caught the assistant's
  own voice, or the same capture arrived twice, and the phrase ran again.
- The window no longer stops answering. Every command used to run on the thread
  that draws the window, so a command that talks to the network or a model froze
  it for as long as the call took, and Windows put up its "not responding"
  dialog. Those commands now run on their own thread and come back with their
  answer; the window shows "Working on it" and keeps drawing meanwhile. A
  command that asks him a question still runs where it can ask.
- A freeze is written down. A small watchdog watches the window's own beat, and
  when it stops for more than two seconds it writes the time, what was running
  and the stack of the thread that draws the window to errors.log, so the next
  report of a freeze is a fact rather than a guess.

## 6.6.18 - 2026-12-24

### Added

- The credential scrubber from the Freefall project, used as it is under its MIT
  licence: a provider sometimes echoes the request back, key and all, and that
  text is now cleaned before it is shown or written down. The licence text and a
  notice of exactly what was taken travel inside every build, and `licence third`
  shows them.
- `plan` is now given the program's own command list, so a model that would
  otherwise invent "check disk space" answers with `disk`. A plan with a name
  that is not a command is sent back once, with the reason, and never mapped onto
  a command by guesswork. A plan may also chain the screen commands - numbers,
  then click, then press - so one instruction can do something on the screen
  itself, not only call the program's own functions.

## 6.6.17 - 2026-12-24

### Added

- The update check now says exactly one of three things, in the window and out
  loud: "No update available. You have the newest version, X." with nothing to
  download; "Version Y is available." with a Download and install button that
  names the version to a screen reader; or, on a copy that cannot replace itself,
  the release page. It used to read the running version back at him, which told
  him nothing.
- Downloading shows real progress, in the window and spoken at 10, 25, 50, 75 and
  90 percent rather than on every tick. When the download is done it says it is
  installing and closes so the installer can replace it, and the new copy says
  "Updated to version X." on its way in, so he learns it worked without opening
  anything.
- `plan <instruction>` turns one instruction into a short list of steps and runs
  it: the model chooses and orders this program's own commands, every step is
  checked against the real command list before anything happens, a step that
  needs his own words and a yes may not be in a plan at all, the plan is shown
  with each command's own words and runs only on his yes, each step reports what
  it did, and a stop is honoured between steps. This is our own work; the shape
  follows the open-source Freefall project, which the README credits for the
  design, and no code is taken from it.

### Fixed

- The 6.6.16 build stopped on one of its own tests, which asked for a library the
  build machines do not install before it checked anything. The check no longer
  needs that library, and a test may never depend on something the machines that
  build this program do not have. Nothing he can see changed.

## 6.6.16 - 2026-12-24

### Fixed

- Dictation failed on Windows with "open() got an unexpected keyword argument
  'metadata_errors'". That is not this program's error: it comes from the hearing
  engine's own audio decoder, which asks the PyAV library for an argument that
  PyAV 19 removed. Every phrase failed that way on a machine with the new PyAV,
  which is why he heard "I did not hear a command" twice and then a Python error.
  The sound is now read here, with the standard library, and the model is given
  the samples themselves, so the engine's decoder is never used and the version
  of PyAV on the machine no longer matters.
- The window greeted him out loud at start while the microphone was opening by
  itself, so it talked over him as he began to speak. When the microphone opens
  by itself nothing is said: the greeting is shown in the window, and it is
  spoken only when the microphone stays closed at start.
- A failure to hear is now one plain sentence - "I could not make out the words.
  Try again, a little closer to the microphone, or type it instead." - instead of
  the engine's own technical text. The technical reason is kept in the log and in
  the report, where it is useful, and is never read aloud to a person who cannot
  see the screen. The same is done for a hearing engine that will not start.

## 6.6.15 - 2026-12-23

This build carries everything since 6.6.13, so it is the one to install: it waits
for him to finish speaking before it answers, plain English and Hindi/Hinglish
reach their commands, there is less to listen to, the browsers are in the program
list, and a skill can come from the internet as data.

### Changed

- A phrase now ends when he stops talking, not when a timer does. The recorder
  learns the level of the room in its first third of a second, so a fan, a hum
  or a door is not speech and a quiet voice still is, and a phrase ends a whole
  second after the voice stops. Before this, a room above the old fixed floor
  never counted as quiet: the phrase ran to its eight-second cap and the answer
  started while he was still dictating. A dictation can now run to thirty
  seconds, and a breath in the middle of a sentence no longer cuts it.
- The seconds setting now means how long it waits for him to start speaking
  before giving up, not how long a phrase may last. Its words in the settings,
  the settings screen and the help all say so.
- Fewer announcements: his own words are no longer read back before every
  answer (they are shown, and still spoken when the app is unsure of them), the
  invitation to the next turn is the one word "Listening.", and a silent
  microphone is left open quietly instead of being announced and closed. The
  named pair he asked for - "OK sir, opening Notepad." then "Notepad is open,
  sir." - is unchanged.

### Fixed

- Plain English reaches the command it means: "how much battery do i have
  left", "what is the weather like today", "how is the weather in Bhubaneswar",
  "increase the volume", "make it louder", "lower the volume", "a bit quieter",
  "unmute", "help me", "take a note that ...", "write this down ..." and
  "jot down ...". A please, a thank you or a "for me" on the end is no longer
  taken as part of an app name or a search.
- Hindi and Hinglish are understood in the order he speaks them: "chrome kholo",
  "notepad kholo", "google chrome kholo", "mausam batao", "mausam delhi mein",
  "timer lagao 10 minute", "note likho exam kal hai", "volume up karo",
  "awaaz tez karo", "awaaz kam karo".
- Chrome, Google Chrome, Firefox and Brave are in the program list. Before this,
  "chrome kholo" answered that it did not know a program called chrome.
- The microphone was closed after three silent turns and told him so. Silence
  is not a fault: it stays open, and only a very long silence closes it.

### Added

- Skills can come from the internet now, as data and never as code. `skills fetch
  <address>` reads a small JSON file that names itself, says what it is for and
  lists the lines to run in order; every line must be a command this app already
  has, and a command that needs your own words and a yes may not be a step. The
  file is shown as a plan first - name, where it came from, and each step with
  the command's own words - and it is saved only on a yes. A file that carries
  anything to run (a script, a function, a module) is refused and says why: this
  app does not run code that arrives in a file. `skills show`, `skills run` and
  `skills forget` see, run and drop one. A step that fails stops the skill, so a
  later step never runs in the wrong state.

### Notes

- The Linux ARM64 program and the `.deb` are built on Ubuntu 24.04, the only
  ARM64 runner GitHub offers, so they ask for a newer C library than Debian 12 or
  Ubuntu 22.04 have and will not start there. The Linux x64 program is built on
  Ubuntu 22.04 for that reason, and was started after building to prove it runs.
- 6.6.14 was published earlier the same evening with the dictation work only.
  6.6.15 carries that and everything after it, so 6.6.15 is the one to install.

## 6.6.14 - 2026-12-23

Superseded the same evening by 6.6.15, which carries the same work and more.

## 6.6.13 - 2026-12-23

### Changed

- One Mac file runs on both kinds of Mac. The Mac build is now a universal
  program, Apple silicon and Intel inside the same file, and it is built with the
  last toolkit that still runs on macOS 11, so an older Mac and a new one get the
  same download instead of nothing.
- The Mac build uses Python 3.11 and PySide6 6.5.3, the pair that produces that
  one file. Windows and Linux keep Python 3.12 and the current toolkit: 6.5.3
  crashed the Windows build, and the Mac floor is the only reason to pin it.

### Fixed

- The window's File, Settings and Help menus could disappear on a Mac. The
  toolkit deletes a menu whose only reference is a local variable, so the three
  menus are now kept on the window itself, which behaves the same everywhere.
- On a Mac, Check for updates offered only the Apple silicon build and told an
  Intel Mac that there was no file for it. Both kinds of Mac are now offered the
  universal file, and a release without one still offers the Intel build to an
  Intel Mac.

## 6.6.12 - 2026-12-23

### Fixed

- The window did not take turns by itself. A phrase it heard was put in the
  command field with "Press Send to run it", so there was still a button between
  turns, and the turn-taking loop he asked for existed only in the console's
  `listen` command. The window now runs what it heard at once, invites the next
  turn with "Tell me, I am listening.", and goes back to listening.
- The microphone was open while it was speaking. The listening loop reopened it
  the moment a phrase was heard, so the answer was recorded as if he had said it.
  The loop now waits until the voice has finished before it opens the microphone
  again, and the invitation is said with the microphone still closed.
- The window never played the two announcements: it ran commands through its own
  path instead of the console's, so "OK sir, opening Notepad." and "Notepad is
  open, sir." never reached him there. Every line now goes through the console's
  own path, so the window and the console speak the same way.
- Pressing Send after a phrase had been heard ran it a second time. The field is
  emptied once the phrase has run.

### Kept

- A doubtful phrase is still read back and asked about before anything runs, and
  an empty or unheard turn still runs nothing.

## 6.6.11 - 2026-12-23

### Changed

- The two spoken announcements name the action instead of saying that work is
  happening: "OK sir, opening Notepad." and then "Notepad is open, sir." Every
  task command with a name of its own gets that pair - checking for updates,
  downloading the file, setting up hearing, and so on - and `app` and `open` are
  in it too, so the past-tense line is no longer stranded in one command.
- A program is named by its own label rather than by what was typed, so
  `app taskmanager` says "opening Task Manager".
- A command with no name of its own keeps the plain pair. A wrong name is worse
  than a general one.

### Fixed

- Opening a program said the same words twice: the pair said "opening Notepad"
  and the command's own answer said "Opening Notepad." again. The command's line
  is silent now and the pair carries it.

### Build

- Every release now builds both Mac architectures. The macOS job builds the
  Intel program with the universal2 Python under Rosetta, checks nothing about
  it that it cannot check, and attaches both Mac files to the release, so no Mac
  download depends on someone doing it by hand.

## 6.6.10 - 2026-12-23

### Added

- The listening loop takes turns by itself, the way the video he sent shows: it
  says it is listening, listens without saying anything, answers when he stops,
  and then invites the next turn with "Tell me, I am listening." and goes back to
  listening - no button between turns, and it stays in the loop until he says
  stop or goes quiet. The loop he already had is kept: a doubtful phrase is read
  back and asked about before anything runs, an empty turn is not run, and a
  microphone that never answers is closed.
- Help and feedback is in the settings screen, next to the other settings, not
  only in the Help menu. The address of the person who makes the program is shown
  in full, can be selected with the keyboard, and is copied with one button. A
  second button opens a new email to it in the mail program the computer already
  uses. If no mail program answers, it says so and puts the address in front of
  you instead of pretending a window opened.
- The privacy policy is in the settings screen as well, opened by one button and
  read inside the window, so a screen reader reads it like any other text. It is
  the same text as PRIVACY.md and it travels inside the program, so it is there
  even in a copy with no documents beside it.

### Fixed

- The microphone path is one sequence now: hold, hear, convert, hold the words,
  then act. Before this, the voice was silenced but nothing held the microphone,
  so it could still be open while the app worked and it picked up the room
  again. Now any listening loop is closed before the phrase is captured and
  closed again as soon as it is, the voice stays off for the whole time, and the
  app works from the text rather than from a live microphone.
- It tells him it heard. One short sound after the microphone closes, and only
  when there were words - nothing at all when there were none, so the cue means
  something. It is a sound rather than a sentence on purpose: a sentence there
  would be the app talking the moment he stops.
- The same path is used whether the words come from the downloaded hearing
  engine or from a speech-to-text address, because both come back through one
  call, so the local and the API route behave the same way.
- The policy now says what the code does. It says that the recording goes to the
  speech-to-text address when one is set and nothing leaves the microphone
  otherwise, that the hearing engine and its model are downloaded once from
  pypi.org and Hugging Face, and that an update downloads the new build. It no
  longer claims the voice never uses the network, which stopped being true when
  a speech-to-text address could be set.
- The last tab stops in the settings screen could not be reached: three of them
  sat after a return inside another method, so the order stopped at the AI model
  field. They are back in the settings screen's own setup, and the two new rows
  are in the order too.
- The generated copy of the policy is a clean string again: a backslash in a
  Windows folder name was being read as an escape.

### Where the tag sits

The phone code on main is two commits ahead of the v6.6.10 tag: the phone's
turn-taking loop and its Help and privacy settings, with the manifest and tests
that go with them. The tag was left where it is on purpose. The desktop files on
the release are exactly the desktop code in the tag, and moving the tag would
have changed the files behind a link that had already been given out. The
Android file on this release carries the phone code.

## 6.6.9 - 2026-12-22

### Fixed

- Nothing is spoken while the microphone is open, including in the listening
  loop that runs until he says stop: the voice is stopped and switched off for
  each phrase, comes back only after the words are recognised, and only then
  does anything get said.

### Added

- The phone stops its own voice before Android's recogniser opens, so the
  phone build obeys the same rule as the desktop builds: nothing is said while
  the microphone is open, and the voice comes back once the words are in the
  field.
- The app updates itself. One action downloads the file for this computer,
  checks it, starts the setup with its silent switches and the close-and-restart
  flags, and the app comes back on the new version by itself. While it
  downloads it says how far it has got at a quarter, a half and three quarters,
  so a screen reader user is never left guessing, and it says plainly which
  step failed - the download, the install, or the restart - in one sentence.
- It speaks to him the way he asked: "sir", or "ma'am" when the gender setting
  is female. A short action gets one line before it happens, "OK sir, opening
  Notepad.", and anything that took a moment gets "Task completed, sir." after
  it, never during.
- It greets him by itself at the start, by the clock: good morning, good
  afternoon or good evening.
- `intro` says who it is and what it does in two sentences.
- `news` reads three short headlines, and is off until he turns it on with
  `settings set news_enabled yes`.
- The gender setting chooses the voice from what the engine really offers, and
  the name he gives it is also the name it answers to: "Jarvis, time" works.
- Three small local models are listed as documented by Ollama, so a small
  machine has somewhere to start: llama3.2:1b, qwen2.5:0.5b and gemma2:2b.

## 6.6.8 - 2026-12-22

### Fixed

- The assistant is silent while it listens. Dictation used to say "Listening"
  and could still be speaking when the microphone opened, so it talked over the
  person it was meant to hear. The voice is now stopped and switched off for as
  long as the microphone is open, comes back only after the words are in the
  command field, and nothing is spoken between the microphone opening and the
  send. The rule lives in one place that every desktop build uses.
- File Explorer opens. `open file explorer`, `open explorer` and `open files`
  were treated as a folder called explorer, which does not exist, so they
  failed. A program named after `open` now opens the program, and programs are
  started as programs instead of being handed to the document handler.
- Weather works. There was no weather command at all, so asking for it did
  nothing useful. `weather [city]` now answers in one sentence - the
  temperature, the sky, what it feels like, the humidity and the wind - with no
  key and nothing to configure, and says plainly when it cannot reach the
  service.

### Added

- Cohere and NVIDIA are providers now, each with its own address, its key page,
  a setup line and models to choose: Cohere's Command models and NVIDIA's
  Nemotron and Llama. `models` lists them, `use` accepts them, and their route
  line names the provider that serves them.
- Tests for each of these: dictation staying silent and switching the voice back
  even when hearing fails, File Explorer going the program way while a real
  path still goes the path way, weather answering and failing in words, the two
  new providers and their models, and the update path he will use - the full
  setup on 64-bit Windows, the 32-bit program on 32-bit Windows, and the silent
  install command itself.

## 6.6.7 - 2026-12-22

### Fixed

- `wifi` typed on its own reports the network. It used to answer only
  `wifi on` or `wifi off`, while the network report had `wifi` as a second name
  that could never be reached, because an exact command name beats an alias. The
  one command now does both: alone it tells you the address and the Wi-Fi name,
  and with `on` or `off` it switches the adapter as before. The network report
  keeps its other short name, `net`.
- `setup` reaches the setup command again. The settings screen had claimed
  `setup` as a second name too, and the exact name won, so the setup command
  could not be reached by the word most people use for it. The settings screen
  keeps `menu` and `configure`.
- `use` accepts the model names `models` lists. The Gemini names are documented
  by Gemini itself but have no requirements row here, so `use` called them
  unknown and their route line said there was no route. They are accepted now,
  routed to Gemini, and their line names the provider that serves them.
- `mic` and `listen` agree about the microphone. `mic` used to answer from the
  Windows speech recogniser while `listen` needs the hearing engine or a speech
  route, so on a Windows machine with neither, `mic` promised spoken commands
  and `listen` refused, and the window opened the microphone and heard nothing.
  All of them now ask one question, so the answer is the same everywhere.
- The explanation for the setting `ai_base_url` was filed under `ai_endpoint`,
  which is not a setting, so the settings listing printed a blank line for it.
- The README now matches the app: the settings screen item number, the real
  number of automated tests, the four voice models that are implemented but have
  never been run here, and a summary line that had lost its words.

### Added

- Eighteen tests that name these defects one by one, including one that fails if
  any alias is ever hidden behind a command of the same name again.

## 6.6.6 - 2026-12-22

### Fixed

- The update button hands each computer the file built for it. The check used to
  pick the Windows setup wherever it was run, so a Mac or a Linux copy was
  offered a program its machine cannot open, downloaded all 141 MB of it and
  then refused to run it. It now picks the file for the machine it is on: the
  setup on Windows, the macOS build on an Apple silicon Mac, the Linux build on
  Linux, and the APK on a phone. A Mac with an Intel chip is told plainly that
  only an Apple silicon build is published.
- The Android app is not mistaken for Linux any more. The Python inside the
  phone app runs on Linux, so the update check would have offered a phone a
  desktop Linux program. The app now says which machine it is on, and `update`
  on the phone names the APK, its size and where to get it, and says Android
  asks before it replaces the app. The phone cannot install an update by itself,
  and it no longer pretends it can.
- On a Mac and on Linux the update button opens the release page for that
  machine's build and downloads nothing, because a running copy cannot install
  over itself there. Windows is unchanged: it downloads the setup and installs
  from the window, exactly as before.

### Added

- The macOS suite builds the app and runs it on the Mac, and runs the published
  macOS download itself when one exists for the version in the code, so "it
  built" and "it ran" are no longer the same claim.
- The update picker is covered by tests that use the real published file names:
  each platform gets its own file, a phone build is never offered to a computer,
  and a file that belongs to nothing is never chosen.

## 6.6.5 - 2026-12-22

### Added

- The app is run for real on Windows by the test suite, not just imported there.
  `tests/test_windows_run.py` runs the built exe when one is present, and
  otherwise the same entry point with the same interpreter, then checks that
  `help` and `models` print and exit cleanly. It is skipped on every other
  platform. This runs on the Windows runner as part of the existing workflow,
  so no workflow change is needed for it.

## 6.6.4 - 2026-12-22

### Fixed

- The version in the code is the version that gets built. Editing it to the same
  length in quick succession left git's stat cache believing the file had not
  changed, so three tags in a row (6.5.13, 6.6.0, 6.6.1) went out with the old
  number in the code while the parity list carried the new one, and their builds
  failed on the check that compares them. The file is now staged with its content
  forced, and the committed blob is read back and checked before any tag is made.

## 6.6.3 - 2026-12-22

### Fixed

- A local model that will not run now goes to the same model over the API even
  when no provider is chosen under "If a local model fails". The route was
  checked after that setting, so with the setting empty the app fell straight to
  "the model could not answer" and never tried the route it had just worked out.
  It now tries the route first, since it needs no setting at all, and when there
  is no key for it the message names the route and says to type apikey.

## 6.6.2 - 2026-12-22

### Fixed

- The Android Gradle build no longer races the copy of `assistant/`: Chaquopy's
  tasks wait for that copy, which is what had stopped the real build.
- The Android workflow test skips with its reason when the workflow file cannot
  be in the tree, instead of failing the desktop build for a file the token is
  not allowed to push.
- The parity list is generated again at this version, so the desktop build's own
  test agrees with the code. 6.6.0 and 6.6.1 were tagged but their builds failed
  on that check and neither produced a release.

## 6.6.1 - 2026-12-22

### Fixed

- The Android workflow test no longer fails the build when the workflow file is
  not in the tree. The repository token is an OAuth App token without the
  workflow scope, so GitHub refuses a workflow file from it; the APK is built in
  the Android agent's own sandbox and attached to the release as an asset
  instead. When the workflow is present, the test still checks it.

## 6.6.0 - 2026-12-22

### Added

- All-in-One Assistant Pro runs on Android. The phone app is written in Kotlin
  with Jetpack Compose, and it carries the same `assistant` package this
  repository ships: the build copies `assistant/` into the app, so the phone has
  the same catalogue, the same routes, the same fallback and the same honest
  failure messages as the desktop, not a second copy of them. The APK is built
  by `build-android.yml` on the same runner, and attached to the release for the
  tag beside the Windows setups.
- Five screens, all of them plain words: Chat, Settings, Models, Help, and What
  the phone cannot do. The Models screen lists every model with what it needs and
  a button for each route it has, so `use download` and `use api` are one press
  each instead of a typed line.
- Built for TalkBack and Jieshuo: every control has words on it, headings are
  headings, the answer is a live region so it is read without moving focus, every
  control is at least 48dp tall, and all text is in `sp`, so the phone's own font
  size still wins. `tests/test_android.py` fails the build if a control ever
  loses its words.
- Dictation uses the phone's own speech recogniser, and answers can be read with
  the phone's own voice. Both are off until asked for: a screen reader already
  reads the answer, and two voices at once is worse than one.
- `docs/ANDROID.md` says how to install it past Play Protect's warning, and what
  the phone cannot do and why.

### Fixed

- Nothing in the desktop line changed: the Windows, Linux and macOS builds are
  the same code as 6.5.12, with this release's number on them.

## 6.5.13 - 2026-12-22

### Added

- `docs/FEATURE-PARITY.md`: the list of everything the Windows app can do, as
  the reference every other platform's app is built against. It is generated
  from the command registry and the capability table by
  `tools/make_parity.py`, and a test fails if a shipped command or the current
  version is missing from it, so it cannot describe an older build.

## 6.5.12 - 2026-12-22

### Added

- Both routes, for every model that has both. `models` and the settings screen
  now say, for each model, how to download it here and the provider's own name
  to ask for it over the API, or say plainly which of the two is missing.
  `use download <model>` and `use api <model>` pick the route on purpose, so a
  model that has both is a choice rather than a default, and a route that does
  not exist is refused with the other route named instead.
- The settings screen names the routes for the chosen model, so the choice is
  visible where the model is chosen.

## 6.5.11 - 2026-12-22

### Fixed

- `use` sends a remote model under the provider's own name for it. It used to
  set the local name, so `use heavy` chose Nemotron 3.5 Lightning and then asked
  OpenRouter for `nemotron-3.5-lightning`, a name OpenRouter does not have, and
  every question would have come back 404. It now asks for
  `nvidia/nemotron-3.5-lightning:free` and says so on screen. A model no
  provider serves today is refused with a plain sentence instead of being sent
  to a name that is gone.

## 6.5.10 - 2026-12-22

### Fixed

- The Gemini lines say what a free-tier key does now, not what it did once.
  `gemini-helium` was described as refused with a 503; in this round it answered
  in about 15 seconds on the same key, so it now says it answers and that Google
  answers 503 when it is busy. `gemini-flash-latest` answers on a free-tier key
  and now says the same about 503, because it returned one in this round. The
  two biggest, `gemini-4-carbon` and `gemini-4-neon`, still say a free-tier key
  is refused with a quota error, which is what both returned.

## 6.5.9 - 2026-12-22

### Added

- Which OpenRouter models can also be downloaded and run on this computer.
  OpenRouter says for each model whether its weights are published and where,
  so `models` now answers that per model instead of leaving it to guesswork:
  `liquid/lfm-3-1.7b:free` (about 1.7 GB, so a laptop runs it),
  `google/gemma-4-26b-a4b-it:free`, `google/gemma-4-31b-it:free`,
  `nvidia/nemotron-3.5-lightning:free` and `meta/muse-glimmer-1.5` publish their
  weights and have a name here that Ollama can fetch; `z-ai/glm-5.3:free`
  publishes its weights but Ollama offers only a cloud version of it;
  `openrouter/free` is a router and has no weights of its own.
- A model that will not run is no longer a dead end. When a downloaded model
  fails, the app says it cannot run here and names the same model over the API,
  with the provider's own name for it. With a key set it switches to that route
  and says so; without one it says where the key comes from and nothing is sent.
- `models` names the API route for every model that runs here, or says plainly
  that no provider serves that one today.

### Fixed

- The API routes are the ones the providers really serve. Checked against
  OpenRouter's own list on 22 December 2026: several older names are gone, so a
  model with no route now says so rather than naming a model that would come
  back 404. `gemma-4-26b` and `gemma-4-31b` were listed as served by Gemini;
  they are open weights served by OpenRouter, and now say that.
- `assistant/commands/ai_cmd.py` carried a second copy of the local-fallback
  function, unreachable under the first. Removed.

## 6.5.8 - 2026-12-22

### Added

- OpenRouter is in the catalog with the models it actually has today, including
  the ones that cost nothing: `openrouter/free`, `z-ai/glm-5.3:free`,
  `nvidia/nemotron-3.5-lightning:free`, `google/gemma-4-31b-it:free`,
  `google/gemma-4-26b-a4b-it:free` and `liquid/lfm-3-1.7b:free`, each routed to
  OpenRouter. `models` still asks OpenRouter for its own list when a key is set.

### Fixed

- The OpenRouter setup line no longer names a model OpenRouter has dropped.
  `google/gemma-2-9b-it` is not in its list any more; the line now points at
  `google/gemma-4-31b-it:free`, which is there and costs nothing. The same name
  is corrected in the menu.

## 6.5.7 - 2026-12-22

### Fixed

- When a downloaded model will not run, the message says what to do in words
  that make sense. It used to read "Set If a local model fails in the
  settings", which is a settings label dropped into a sentence. It now reads
  "Choose a provider under "If a local model fails" in the settings", the same
  words the settings screen uses.

## 6.5.6 - 2026-12-22

### Fixed

- The Gemini models the app lists are the ones that answer. `models` now names
  `gemini-3.5-flash-lite` and `gemini-flash-latest`, which a free-tier key
  answers, and says plainly that a free-tier key is refused for
  `gemini-4-carbon`, `gemini-4-neon` and `gemini-helium`, which it is. Every
  listed Gemini model is routed to Gemini.
- A model the table says runs on this machine is no longer described two lines
  later as reachable only through an API. Its Runs line now says both, which is
  what is true of a model you can download and also reach at a provider.
- The README says which models the eight safe commands are offered to: a model
  reached over a link. A model running on this computer answers in words only,
  which is what it has always done, now stated.

## 6.5.5 - 2026-12-22

### Fixed

- The Gemini example the app offers is a model that still exists. Google has
  retired gemini-2.0-flash and answers it with a 404, so the setup line, the
  error hint and the menu now name gemini-flash-latest, which Google keeps
  pointed at its newest fast model. The models the catalog lists are unchanged
  and all still exist.

## 6.5.4 - 2026-12-22

### Fixed

- `timer 2 minutes tea` sets a two minute timer labelled "tea". A unit word
  straight after the number - minute, minutes, min, mins, hour, hours, second,
  seconds - is read as the unit instead of as the start of the label. Every
  form that worked before still works: `timer 10 tea`, `timer 90s tea` and
  `timer 1h30m tea` are unchanged.
- `timers` and `canceltimer` on the command line answer about the timers that
  are really running. A one-shot run now picks the timer file up before it
  reads it, so a timer that was running when the program closed is listed
  there, and can be cancelled there.
- A phrase the hearing engine was not sure about is read back and asked about
  before anything runs in the console `listen` loop, the same way the window
  already does it. Nothing doubtful is obeyed on either path.
- `doctor` has a Hearing line, in the same words `hearing` and `listen` use, so
  the self-check says whether anything can hear on this machine.
- When a model asks for one of its own tools and leaves out an argument that
  tool needs, the answer says so. Before, it said the tool was not one a model
  may run, which is not true and sent the model looking for another one.
- `ask`, `chat` and `code` with OpenClaw reach OpenClaw again. Those questions
  were sent to an empty OpenAI-compatible address instead of the gateway on
  127.0.0.1, so choosing OpenClaw and asking something could not be answered at
  all. The local gateway and the provider-hosted route both go to their own
  address with their own token now.

### Changed

- The testing page no longer writes down a test count, so that line cannot go
  stale as tests are added.

## 6.5.3 - 2026-12-21

### Changed

- The slim setup leaves out the parts of the window toolkit the program never
  uses, so it fits in a chat message as one file. Nothing in the program
  changes; the window, the menus and the speech all use the same code.

## 6.5.2 - 2026-12-21

### Added

- A second 64-bit Windows setup, ending in `-slim`, built from the same code
  with the hearing engine left out of it. It is small enough to send as a file,
  and **Install hearing** fetches the engine and the model on first use. The
  full setup, with the engine inside it, stays on the release as well.

## 6.5.1 - 2026-12-21

### Fixed

- Nothing the program shows tells anyone to run pip or a command line any more.
  When the hearing engine is missing, the message offers **Install hearing**,
  and that button now fetches the engine itself - the packages are downloaded
  and unpacked into the program's own folder, with no pip and no Python from
  the person using it - then downloads the model and says when it is ready. If
  there is no build of the engine for the machine, it says that in plain words
  and points at the speech-to-text API.

### Changed

- Every platform is published again: the 32-bit Windows build, Linux x64, Linux
  arm64 and macOS arm64 stay on GitHub, and the 32-bit build asks the app to
  fetch the engine at first use because the engine has no 32-bit build of its
  own. The 64-bit Windows setup carries the engine inside it. Only the 64-bit
  Windows setup is sent to him.

## 6.5.0 - 2026-12-21

### Fixed

- Hearing no longer falls back to the Windows recogniser without saying so. When
  the better engine is missing, the window says out loud that the weaker engine
  is being used and what that means for accuracy, and offers the fix.
- The engine now travels inside the 64-bit Windows installer, so hearing works
  the moment it is installed, with no Python, no command line and no pip.

### Added

- **Install hearing**, a button in the window and a line in the settings, and
  `hearing install` in the console: it downloads the speech model the engine
  reads, into the program's own folder, saying how far along it is and speaking
  when it is ready. If the engine is not part of this copy of the program it
  says why in plain words and offers the speech-to-text API instead.
- `hearing` reports whether the engine and a model are present.

### Changed

- The Windows speech recogniser is out of the listening path entirely, not
  merely last in a list. Hearing is faster-whisper on this computer, or the
  speech-to-text API when that is set; if neither can hear, the app says why,
  offers Install hearing, and nothing listens. `listen` in the console goes
  through the same engine.
- The release pipeline builds the 64-bit Windows setup only. The 32-bit code
  path stays in the program and in the tests, but it is not a deliverable: the
  hearing engine has no 32-bit build.

## 6.4.0 - 2026-12-21

### Added

- Every language the speech engine knows, all ninety-nine of them, with
  automatic detection first and any other code accepted by hand in the
  settings: Afrikaans to Cantonese, Sanskrit, Amharic, Basque, Welsh, Yiddish
  and the rest, not a curated shortlist.
- A language with no installed voice is now said to be missing, with the list
  of voices that are installed and where in Windows to add it, instead of the
  reply being read quietly by a voice that speaks something else.
- OpenClaw by voice, module by module: `openclaw connect`, `channels`,
  `install`, `models`, `gateway start`, `gateway status` and
  `openclaw send <channel> to <who> <text>`, as well as asking it a task.

## 6.3.3 - 2026-12-21

### Fixed

- `assistant/__init__.py` is whole again. The 6.3.2 commit carried a blanked
  copy of that file, which would have stopped the program from starting, so
  this build replaces it and sets the version to 6.3.3.

## 6.3.2 - 2026-12-21

### Added

- Saying **close**, **quit**, **goodbye** or **band karo** closes the assistant
  completely, through the same shutdown path as the Close button: no listening,
  no microphone, no child process, no window.
- **OpenClaw by voice**: "ask openclaw to ..." hands the task to it, and
  "openclaw status" checks it, on either of its two routes.
- Every language the engine can name is in the list - seventy-six names,
  including Greek, Hebrew, Hungarian, Vietnamese, Thai, Chinese simplified and
  traditional, English (India), Portuguese (Brazil) and Spanish (Mexico) - with
  automatic detection first and any other code accepted by hand.

## 6.3.1 - 2026-12-21

### Fixed

- The version number inside the program is 6.3.1. The 6.3.0 build carried
  6.2.0 in its title and its `version` answer, which is not what was published.

## 6.3.0 - 2026-12-21

### Added

- The Windows Voice Access words, as the floor rather than a subset: opening
  and closing programs and windows, switching windows, numbering everything on
  screen and clicking a control by its number or its name, scrolling, pressing
  keys and shortcuts, editing keys (select all, copy, paste, cut, undo, redo,
  save, delete), menus and dialogs through those keys, volume, brightness,
  Wi-Fi, settings, lock, sleep, restart and shut down, searching the web, and
  typing.
- `numbers`, `click`, `press`, `scroll`, `switchto`, `closewindow`,
  `brightness`, `wifi`, `sleep` and `voiceaccess` as commands, with
  `voiceaccess` reading the whole list out.
- His own phrases beside Voice Access's: kholo, band karo, awaaz badhao, awaaz
  kam karo, numbers dikhao, upar karo, neeche karo, agla window.
- `assistant/uia.py`: the screen read through Windows UI Automation and driven
  through the keyboard and mouse, with every value passed to PowerShell through
  the environment so nothing he says is ever pasted into a script.

### Notes

- Clicking, closing a window, Wi-Fi and sleep ask for a yes first; sleep also
  needs `allow_power_actions`. On a machine that is not Windows every one of
  these says so and does nothing.

## 6.2.0 - 2026-12-21

### Changed

- The microphone is a switch he works: **Microphone off** turns it on,
  **Microphone on** turns it off, and **Stop** stops listening. While it is on,
  each phrase is put in the command field and spoken back with the microphone
  level, and nothing runs until **Send**. Send also ends a capture in progress:
  it stops the microphone, keeps what was already heard and runs it. A phrase
  the engine is unsure of is flagged once, and the first Send asks before
  running it.

### Fixed

- No spoken path answers "I cannot do that" any more. A phrase with no command
  comes back as what was heard, the nearest commands that do exist, the offer
  of Dictate, and an offer to add the thing asked for.
- The reply voice speaks the chosen language: a named voice when one is chosen,
  otherwise the first installed voice that speaks that language, so Hindi is
  not read by an English voice. The Windows voice reads its text as UTF-8, so
  Hindi and other scripts arrive intact instead of as rubbish.
- A failing voice is no longer switched off silently: it is tried once more
  with the plain default voice, and if that fails it says what went wrong and
  leaves the answers on the screen.

## 6.1.1 - 2026-12-21

### Fixed

- The hearing line in the settings reads as one sentence when no engine is
  installed, instead of two sentences run together.

## 6.1.0 - 2026-12-21

### Fixed

- Close now closes. Closing the window, pressing Close or Control Q stops
  listening, releases the microphone, stops the voice, cancels the timers,
  terminates every child process the program started and ends the process, so
  no process of this program is left running afterwards.
- The microphone is understood by a real speech-to-text engine. Hearing is
  faster-whisper on this computer with the small model by default and the
  language set to Hindi, English or auto; a speech-to-text API is the fallback
  and the Windows recogniser is the last resort. The microphone level and the
  recognised words are shown and spoken. A phrase the engine is less than 0.55
  sure of is read back and asked for again. A phrase that changes something
  runs only after a spoken yes.
- OpenClaw is on the model list with the same how-it-runs value as every other
  model, and both routes are wired: its own gateway on this computer, and a
  provider that hosts it.

### Added

- **Dictate**, beside Send and on Ctrl+Shift+D: one press listens once and puts
  the words in the command field, to be checked, corrected and sent with Enter.
  It runs nothing by itself, so a phrase the assistant did not understand is
  never a dead end.
- Every language the engine knows: thirty-eight named in the settings, with
  automatic detection first, and any other language code accepted by hand.
- A phrase ends when the speaking stops, half a second after the voice, instead
  of after a fixed wait, and sound below 3 out of 100 is treated as room noise
  and never starts a command.
- The hearing settings: `stt_engine`, `stt_language`, `stt_model`,
  `stt_seconds`, `stt_api_url`, `stt_api_key`, `stt_api_model`, all also in
  the settings window with a line saying which engine will hear.
- The hosted OpenClaw route: `openclaw_hosted_url`, `openclaw_hosted_key`,
  `openclaw_hosted_model`.
- `openclaw` and `openclaw-hosted` as providers for `ask` and `chat`.

### Changed

- `listen` uses the new hearing module, so it no longer depends on the Windows
  recogniser alone.

## 6.0.0 - 2026-12-21

### Added

- Every model in the table now has a route that works: a download the app pulls
  through Ollama, a provider that serves it, or both. The table names the host
  for each one, so a model that needs a GPU is reached through its API rather
  than being a dead end.
- A light or heavy choice per model: `use light` picks the smallest model that
  runs here and downloads it, `use heavy` picks the heavy one and points the
  provider at whoever hosts it, and `use <model name>` chooses that model and
  sends it where it can run. The choice is kept as `model_weight`.
- `models` now prints, for every model, how it runs, whether it is light or
  heavy, and which provider hosts it.

### Notes

- The only entries with neither a download nor a host are the placeholder for
  someone's own gateway and models whose provider carries them under another
  name; each says so on its line.

## 5.9.0 - 2026-12-21

### Added

- Bark, MeloTTS, StyleTTS2 and Parler-TTS are wired as speaking engines, the
  same way CosyVoice is: each loads its own package and weights when they are
  installed, speaks through the app's own player, and says exactly what is
  missing when they are not. Their lines carry the weight and the GPU need.
  That leaves four voices named but not wired: MMS, VITS and YourTTS, IndicTTS
  and Qwen2.5-Omni and Qwen3-TTS, which need packages and hardware this project
  cannot set up for the person.

## 5.8.0 - 2026-12-21

### Added

- Help and feedback inside the window: a Help menu item that shows the address
  ayushkumarsahu836@gmail.com, the project page and the issues page, with a
  button that opens the GitHub issues page in the browser, which is the one
  window-opening action that was asked for.
- Licence and Privacy policy items in the same Help menu, each showing the full
  text inside the window, in a read-only box a screen reader can read.
- The licence and the privacy policy now travel inside the program, generated
  into `assistant/documents.py` by `tools/make_documents.py`, so a packaged
  build can show them without a folder of documents beside it. A test fails if
  the embedded copies and the files disagree.
- `feedback` now opens the issues page as well as printing the address, and
  `licence` and `privacy` print the embedded text.

### Fixed

- The privacy policy had two sections both called "Who to ask"; there is one.

## 5.7.0 - 2026-12-21

### Added

- Qwen's voice is wired. The `qwen-tts` engine sends the words to Alibaba's
  Qwen speech service with the person's own key (`qwen_tts_key`) and plays the
  WAV that comes back, so Qwen can be the assistant's speaking voice in a
  voice-to-voice exchange on any laptop, with no download. Without a key the
  engine says exactly what is missing and another voice is used.
- CosyVoice is wired. The `cosyvoice` engine speaks through Alibaba's open
  model once its package and model folder are installed (`cosyvoice_model`),
  and says why when they are not.

### Notes

- Qwen2.5-Omni and Qwen3-TTS, the open weights, remain listed as not wired:
  they need the Qwen package and a GPU.
- The Qwen TTS request is tested against a stand-in answer of the documented
  shape; it has not been sent to Alibaba's live service, since there is no key
  here.

## 5.6.0 - 2026-12-21

### Added

- Every model now carries a plain answer to "can it be downloaded, or does it
  need an API", and `models` prints it on its own line under each one:
  downloaded here, both, through an API, or neither yet. The full list is
  printed whether or not a provider answers, so it can never come back empty.
- Qwen's voice models are in the voices list: Qwen-TTS (Qwen2.5-Omni and
  Qwen3-TTS) and the CosyVoice family, marked as not wired yet, along with
  ChatTTS, OpenVoice, Fish Speech, Tortoise, Zonos, Dia and Kani-TTS.
- The README says which of the models are open source and which are proprietary,
  and states that OpenClaw is wired rather than named: `openclo` checks,
  connects, asks, lists channels and sends, each with a test.

### Notes

- The NVIDIA Nemotron entries were in the table and are now always visible in
  `models`, with how each one runs.

## 5.5.0 - 2026-12-21

### Added

- The model table covers the whole families rather than a selection: Meta's
  Llama (3.2, 3.1, 3.3), Google's Gemma (2, 3 and 4), NVIDIA's Nemotron 3.5,
  Alibaba's Qwen 2.5 from 0.5B to 72B, Mistral and Mixtral, DeepSeek R1 and V3,
  Microsoft's Phi, Muse Glimmer, Gemini and Claude. Each entry carries memory,
  disk, GPU or NPU need, whether it runs locally, and which provider serves it.
- Thirteen models can be downloaded and run from inside the app through Ollama,
  including the small Qwen, Gemma, Phi, Mistral and DeepSeek ones, and
  `download` sets the chosen one up and tries it. The rest are listed with what
  they need and marked as not runnable here yet.
- Voice preview: `preview hindi` (or any of eighteen languages) speaks a short
  sample in that language, and the settings dialog has a Preview this voice
  button and a Preview in list. The sample is spoken by the app itself, in the
  window, with nothing else opening.
- The preview language is saved with the other settings, so the voice and its
  language stay as he chose them.
- Hindi voices are listed with their engines: the Windows Hemant and Kalpana
  voices, macOS Lekha, Speech Dispatcher on Linux, and XTTS-v2 through Coqui.
  MMS, VITS and YourTTS, and IndicTTS are listed as not wired yet.

## 5.4.2 - 2026-12-21

### Fixed

- The window no longer opens a PowerShell console. Every child process the
  program starts is created with CREATE_NO_WINDOW and CREATE_NEW_PROCESS_GROUP
  in the creation flags and STARTF_USESHOWWINDOW with SW_HIDE in the startup
  info, and PowerShell is called with `-WindowStyle Hidden` and
  `-NonInteractive`. This covers the Windows voice, the recogniser, the voice
  list, volume, battery, tasklist, netsh, Ollama, the OpenClaw bridge, opening a
  program, the clipboard and the setup file an update runs.
- The list of Windows voices is asked for once and cached, so opening the
  settings does not start PowerShell again for every refresh.

### Added

- A test that reads the source and fails if any module starts a process outside
  `assistant/proc.py`, and a test that the Windows flags are set. `tools/audit.py`
  runs the same check every round.

## 5.4.0 - 2026-12-21

### Added

- Help and feedback inside the program, on every platform: `feedback` (also
  `contact`) prints the address ayushkumarsahu836@gmail.com and the project's
  issue page, which goes straight to GitHub. In the window it is the Help menu,
  "Help and feedback", on Ctrl+H.
- `licence` (also `license`) shows the MIT licence, and `privacy` shows the
  privacy policy. Both read the project's own files when they sit beside the
  program and fall back to a short true summary when they do not. Both are in
  the window's Help menu as well.
- The privacy policy now ends with who to ask: the address, the project, and a
  statement that it covers every version and platform.

## 5.3.1 - 2026-12-21

### Fixed

- The 5.3.0 release failed on three of the five build jobs, and the fault was a
  test I added in the same commit: it checked which Qt the window found without
  skipping when no Qt is installed, and the Linux and Windows 64-bit jobs run
  the tests before they install a toolkit. The test now skips when there is no
  window toolkit, which is what the rest of that file already did.

## 5.3.0 - 2026-12-21

### Added

- The 32-bit Windows build is a window, not a console. PySide6 has no 32-bit
  package, but PySide2 (Qt5) 5.15.2.1 does, up to Python 3.10. The program now
  imports PySide6 first and falls back to PySide2, and the 32-bit job uses
  Python 3.10 x86, installs PySide2, builds with `--windowed` and runs the same
  PE subsystem check as the 64-bit build, so a console build cannot be published
  on either architecture.

### Notes

- The Qt5 path is checked on Windows x86 by the build itself, which prints the
  Qt major version and refuses to build if no window toolkit is found. It has
  not been opened on a 32-bit Windows machine by a person yet.

## 5.2.2 - 2026-12-21

Found by a fresh audit of the project, not by a bug report. The audit is now a
script, `python3 tools/audit.py`, and every release runs it.

### Fixed

- **F3 and F5 did nothing when typed.** The shortcut table said F3 is `stop` and
  F5 is `clear`, but neither was a command, so pressing the key did what the
  table said while typing the word answered that it did not know it. `stop` and
  `clear` are real commands now, with aliases, and the audit fails if a shortcut
  ever points at a command that does not exist again.
- **The microphone switch claimed to be on where it cannot work.** On a machine
  without speech recognition, turning it on saved "on" and said it could not be
  used. It now leaves the setting alone and says nothing was changed.
- **The window froze while a model downloaded.** A multi-gigabyte download ran
  on the window's own thread, so the window stopped answering the keyboard and
  the screen reader with no explanation. The model download and the update
  download now run in a background thread, the window stays usable, and the
  answer appears in the status line when it finishes.
- **The update wording was out of date.** `updates.check` still said automatic
  updates were not enabled, while the window now downloads and installs one
  after a yes. The words match what the program does.
- Removed dead code: `catalog.where_of`, `cli.greeting_for`, and seven imports
  that nothing used.

### Added

- `tools/audit.py`: compiles every file, finds imports nothing uses, checks the
  version against the README and the CHANGELOG, checks the command count in both
  places, checks every shortcut against the registry, and checks every command
  has a summary and a usage line.

## 5.2.1 - 2026-12-21

### Fixed

- The Windows 64-bit build was made with PyInstaller's console mode, so a
  console window opened behind the application. It is now a windowed build, and
  the workflow reads the executable's PE subsystem and fails the build if it is
  not 2, which is the Windows GUI. The 32-bit build stays the console, because
  the window toolkit has no 32-bit package.
- The Start menu entry is now the plain name, All-in-One Assistant Pro, with no
  version after it.
- Enter now presses the focused button, the same as Space, so nothing needs a
  mouse and neither key is required in particular.

### Added

- Download a model: a button in the window, Ctrl+D, a menu item, F11 in the
  console and the command `download`. It lists the small models, downloads the
  one chosen, makes it the chosen model, and tries it with a short question, so
  "downloaded" means it answered. If it will not run, the answer says so and
  points at the fallback provider.
- Check for updates can download and install the new version from inside the
  application. It asks first, downloads the setup file for this machine, checks
  its size, runs it, and closes this copy when it starts. Nothing is downloaded
  unless the answer is yes.

## 5.2.0 - 2026-12-21

### Added

- The microphone has a switch of its own in the settings, in the window and as
  item 9 on the settings screen, so it can be turned off and on at any time
  rather than only at the moment the window opens.
- A model installed on this computer can fall back to a provider over the
  internet when it will not run. "If a local model fails" and "Model there" in
  the settings choose where it goes; with both empty nothing is sent anywhere
  and the failure is reported plainly.
- Anthropic is a sixth provider, with its own address, headers, request shape
  and model names, and Claude models are in the list of what each one needs.
- A "How to get the API" button beside the provider in the settings dialog, an
  `apikey` command, Ctrl+K in the window and F4 in the console, all opening the
  page where the chosen provider makes its keys. Nothing is filled in or
  created for him.
- The voice list now names every open source voice model worth using, with its
  languages and whether this assistant can drive it today, and F6 lists the
  voices on the machine.
- The small local models include Llama 3.2 1B and 3B, so a two gigabyte
  machine has something that fits.

### Changed

- The settings screen has 13 numbered items: the microphone and the fallback
  provider were added before the update check, so the update check is now 11,
  reading every setting is 12 and closing is 13.

## 5.1.1 - 2026-12-21

### Fixed

- In the settings dialog the microphone checkbox sat between the role list and
  the role's own description, so the description read as if it belonged to the
  microphone. The order is now the role, its description, then the microphone.

## 5.1.0 - 2026-12-21

### Added

- The microphone opens as soon as the window opens, without being switched on
  by hand, when speech recognition is available and the setting "Listen as soon
  as the window opens" is on. A Start listening / Stop listening button closes
  it at once, saying "stop listening" closes it, and a microphone that never
  answers closes itself after three tries and says so.

### Fixed

- The 32-bit Windows build failed because PySide6 has no 32-bit Windows
  package. That build now installs no window toolkit and produces the console
  version, which is what a 32-bit machine gets; the 64-bit build carries the
  window. The README's platform table says so.

## 5.0.0 - 2026-12-21

### Added

- A real window, which is now what starts when the assistant is opened. An
  answer area, a command field with Enter to send, and buttons for Send, Stop
  speaking, Settings, Check for updates and Close, with a menu bar for File,
  Settings and Help. Standard Qt widgets, so Windows hands them to NVDA and
  JAWS as ordinary controls rather than a drawn surface.
- The settings inside the window: voice on or off, the voice to use, the
  speaking speed, the voice engine, the AI model, the provider, the assistant's
  name, the role, check for updates, and read every setting. Voice, voice to
  use, engine, provider and role are lists moved through with the arrow keys;
  speed is a number box; name and model are text fields. Tab order is set
  explicitly and a test walks it. Every control carries an accessible name.
- Keys in the window: Ctrl+U for updates, Ctrl+, for settings, Ctrl+Shift+V for
  the voice, Ctrl+R to read every setting, F1 for the command list, F9 for the
  version, Ctrl+Q to close.
- `python main.py --console` still gives the console, and a machine without the
  window toolkit falls back to it on its own.

### Changed

- The build installs PySide6 and bundles it, so the single file carries the
  window. That is why the installer is larger.

## 4.3.0 - 2026-12-21

### Added

- A "Check for updates" choice on the settings screen, number 9, so the check
  can be asked for by hand and not only when a notice appears. It says out loud
  and on the screen whether a newer version exists, which version it is, and
  where to get it, and it never downloads or installs anything.
- F8 checks for updates from the prompt, with `update` beside it in the
  shortcut table, so nothing depends on a key working.

### Fixed

- F7, F9 and F10 never fired on Windows. The reader treated the function-key
  byte and the arrow-key byte as the same thing, so F7 was read as Up, F9 as
  Right and F10 as Left. The two are now told apart by their prefix, and a test
  checks that every shortcut in the list has a real key code on Windows and in
  a terminal. F4, F6 and F8 were missing from the terminal map and are there
  now.
- 4 tests over the menu option and the key codes. 563 tests in all.

## 4.2.2 - 2026-12-21

### Changed

- A documentation sweep, so the repository says what the code does: the
  command count (64), a keyboard-shortcut table with the typed command beside
  every key, a "what changed recently" section, the model and voice tables with
  requirements, the two model routes, the OpenClaw bridge and its connect flow,
  the installer and platform table, the minimum versions, the privacy and
  security pages, and the maintainer contact, all in the README.
- docs/TESTING.md now lists what the new tests cover and the real count;
  docs/INSTALLER.md says why `--collect-submodules assistant` is required;
  docs/README.md lists every page; the landing page describes the name, the
  role, `listen`, the update notice and the OpenClaw bridge.
- Stale statements removed: "62 commands", the claim that the OpenClaw bridge
  never installs anything (it can, with a yes, through OpenClaw's own
  installer), and the F10 row that named a different command than the key runs.

### Added

- 16 tests over the documentation itself: the command count, every shortcut in
  the table with its typed command, the voice, provider and safe-command
  counts, every version from 1.0.0 to now in the changelog, both real defects
  recorded, every docs page present and listed, privacy and security linked,
  the minimum-version table, the recent-changes section, the model table, the
  contact address, and that TESTING.md says how to run the suite. 559 tests in
  all.

## 4.2.1 - 2026-12-21

### Fixed

- A test of the OpenClaw install line asked for the Linux command on every
  system, so the Windows build failed on it while the program itself was
  right. It now checks the command that belongs to the system it is running
  on. Nothing in the program changed.

## 4.2.0 - 2026-12-21

### Added

- `openclo connect`: installs nothing without a yes, starts nothing without a
  yes, and says which steps only the person can do. If OpenClaw is missing it
  shows OpenClaw's own documented install command for the system and runs it
  only on a yes; if the gateway is stopped it offers `openclaw gateway start`
  on a second yes, then reports the status and the channels it found, and names
  the Telegram bot token and the WhatsApp QR pairing as things only the person
  can do. It never reads or writes OpenClaw's configuration and never copies a
  token.
- Every command that needs a model now offers both routes right there. `ask`,
  `chat` and `code` with no model set print three clean choices - the small
  local models by name, and the providers with their key pages - instead of a
  sentence pointing at setup. Nothing in the app needs a paragraph read to
  find the way forward.
- 9 tests over connecting and the two routes: the documented install line
  shown and nothing run without a yes, the installer run once on a yes, a
  running gateway reported with its channels, the gateway start needing its own
  yes, and the remote route appearing in `ask` and `code`. 543 tests in all.

## 4.1.0 - 2026-12-21

### Added

- `setup` now asks where the model should run before anything else: a small
  model on this computer, or a provider over the internet. It names this
  machine's memory, lists the three small models with what each needs and the
  exact `ollama pull` line, and says plainly that nothing is hosted here - a
  remote model means a provider you have a key for. Everything a local model
  can do also works through a provider, so a small machine is not a dead end.
- Requirements for every model, in one line each: memory, disk, whether a GPU
  or NPU is needed, local or remote, and the provider when it is remote. They
  appear in `models` and in a README table. An unknown size is called unknown.
- OpenClaw channels and sending: `openclo channels` lists the chat channels
  OpenClaw has connected, and `openclo send <channel> <who> <text>` sends one
  message through one of them with `openclaw message send`. The exact text and
  recipient are shown and spoken, the assistant says a message from your
  account cannot be unsent, and nothing goes until you type `yes`.
- A README section saying exactly which OpenClaw interfaces are used
  (`--version`, `gateway status`, `doctor`, `/v1/models`,
  `/v1/chat/completions`, `channels status --probe`, `message send`) and which
  are not (`/v1/responses`, `/tools/invoke`, its configuration files).
- 21 tests: the requirement lines, the setup choice on a small machine, the
  channel list, a refused send for a channel OpenClaw does not list, the exact
  arguments handed to `openclaw message send`, a queued delivery, and that
  nothing is sent without a yes. 534 tests in all.

## 4.0.2 - 2026-12-21

### Fixed

- `listen` could loop for ever on a machine where the speech recogniser starts
  but never hears anything, which is what a Windows build machine without a
  microphone looks like. Three empty answers in a row now close the microphone
  and say so, instead of repeating "I did not catch that" without end. The
  test that runs every command on a machine claiming to be Windows no longer
  opens a microphone at all.

## 4.0.1 - 2026-12-21

### Fixed

- The built program could not start: the command modules are imported by name
  at run time, and the single-file build was made without them, so it stopped
  with "No module named 'assistant.commands.core'". Every installer built so
  far has this fault. The build now passes `--collect-submodules assistant` in
  the workflow and in build_exe.bat, and the same build was made and started
  here to prove the modules are inside it.
- The first-run question can no longer stop the assistant from starting. It is
  asked only when a person is at a keyboard and no command was given on the
  command line, and a closed console, a Control C or a settings file that
  cannot be written all leave the general role in place and carry on.

### Added

- A what-is-new notice. When the update check finds a newer version, the
  assistant shows and speaks a short summary of that release, taken from this
  project's own CHANGELOG at that tag, and offers three choices: copy the
  notes, close the notice, or open the download page. Nothing is downloaded or
  installed unless one of those is chosen, a closed notice is not shown again
  in the same session, and `update notes` shows it again on purpose.
- 12 tests over the notice: the right changelog section, Markdown turned into
  words, notes that cannot be read, a release with no entry, dismissal for the
  session, copying, a copy that fails, and the download page opening only when
  chosen. 512 tests in all.

## 4.0.0 - 2026-12-21

### Added

- The assistant can be given a name of its own. It is used in the prompt, in
  the first line it says, and in the console window title. `settings set
  assistant_name <name>`, or number 7 on the settings screen.
- One question on the first run, spoken and printed, with numbered choices:
  what do you mostly do on this computer. Student, developer, writer,
  researcher or general. The answer changes how a model is asked to answer
  `ask`, `chat` and `code`, and it puts the commands worth starting with first
  in `help`. It is asked once, and `role` shows or changes it afterwards.
- A `listen` command: spoken commands, using the speech recognition that comes
  with Windows through PowerShell, so nothing has to be installed. It says out
  loud when the microphone opens, repeats what it heard before doing anything,
  and closes the microphone on "stop listening" or Control C. Nothing listens
  unless `listen` is typed. Where that recognition is missing it says so and
  leaves you typing.
- `mic` now answers whether spoken commands can work on this machine, instead
  of explaining why they were not built.
- `update` opens the release page in the browser when there is a newer version,
  and says that installing the newer setup over the old one keeps your
  settings. It still downloads and installs nothing.
- The settings screen has two more numbers: the name (7) and the role (8).
  Reading every setting moved to 9 and closing to 10.
- README sections on the name and the role, on spoken commands, and on
  updating over an old install.

### Changed

- The first line of `help` uses the chosen name, and for a role other than
  general it names the commands worth starting with.
- 36 new tests: the name in the prompt, the greeting and the window title; the
  role question, its numbers and its words; the role reaching the model; the
  spoken-command loop, its stop phrases and its refusal where recognition is
  missing; the update page opening; the two new settings-screen choices. 500
  tests in all.

## 3.8.0 - 2026-12-21

### Added

- A note in the README and in docs/README.md that
  `docs/google78d04e375c9e4507.html` must stay: it is Google's site verification
  file, it must contain exactly its one line, and removing it un-verifies the
  landing page.
- 3 tests over the landing page and that file: the page has a title, a
  description, a canonical link, one h1, no script, and links to the repository;
  the verification file exists with exactly that one line; and the README says
  not to delete it.

## 3.7.0 - 2026-12-21

### Fixed

- The Windows installer build failed with `Unrecognized [Setup] section
  directive "WindowTitle"`. WindowTitle is not an [Setup] directive at all: the
  window title is the `SetupWindowTitle` message, so the version now goes there,
  where Inno Setup accepts it.
- A test now checks that the version is in `SetupWindowTitle` and that
  `WindowTitle` is not used as a directive, so that mistake cannot come back.

## 3.6.0 - 2026-12-21

### Added

- A landing page for GitHub Pages at docs/index.html: one heading, what it is,
  who it is for, the install line, what works today, links to the repository,
  the setup guide, the privacy page and the issue tracker. No JavaScript, no CSS
  needed, proper title and meta description, a canonical link, and it collects
  nothing.

## 3.5.0 - 2026-12-21

### Fixed

- The hang on the Windows runner, found and fixed: the shortcut reader called
  `msvcrt.getwch()` without first checking that there is a terminal, and with no
  terminal that call waits forever for a keypress. A pipe, a redirected file and
  a test runner all hit it, which is why the Windows job sat in "Run the tests".
  It now returns "no keys here" when there is no terminal, and the ordinary
  prompt is used, exactly as on Linux.
- A test proves the reader returns at once and does not block when there is no
  terminal.

### Changed

- 1 more test. 461 in total.

## 3.4.0 - 2026-12-21

### Changed

- The workflow runs the tests with `-v`, so if a test ever hangs on a runner the
  log names the last test that started. That is how a hang gets diagnosed instead
  of guessed at.

### Note

- A Windows job spent fourteen minutes inside "Run the tests" on the 3.0.0 tag,
  which no test here takes longer than twenty seconds to do, so the job was
  cancelled rather than left to sit. The verbose run will name the test if it
  happens again.

## 3.3.0 - 2026-12-21

### Added

- A social preview card at docs/social-preview.png: 1280 by 640, dark, the name
  and one line in large type, nothing decorative. GitHub takes it from Settings,
  then Social preview.
- The first screen of the README now says what it is, who it is for, how to
  install it in one line, what works today, and invites a star without begging.

### Changed

- The repository description is "A screen-reader-first voice assistant for
  Windows, written in Python. Answers in words, speaks them, and asks before it
  changes anything." Topics now include assistive-technology, blind, jaws,
  gemma, llama, openai-compatible and beginner-friendly beside the ones already
  there.

## 3.2.0 - 2026-12-21

### Added

- A Maintainer and contact section in the README, and the same public address in
  SECURITY.md for private reports: ayushkumarsahu836@gmail.com. Nothing else
  about him is in the repository.

### Fixed

- Two VS Code tests assumed a `code` command was on the path, which it is not on
  a clean runner, so the Linux job went red for a test that was wrong rather than
  a program that was. They now set the path themselves.

## 3.1.0 - 2026-12-21

### Added

- After `code` saves a file, if Visual Studio Code is on the path it offers to
  open the file there, with a yes; if it is not installed it says so plainly and
  gives the page to get it from.
- `code` can also ask the model for a VS Code snippet - a `launch.json` or a
  settings snippet - shown as text for him to save, and never written into a
  project automatically.
- The extension he chooses still decides the format, even when the path he types
  has none.
- 3 more tests. 460 in total.

## 3.0.0 - 2026-12-21

### Fixed

- The build matrix no longer uses runner labels that do not exist. A job whose
  label GitHub does not have does not fail: it queues forever, which is what was
  happening. `windows-11-arm` (not generally available) and `macos-13` (retired)
  are gone, and the README marks those two cells "not built, no runner" with the
  reason instead of leaving them waiting.
- macOS builds on `macos-latest`, which is Apple silicon, and the Windows x64
  installer job stands on its own so it can go green even if another cell has
  trouble.
- Several README sections that had been written but never actually landed are
  there now: offline versus over the internet, the real minimum platforms, what
  works with no model, asking for code, the screen-reader setup guide, the setup
  wizard, and the table of what is built for which machine.

### Changed

- 2 more tests: only generally available runner labels are used, and the Windows
  x64 installer job is independent. 457 in total.

## 2.9.0 - 2026-12-21

### Changed

- `code` asks which format he wants before saving - py, js, ts, html, css, json,
  sh, ps1, bat, java, c, cs, go, rs, sql, md or txt - and uses that extension,
  even when the path he types has none. Enter means txt.
- `code` offers an explanation after showing the code: basic for a few plain
  sentences, detailed for a step-by-step walk through each part, or Enter for
  none. The explanation comes from the model and the reply says so.
- Generated code is still never executed, and a test now checks that code which
  would create a file does not create one.
- 5 more tests. 455 in total.

## 2.8.0 - 2026-12-21

### Added

- NVIDIA's open Nemotron 3.5 family, by the names on its model cards:
  `nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16`,
  `-Super-VL-120B-A12B-BF16`, `-Bolt-E4B-4GB` and `-Bolt-E2B-2GB`, each with
  its size and the machine it needs.
- `setup ollama`: the same step-by-step guide as the docs, printed in the
  assistant, including the note that he may not need Ollama at all.
- `code <what it should do>`: the model writes code, it is shown in full, and he
  is asked for a path to save it to. Enter alone saves nothing, an existing file
  needs a yes, and nothing is ever run.
- A failed model is no longer a dead end: `ask` falls back to the assistant's own
  commands for the question, shows what it found, and offers a retry.
- The README now states the real minimum platforms rather than implying any
  Windows, says what works with no model at all, and describes the `code`
  command.
- 9 more tests. 450 in total.

### Based on

- https://huggingface.co/models?search=nemotron and
  https://developer.nvidia.com/topics/ai/nemotron, read 21 December 2026.

## 2.7.0 - 2026-12-21

### Added

- A build matrix covering every architecture asked for: Windows x64 and x86
  (32-bit Python), Windows arm64 on `windows-11-arm`, Linux x64 and arm64 on
  `ubuntu-latest` and `ubuntu-24.04-arm` with a single file and a `.deb`, and
  macOS x64 on `macos-13` and arm64 on `macos-14`.
- Every artifact name carries the platform and the architecture, the installer's
  display name and file name carry the architecture, and `version` prints the
  architecture it is running on.
- The README has a table of platform, architecture, what is produced and whether
  a run has actually produced it. A cell that cannot build is marked not built
  with the reason, and the Windows arm64 cell is allowed to fail without failing
  the run.
- 3 more tests over the workflow: every runner is asked for, every artifact name
  carries its architecture, the `.deb` is built, and a cell that cannot build is
  allowed to fail rather than being faked. 441 in total.

## 2.6.0 - 2026-12-21

### Changed

- The Windows setup program is a proper wizard now: welcome, licence with "I
  accept the agreement" before Next is enabled, a privacy policy page, the
  install folder, the start menu folder, an optional desktop icon, a ready page
  with the version, progress, and a finish page with "Launch All-in-One
  Assistant Pro". The version is in the window title and on the welcome and
  finish pages, read from the same version the code reports.
- `PRIVACY.md` added, and the installer's privacy page is that file: what stays
  on your computer, that keys stay on your machine, what leaves it and only when
  a remote provider is used, and what the uninstaller keeps.
- Every page is a stock Inno Setup page, so nothing steals focus from a screen
  reader, and it never installs silently by default.
- The uninstaller removes the program and the documents it copied, and leaves
  the person's settings, notes, to-dos, timers, chats and skills alone.
- 8 more tests that read the setup script: licence page, privacy page, version
  in the title, the wizard pages, the desktop icon and launch entry, no custom
  pages, no silent default, and an uninstall list that never names the person's
  data folder. 438 in total.

## 2.5.0 - 2026-12-21

### Added

- `docs/API-SETUP.md`: a step-by-step guide for a screen-reader user, one
  section per provider, saying where the key comes from, where it is pasted, and
  how to check it worked with `aimodel`, `model` and `ask`. Linked from the
  README and reachable with `keys`.
- Every model line now starts with `[over the internet]` or
  `[offline, on this machine]`, and the `models` view lists the open models that
  can be downloaded and run offline: Gemma 4 by its model card names and
  Meta's open-weight Muse Glimmer 1.5.
- `models` says plainly that no voice engine needs an API or a key.
- `doctor` now runs the read-only commands a model may use (`read_time`,
  `read_battery`, `read_disk`) and reports what each returned, and says which
  of the tools it does not run in a check because they add or open something.
- The README states that the installer is self-contained, that Python is not
  needed, exactly what the build bundles, and that a clean Windows machine
  speaks with the built-in PowerShell System.Speech voice because the pywin32
  engine is not bundled.

## 2.4.0 - 2026-12-21

### Changed

- The model catalogue was checked against current releases on 21 December 2026
  and corrected. Older names are no longer listed as current:
  - Meta's Muse Glimmer 1.5 (18 December 2026), `meta/muse-glimmer-1.5` at
    OpenRouter, with its documented need of about 32 GB of memory on a Mac or a
    PC with one RTX 4090.
  - Google's Gemma 4 (Apache 2.0, 2 April 2026) by its model card names:
    `google/gemma-4-E2B-it`, `google/gemma-4-E4B-it`,
    `google/gemma-4-26B-A4B-it`, `google/gemma-4-31B-it`, and `gemma4:12b` /
    `gemma4:26b-a4b` on Ollama.
  - Gemini by the codes on Google's API page: `gemini-4-carbon`,
    `gemini-4-neon`, `gemini-helium`.
  - GitHub Models: no name was confirmed, so none is listed, and the screen says
    that plainly instead of repeating an old one.
- Where a memory figure is not published, the line says unknown rather than
  guessing, and a model is only marked "cannot run on a small laptop" when that
  is documented.
- Every voice engine now carries its languages, and F5-TTS (MIT) joins as an
  optional local engine beside Coqui, Piper, Kokoro, mimic3, flite, festival,
  pico2wave, espeak-ng, espeak, spd-say and the system voices. Nothing is
  downloaded and no weights are in the repository.

### Based on

- https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/,
  https://deepmind.google/models/gemma/gemma-4/, https://huggingface.co/blog/gemma4,
  https://research.meta.ai/blog/muse-glimmer-1-5,
  https://thenewstack.io/meta-muse-glimmer-1-5-local/, OpenRouter's own model
  list at https://openrouter.ai/api/v1/models, https://ollama.com/library/gemma4/tags,
  https://ai.google.dev/gemini-api/docs/models and https://github.com/SWivid/F5-TTS.

## 2.3.0 - 2026-12-21

### Added

- `keys`: for each provider, the exact page a key comes from, what it costs and
  whether the model runs remotely or on this machine. The README has the same
  as a table.
- Every model in `models` carries a `[remote]` or `[local]` label and a note on
  what it needs to run here. A model that cannot run on a small laptop says
  "cannot run on a small laptop" with the memory it would need, everywhere it
  appears.
- Five more local voice engines, all optional and none downloaded by the
  assistant: Coqui TTS (the open source Python library), Piper, pico2wave,
  flite, festival and mimic3, beside the ones already there. Each says "not
  installed" with the reason and the fallback chain is unchanged.
- The settings help and the `models` view now say what has to be installed for
  each local option, with memory and disk sizes, and say plainly that you
  install it yourself.
- 8 more tests. 425 in total.

## 2.2.0 - 2026-12-21

### Added

- `model`: one line saying the provider, the model name, and whether that name
  is live (the provider listed it just now), unconfirmed (the provider answered
  without listing it), or documented (the provider did not answer, so the name
  comes from the docs). With nothing chosen it says so plainly.
- `models` now lists what the assistant can ask a model to do, one line each,
  and says which of those act on the machine and need his permission.
- `shortcuts`: the function keys that work in the prompt - F1 help, F2 repeat,
  F3 stop the voice, F5 clear, F7 settings, F9 version, F10 quit - listed and
  spoken. They are unmodified function keys because NVDA, JAWS and Windows all
  use a modifier with their own keys, and every one has a command that does the
  same thing. When keys cannot be read, the ordinary prompt is used.
- The README now says what OpenClaw itself can do, so the choice is informed.
- 18 more tests. 417 in total.

## 2.1.0 - 2026-12-21

### Added

- `openclo`: a thin bridge to OpenClaw, the separate self-hosted agent you
  install yourself. It reports whether the `openclaw` program is on the path,
  what its version says, whether the gateway answers on `127.0.0.1:18789` and
  whether a gateway token is set (masked). `openclo ask <task>` hands the words
  to the gateway's own `/v1/chat/completions` address and shows its answer. No
  token means nothing is sent; nothing listening means it says so and gives the
  command that starts the gateway. Nothing is installed, started or configured,
  and no key is passed to it silently.
- The `models` view now gives one line per generation model about the kind of
  computer work it suits, and `ask` says which model answered.
- 14 more tests for the OpenClaw bridge, using a fake program on the path and a
  fake gateway on a loopback port. 399 in total.

### Based on

- OpenClaw's own documentation, docs.openclaw.ai, read 21 December 2026: the
  default gateway port, the HTTP addresses on that port, the token settings and
  the CLI commands used to check it.

## 2.0.0 - 2026-12-21

### Added

- `models` now shows both kinds of model in one place: the generation models,
  each with one plain line saying what it is for, and the speech models that
  read answers out loud on this computer. Where the provider can list its
  models, that is the provider's list; where it cannot, the names come from the
  documentation and the screen says so.
- `setup`: the whole first-run path once. It says GitHub Models is free with
  the GitHub account he already has, gives the token page and the one line that
  prints a token, takes the token, saves it, chooses a model, and shows the key
  masked. If a token is already saved it says so and stops; `setup again` goes
  through it once more.
- A model may now run eight of the assistant's own commands from an answer:
  `read_time`, `read_battery`, `read_disk`, `add_note`, `set_timer`,
  `open_app`, `open_folder`, `find_files`. The answer says what was run. The
  list has no delete, no shutdown, no restart, no lock, no typing, no install,
  no settings change and no download, a name outside it is refused and the
  refusal is shown, and anything needing a typed confirmation is not in it at
  all. `settings set allow_model_commands no` turns it off, and the local
  Ollama provider is never given the list.
- 22 more tests: the allowlist and its refusals, a fake model's tool call being
  run and its words going back to the model, a model that only asks for tools,
  the allowance being switched off, `setup` and `models`. 385 in total.

### Not added, on purpose

- The model still cannot touch anything destructive or system-changing, and
  nothing it says is executed as a shell command.

## 1.9.0 - 2026-12-21

### Added

- OpenRouter, at https://openrouter.ai/api/v1, which carries Llama, Gemma and
  many other makers' models. Key from https://openrouter.ai/keys.
- Google Gemini, through Google's OpenAI-compatible address. Key from
  https://aistudio.google.com/apikey.
- Both are in the provider list in `menu`, item 6, and in `settings`, and the
  README has a table saying where each key comes from and an example model name
  for Llama, Gemma, Gemini and GitHub Models.
- `ai_base_url` now overrides the address for the new providers too, and GitHub
  is still the default. The key handling is the same as before: settings file
  only, masked in every display, never in the log or in `report`.
- 9 more tests: the two addresses, the setup lines, the key arriving as a
  bearer token at a fake server, a refused key, and the masked status. No real
  OpenRouter or Gemini request was made. 363 in total.

## 1.8.0 - 2026-12-21

### Changed

- One approval per skill. `propose` shows what the file does and asks once
  whether to add it; a yes installs it, registers the command while the
  assistant is still running, and answers with one line saying what was added,
  what it does and how to use it. A no leaves it in the staging folder, where
  it cannot run.
- `skills install <name>` is the same single question for a skill that was left
  in staging, and it also works straight away instead of after a restart.
- `skills remove <name>` takes the command out of the list at once.

### Not changed, on purpose

- Nothing model-written runs before that yes, and a candidate still only ever
  lands in the staging folder first.
- 6 more tests for the one-approval flow. 354 in total.

## 1.7.0 - 2026-12-21

### Added

- `install <path>`, which runs one installer file the person names. It shows
  the full path, the size, the SHA-256 and the exact line it would run, then
  asks for the word INSTALL. A plain yes is not enough and no answer is
  remembered. It refuses disk images, archives, unknown file types, empty
  files and anything inside the skills staging folder, and it says why. It does
  not check a signature: the hash is there so the person can compare it with
  the publisher.
- 21 more automated tests for it, using a small shell script in place of a real
  installer. 348 in total.

### Not added, on purpose

- No automatic download and no guessing which installer to run. The person
  names the file; the assistant shows the line and asks.

## 1.6.0 - 2026-12-21

### Added

- Five more voice engines, all from programs that are already on the machine:
  `espeak-ng`, `espeak`, `spd-say` and `say` are found on the path, and `piper`
  uses a program and a voice file named in the settings. Nothing is downloaded
  and no model weights ship with this project. A sentence goes to the program
  as an argument or on standard input, never through a shell.
- A failing voice program is reported with its reason, and a program that never
  finishes is given up on, so a broken engine cannot freeze the assistant.
- 26 more automated tests: twenty for those engines, using small fake programs
  on the path, and six that read the workflow file and check that the three
  systems are asked for, that every job runs the tests before building, and
  that nothing in it starts the program it built. 327 in total.
- A Linux job and a macOS job in the workflow: each runs the tests and builds a
  single file with PyInstaller, and keeps it with the run. What that proves is
  that the tests pass on that system and that the build tool produced a file.
  It does not prove the program runs there; nothing in the workflow starts the
  built program.

### Changed

- The workflow is now called "Build and test", and the Windows installer job
  still attaches the installer to a tag's release.

## 1.5.0 - 2026-12-21

### Added

- Skills: a folder of small command files in the user's own folder, loaded at
  start and listed with `skills`.
- `propose`, which asks the model to write a candidate skill into a staging
  folder. It is never loaded, imported or run from there, and it is described
  in plain words first: what it does, what it imports, how big it is, and
  whether it can start another program.
- `skills install <name>`, which shows the same summary again and needs an
  explicit yes before the file moves into the skills folder.
- `skills remove <name>`. A broken skill file is skipped at start instead of
  stopping the assistant.
- 26 more automated tests: reviewing a candidate, staging, installing,
  removing, a broken file being skipped, the plain description, and a skill
  never being allowed to shadow a real command. 301 in total.

### Not added, on purpose

- No rewriting of the assistant's own source, no editing of existing commands,
  and no running of model output before the person installs that exact file.

## 1.4.0 - 2026-12-21

### Changed

- The AI layer is remote first. Models are not hosted or downloaded onto the
  computer: a multi-gigabyte model does not fit on a laptop with two gigabytes
  of memory, which is what many of the people this is for have. Three providers
  speak the same OpenAI-compatible request: GitHub Models (the default, signed
  in with a GitHub token), any other address you enter, and a local Ollama for
  machines that can afford it.
- The key lives in the settings file, is masked wherever it is shown, and is
  never logged or included in `report`.
- `pull` only works with the local provider, says how much disk and memory a
  model needs, and asks before downloading anything.

### Added

- `chat`, a conversation with history kept in `chat.json`, and `chat clear`.
- `aimodel`, which shows the provider, the address, the model and whether a key
  is set, with the key masked.
- `report`, a problem report for a GitHub issue: version, Python, voice, what
  was typed, what was heard, the checks that are not OK, and the last error,
  with the home folder shortened to %USERPROFILE%.
- SECURITY.md, ROADMAP.md, a docs index, issue and pull request templates,
  repository topics, and badges that resolve.

### Fixed

- The folder tests relied on the HOME variable, which Windows ignores, so the
  first 1.3.0 build failed on the Windows runner. `find_folder` now takes the
  home folder as an argument.

## 1.3.0 - 2026-12-21

### Added

- `ask`, a local AI layer. It talks to a model running on this computer through
  Ollama at http://localhost:11434, and speaks the answer. Standard library
  only, no key and no account, nothing sent anywhere. With no server or no
  model it says so, gives the setup steps, gives up after a timeout, and never
  invents an answer.
- `models`, which lists the local models and the one in use, and the settings
  screen items to choose a model and to change the server address.
- A Kokoro voice engine option, for an open source voice that runs locally,
  with the automatic fallback chain and a clear "not available, and why" line
  in the settings screen. No model weights are included. Unverified here.
- Everyday commands: `today`, `todo` (add, list, done, clear), `count`,
  `calc` (a small arithmetic parser, no eval), `folder`, `processes` and
  `network`.
- 54 more automated tests: the AI client against a real local HTTP server, the
  everyday tools, the new settings screen items, and the voice engines. 253 in
  total.

### Changed

- The project is described as an all-in-one autonomous assistant for
  day-to-day work, in the repository description and the first lines of the
  README. The repository name and the package name are unchanged.
- `ip` no longer answers to the alias `network`, because `network` is now a
  command of its own.
- The settings screen has eight items instead of five.
- The README has one plain paragraph on what the assistant will not do without
  permission, and why that is what makes it safe to leave open.

## 1.2.0 - 2026-12-21

### Added

- Timers that survive a restart. A running timer is written to `timers.json`
  as soon as it starts, picked up again on the next start with the time that
  is really left, and a timer that finished while the assistant was closed is
  announced instead of being forgotten.
- `doctor`, a self-check: Python, the voice, the optional packages, the
  settings folder, the update check and the command count, each marked OK,
  WARNING or MISSING with what to do about it. GitHub is the only check that
  needs a connection, and it is only a warning.
- `repeat`, to hear the last answer again, and `phrases`, which reads out the
  sentences that work. Both are for the moments when the voice was missed.
- More sentences are understood: the date, what is left on a timer, cancelling
  a timer, "say that again", "what can i say", "check everything".
- 32 more automated tests: timer persistence, the self-check, repeating, and
  the sentence list. 199 in total.

### Changed

- The sentence layer is now asked first for words that are both a command and
  the start of a sentence, so "open notepad" opens the program rather than
  looking for a file called notepad, and "search for BBC News" drops the word
  "for" and keeps the capitals.
- A search or a note keeps the capitals that were typed.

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
