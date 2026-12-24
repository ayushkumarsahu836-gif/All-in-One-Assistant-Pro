# Freefall

This program uses one module from the Freefall project:

- Project: https://github.com/walidboulanouar/freefall
- Commit read: 88520b21c6afdb85ad616d3486ca6cf988a40eeb
- Licence: MIT (the whole licence text is in LICENSE in this folder)
- Copyright: 2026 Freefall contributors

## What was taken

`assistant/thirdparty/freefall_redact.py` is Freefall's `src/freefall/redact.py`,
kept as it is apart from a note at the top saying where it came from. It removes
API keys, bearer tokens, passwords inside URLs and other credential-shaped text
from a string, so that a provider's error message can be shown and logged
without carrying the key with it. This program uses it wherever a provider's own
answer is passed on.

Nothing else from Freefall is copied. In particular its accessibility-tree
engine, its safety gate and its task recorder are not used here: this program
drives the screen through Windows UI Automation, which is its own code, and its
own plan runner is written here.

## What was learned from it, without copying

The shape of the plan runner in `assistant/planner.py` follows Freefall's
design: a bounded list of steps, a gate before the list runs, a report after
each step, and a check for a stop between steps. That design is credited in the
README. No code from Freefall's planner, gate or recorder is in this program.

## Licence

MIT permits use, change and redistribution as long as the copyright notice and
the licence text travel with the code. Both are here.
