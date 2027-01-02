# 8.0: the ear and the corrector

What this version is for, what it does, what it measurably does not do, and how
each claim was checked. Written so that whoever picks this up needs nothing but
this repository.

## The complaint, in his words

He asked for an engine, not a rule list: one that corrects what he says across
languages, works offline as well as online, copes with a microphone whose Windows
enhancement and noise cancellation are switched off, and still reaches the right
command when his pronunciation of a command word is wrong.

## What 7.11.0 did, and why it failed

1. **Language was guessed per phrase.** `hearing.language_of` returned `None`
   always, so Whisper decided the language of every phrase from about two
   seconds of sound. When it decided Hindi it wrote everything in Devanagari,
   English command words included: "open NVDA" became वो पेन एन पी. The
   correction layer saw Devanagari and stepped aside, and nothing in the phrase
   named a command.
2. **Command words were matched by spelling.** `vocabulary.candidates` allowed
   one edit for a four to seven letter word and two for a longer one. kloj to
   close is three edits, vedar to weather is four, ple to play is two. All past
   the allowance, so none of them reached a command.
3. **The command grammar was English and verb-first.** A Hindi sentence puts the
   verb last, and nothing moved it.
4. **A dropped word cannot be recovered from text.** "सर्च करो weather" came back
   as "search": the object was gone, and no rule can put back a word that is not
   there.

## The four stages

### 1. The ear: `assistant/ear.py`

The sound is conditioned before any engine sees it. A direct-current offset and
the rumble below speech are removed as a shape on the spectrum, the steady noise
of the room is estimated from the quietest fifth of the phrase and subtracted,
and the level is brought up with a peak guard and a ceiling on the lift. The
same module reports the microphone's level in decibels and returns one plain
sentence when the input is clipping or too quiet, because Windows enhancement
being off usually means a much lower level than before.

Cost, measured on one CPU core: **about 0.1 s per phrase** (4.44 s to 4.55 s on
the same 1.8 s clip).

### 2. The listener: `assistant/hearing.py`

- **Hotwords.** His names and the command list are given to the decoder as words
  it is likely to hear, in addition to the sentence already passed as
  `initial_prompt`. This is the setting that keeps Excel from coming back as
  something else.
- **The voice gate is tried again rather than believed.** If the gate passes over
  a whole phrase, it is retried looser, and then not at all, before he is told
  his words could not be made out. Measured failure that motivated this: on a
  quiet, noisy phrase the gate returned an empty transcript in every
  configuration tried.
- **The second ear.** If the first reading contains no command word, the same
  audio is read again with the language forced the other way, and the second
  reading is used only if it is a command. It is the same sound, read twice;
  nothing is invented. `auto` by default: on for a command said at the
  microphone, off in live listening, because he notices the wait every time and
  a mis-hearing only now and then. Setting: `stt_second_ear`.
- **Dictation is untouched**: one pass, auto language, no second ear, no repair.

### 3. The corrector: `assistant/phonetics.py`

- Every word is reduced to the consonants that carry it: vowels and the glides
  h, w, y, v are dropped, and letters made in the same part of the mouth are
  folded together. kloj, klos and close come out the same; vedar and weather
  come out the same; poj and pause come out the same; mvd and NVDA come out the
  same.
- A command word is known in his own script before transliteration can mangle
  it: क्लोज़, क्लोज, प्ले, पॉज़, वेदर, खोलो, बंद, सेट, करो.
- Word order: the verb that carries the sentence moves to the front, and the करो
  after it is dropped. "तिमर सेट करो" and "timar set" are both "set timer".
- A bare program name opens the program, announced, and only when exactly one
  program matches.
- **Only a verb may move, and only a verb is matched by sound against the
  command list.** This is not decoration: without it, "remind me to call the bank
  tomorrow" was read as a command, because tomorrow reduces to the same marks as
  timer.

### 4. The resolver

`assistant/understanding.py` already existed and was never called: it asks the
model to name one command from the closed registry, with arguments, and refuses
anything not in the list. It stays the last resort and is unchanged in 8.0.

## The gap list, as it stands at this commit

Run against the real registry (113 commands) and a list of the programs he uses:

| said | read as |
| --- | --- |
| kloj / क्लोज़ करो | close |
| ple / प्ले करो | play |
| poj / पॉज़ करो | pause |
| vedar / वेदर | weather |
| फाइल एक्सप्लोरर, file eksaplorar | open File Explorer |
| नोट पैड खोलो | open Notepad |
| read note open | open Notepad |
| तिमर सेट करो, timar set | set timer |
| सर्च करो वेदर | search weather |
| open excel, open timres, open google crome | open Excel, open timers, open Google Chrome |
| वो पेन एन पी | unresolved, deliberately: that one is the second ear's job |

Ordinary sentences are untouched: "the door is open", "play the song", "remind me
to call the bank tomorrow" come back byte for byte.

## What the front-end does and does not buy

Measured on one core, int8, beam 5, a clean clip of "open NVDA" with fan noise
added at a low microphone level:

| signal to noise | the pipeline before 8.0 | with the ear conditioning |
| --- | --- | --- |
| 15 dB | Open NVDA | Open NVDA |
| 10 dB | Open MVD | Open NVDE |
| 6 dB | OpenMEDE | OpenMVD |

The honest reading: the conditioning helps a little; what turns MVD or NVDE into
NVDA is the corrector; and the biggest lever of all is not guessing the language
wrong, which is the second ear. A bundled model that made every phrase slower
would not have bought any of this.

## Cost, measured on one CPU core

| what | time |
| --- | --- |
| model load, small, cold | 5.6 s (prewarmed at start) |
| a 1.8 s phrase | 4.4 s |
| an 11 s phrase | 5.0 s |
| the ear conditioning | +0.1 s |
| the second ear | one more pass, on the failing path only |

Per-phrase cost is dominated by Whisper's fixed thirty-second window, not by how
long he talks. A four-core laptop should be roughly a third of these numbers;
that is an estimate, not a measurement, and the honest place to check it is his
machine.

Model sizes: tiny 75 MB, small 480 MB (default), medium about 1.5 GB, large-v3
turbo about 1.6 GB int8. Small stays the default.

## What left the machine, and what did not

Audio never leaves the machine. That is a rule, not a preference: the recogniser
runs here, and no path in this version uploads sound.

Phrase text leaves only when he has set a provider and a key, and only for a
phrase the rules could not settle.

GitHub Models, which the app came with as its default, was closed by GitHub on
30 July 2026. It is no longer used. There is no substitute default: if a provider
and key are set they are used; if not, the assistant works with what is on this
computer and says so once, in one sentence, the first time a model is asked for.

## Dependencies added

None. The ear and the corrector use the standard library and numpy, which
faster-whisper already brings.

## Tests

`python3 -m unittest discover -s tests -t .` — 1604 tests, all passing with the
speech engine absent, which is how CI runs the suite. `tools/audit.py`,
`tools/check_defects.py`, `tools/make_parity.py`, `tools/make_inventory.py` and
`tools/make_manifest.py` are clean.

Two defects found while building, both fixed:

- the clock tests wrote the year down as 2026 and went red on 1 January;
- the voice gate could swallow a whole phrase and have it reported as unheard.
