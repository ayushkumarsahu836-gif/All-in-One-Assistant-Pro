# Where things stand

Written at the end of the session that built 7.11.0, so that whoever picks this
up next needs nothing but this repository.

## Done and pushed

- **7.11.0** (commit `76135da`, tag `v7.11.0`): a model sits behind the
  correction layer, for the words the rules cannot settle. Everything it touches
  is in `assistant/correction.py`; the call site is `assistant/hearing.py` (one
  argument, `use_model=True`, on the command path only, never in dictation).
- The correction layer itself (7.10.0) is unchanged and keeps working: names
  first, then command words, one candidate applied and announced, two candidates
  read back and asked about, dictation never edited.
- 1604 tests green, run the way CI runs them (speech engine absent):

      python3 -m unittest discover -s tests -t .

  A local copy that also blocks `faster_whisper`, `sounddevice` and `sherpa_onnx`
  reproduces CI exactly, because CI installs the engine *after* the tests.
- `tools/make_parity.py`, `tools/make_inventory.py`, `tools/make_manifest.py`,
  `tools/audit.py` and `tools/check_defects.py` all clean at this commit.
- The release for 7.10.0 has all nine files. 7.11.0's release is created by the
  tag build; if a Linux file is missing from it, see "Known gap" below.

## How the model step works

`correction.ask_the_model(text, options, config)` asks one closed question: what
the speaker said, and the list of names the app already has. The answer is
accepted only if it is one of those options, so a model cannot invent a command
and is never asked to write one. It is asked in exactly two cases:

1. a word the rules found two or more candidates for (`result.uncertain`);
2. "open" (or launch/start/run/khol/chalu) followed by a target the app has no
   name for - `unknown_target()`. Sentences are excluded there by length, by the
   determiner guard ("open the door") and by the all-command-words guard.

Not asked at all when: no model is set up (`model_available`), the model is
resting after a failure (`_MODEL_OFF_UNTIL`, ten minutes), or the route is shut
(`_route_is_open`, a 0.25 s TCP look that only happens until a call has worked
once, `_MODEL_TRUSTED`).

The line he hears is `Correction.spoken_announcement()`: the same correction is
not said twice inside `REPEAT_SECONDS` (20), so a repeated command does not stack
lines. `announcement()` stays pure and is what the window and the answers pane
show.

Measured on this machine, 11 real phrases:

| what | time |
| --- | --- |
| rules only | about 1 ms per phrase |
| model answering "none" | no measurable extra |
| model answering (fake 300 ms round trip) | +300 ms, i.e. the network only |
| offline, network blackholed | 0.25 s on the first phrase, 1.5 ms after |
| no key / no model configured | 1.4 ms per phrase |

## Known gap

The token in use cannot push a change to `.github/workflows/` (it lacks the
`workflow` scope), so the Linux `.deb` files are uploaded to the release by hand
from the workflow's artifacts, with the token. If a release is missing its two
`.deb` files, that is why: download the `linux-x64-deb` and `linux-arm64-deb`
artifacts of the run and POST them to
`https://uploads.github.com/repos/ayushkumarsahu836-gif/All-in-One-Assistant-Pro/releases/<release-id>/assets?name=<file>`.

## Next

- Watch the tag build for `v7.11.0`, download every asset and check its first
  bytes (`MZ` Windows, Mach-O macOS, `ELF` Linux, `!<` for a `.deb`), then send
  the release link and the per-file links on.
- Nothing is half-built. The next real step, when it is asked for, is driving a
  program from inside it (the Jarvis part), which is a version of its own.
