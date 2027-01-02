# Where things stand

Written at the end of the session that built 8.0.0, so that whoever picks this
up next needs nothing but this repository.

## Done and pushed

- **8.0.0** (branch `8.0.0-ears-and-meaning`, tag `v8.0.0`): the words are put
  right by sound rather than by spelling, and the sound is conditioned before
  the recogniser hears it. The design, the measurements and the honest limits
  are in `docs/DESIGN-8.0.md`; read that first.
- The pieces: `assistant/ear.py` (new), `assistant/phonetics.py` (new), and the
  wiring in `assistant/correction.py` and `assistant/hearing.py`. `assistant/
  ai.py` no longer uses GitHub Models, which GitHub closed on 30 July 2026.
- The `offline` command says, phrase by phrase and from what is installed here,
  what still works with the network unplugged.
- 1604 tests green, run the way CI runs them (speech engine absent):

      python3 -m unittest discover -s tests -t .

- `tools/make_parity.py`, `tools/make_inventory.py`, `tools/make_manifest.py`,
  `tools/audit.py` and `tools/check_defects.py` all clean at this commit.

## How the correction is wired now

`hearing.hear` reads the phrase, then hands it to `correction.correct`, which is
the only place words are put right:

1. names by spelling (`vocabulary.repair`), then command words by spelling;
2. if that leaves the phrase without a command, `phonetics.resolve` reads it by
   sound and by word order;
3. the model, only for what the rules could not settle, and only inside the
   closed list.

`phonetics.resolve` runs in two shapes only: no command word in the phrase yet,
or a verb sitting behind the words it acts on. A phrase that already reads as a
command is never touched. Only a verb may move to the front, and only a verb is
matched by sound against the command list; both rules exist because without them
an ordinary sentence was read as a command.

Dictation never reaches any of this: `dictation.capture` calls `hearing.hear`
with `names=False`, and the correction layer has nothing to say about his text.

## The second ear

`hearing.hear` re-reads the same audio with the language forced the other way
when the first reading contains no command word, and keeps the second reading
only if it is a command. `auto` by default: on at the microphone, off in live
listening. Setting: `stt_second_ear`. Off entirely when the caller passes
`quick=True`.

## Known gaps

- **The two real-recogniser phrases are not reproduced end to end here.** वो पेन
  एन पी and ओपन यूनिक गोय came from his machine and his voice. The corrector is
  tested against those transcripts as text; the audio half needs recordings from
  him, which he was asked for and has not sent. Until then the claim is: the
  text is handled, and the second ear is the mechanism that is meant to recover
  the audio.
- **The token cannot push a change to `.github/workflows/`** (it lacks the
  `workflow` scope), so the two Linux `.deb` files are attached to the release by
  hand from the run's artifacts, with the token. If a release is missing them,
  that is why.
- **The per-phrase timings are from one CPU core**, not from his laptop. The
  four-core estimate in the design is an estimate.

## Next

The order agreed with him, in writing, three releases and not one:

1. **8.0** — this one. The ear and the corrector.
2. **8.1** — the YouTube slice: one task end to end. Open the search, wait for
   the page by its title, read the controls, say what it found, click, then
   confirm from the screen that it is playing and say so only if it is. A step
   is done when the screen says so, not when a command returned ok. On macOS and
   Linux the screen steps must say plainly that they need Windows.
3. **8.2** — the plugin layer: local plugin files first (one JSON file declares
   tools built only from commands the app already has, so every guard still
   holds), then an MCP client (spec revision 2026-07-28; `mcp` v2.4.1 needs
   Python 3.11+, so it is an optional install, never in the installer).

Nothing is half-built. The next real step is the slice in 8.1.
