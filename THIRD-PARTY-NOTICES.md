# Third-party notices

This program is MIT licensed. It also carries code from another project, whose
licence is kept here and travels inside every build.

## Freefall

- Project: https://github.com/walidboulanouar/freefall
- Licence: MIT
- Copyright (c) 2026 Freefall contributors
- Copied as it is: `assistant/thirdparty/freefall_redact.py`, which is
  Freefall's `src/freefall/redact.py`, kept as it is (commit 88520b21). It
  removes keys, tokens and passwords from text, so a provider's error message
  can be shown without carrying a credential with it.
- Written here after reading Freefall's (commit 3e3ff81): `assistant/gate.py`,
  which refuses dangerous commands and asks before a click on Delete, Send, Pay
  or Sign in (from Freefall's `safety/gate.py`); `assistant/interrupt.py`,
  which stops on Escape twice, pauses on real input and keeps one assistant
  acting at a time (from `safety/killswitch.py`, `act/interrupt.py` and
  `safety/acting.py`); `assistant/perapp.py`, notes for one app only (from
  `app_notes.py`); and the instant phrases in `assistant/voiceaccess.py` (from
  `instant.py`). The rules and the word lists are Freefall's; the code is this
  program's, written for its own commands.
- Not used here: Freefall's accessibility-tree engine, its planner loop, its
  task recorder, its Live mode and its pointer lane. This program drives the
  screen through Windows UI Automation, and its own plan runner is written here.
  The shape of that runner follows Freefall's design and is credited in the
  README.
- The full list, file by file, is in `third_party/freefall/NOTICE.md`.

### MIT licence

Copyright (c) 2026 Freefall contributors

Permission is hereby granted, free of charge, to any person obtaining a copy of
this software and associated documentation files (the "Software"), to deal in
the Software without restriction, including without limitation the rights to
use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
the Software, and to permit persons to whom the Software is furnished to do so,
subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS
FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER
IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
