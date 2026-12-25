# Freefall

This program uses code and design from the Freefall project:

- Project: https://github.com/walidboulanouar/freefall
- Licence: MIT (the whole licence text is in LICENSE in this folder)
- Copyright: 2026 Freefall contributors

Two different things are recorded here, because they carry different weight: one
file is copied as it is, and four are written here after reading Freefall's, so
that whoever reads this knows exactly what came from where.

## Copied as it is

- Commit read: 88520b21c6afdb85ad616d3486ca6cf988a40eeb

`assistant/thirdparty/freefall_redact.py` is Freefall's `src/freefall/redact.py`,
kept as it is apart from a note at the top saying where it came from. It removes
API keys, bearer tokens, passwords inside URLs and other credential-shaped text
from a string, so that a provider's error message can be shown and logged
without carrying the key with it. This program uses it wherever a provider's own
answer is passed on.

## Written here, after reading Freefall's

- Commit read: 3e3ff81aa4eb66c88b6e5cfe7e66a194e7bd8209 (version 0.3.1)

These files are this program's own code, written against this program's own
commands, its own command loop and its own screen layer. Freefall's files are
named beside each one so the debt is visible rather than implied. No Freefall
file was copied into any of them, but several of the rules and lists are
Freefall's, and they are the part that matters:

- `assistant/gate.py`, from `src/freefall/safety/gate.py`. Allow, ask or deny
  before a command runs. The deny list (deleting, reformatting, stopping the
  computer, turning Defender off, clearing an event log, starting a second copy
  of the assistant) is Freefall's, cut down to the two commands here that can
  carry shell text. The rule that a control whose own name says Delete, Send or
  Pay asks first is Freefall's idea, and so is asking for a typed word rather
  than a yes. The words are extended with his own Hindi and Hinglish ones.
- `assistant/interrupt.py`, from `src/freefall/safety/killswitch.py`,
  `src/freefall/act/interrupt.py`, `src/freefall/act/interrupt_win.py` and
  `src/freefall/safety/acting.py`. Escape twice stops everything, real input
  pauses, and one assistant acts on the screen at a time. The kill-switch rule
  is Freefall's logic rewritten; the watching is done by polling the keys rather
  than by installing a hook, because this program does not need a hook and a
  hook that is never installed cannot be left behind.
- `assistant/perapp.py`, from `src/freefall/app_notes.py`. Instructions for one
  app only, capped, and unable to change the safety rules. The idea, the caps
  and the promise are Freefall's.
- The instant-command phrases in `assistant/voiceaccess.py`, from
  `src/freefall/instant.py`: "next tab", "zoom in", "go back", "a page at a
  time", and "a little more" meaning the same scroll again within fifteen
  seconds. The phrases are Freefall's; they are added to the Windows Voice
  Access words this program already understood rather than replacing them.

## Not used

Freefall's accessibility-tree client and engine, its planner loop, its task
recorder, its Live mode, its pointer lane (which needs a server the person runs
themselves), its Mac app and its Rust clients. This program drives the screen
through Windows UI Automation, which is its own code, and its own plan runner is
written here. The shape of that runner follows Freefall's design: a bounded list
of steps, a gate before the list runs, a report after each step, and a check for
a stop between steps. That design is credited in the README.

## Licence

MIT permits use, change and redistribution as long as the copyright notice and
the licence text travel with the code. Both are here, and the same notice is
compiled into every build, including the Android app.
