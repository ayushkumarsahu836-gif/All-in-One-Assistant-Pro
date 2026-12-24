# Third-party notices

This program is MIT licensed. It also carries one module from another project,
whose licence is kept here and travels inside every build.

## Freefall

- Project: https://github.com/walidboulanouar/freefall
- Licence: MIT
- Copyright (c) 2026 Freefall contributors
- Used here: `assistant/thirdparty/freefall_redact.py`, which is Freefall's
  `src/freefall/redact.py`, kept as it is. It removes keys, tokens and passwords
  from text, so a provider's error message can be shown without carrying a
  credential with it.
- Not used here: Freefall's accessibility-tree engine, its safety gate and its
  task recorder. This program drives the screen through Windows UI Automation,
  and its own plan runner is written here. The shape of that runner follows
  Freefall's design and is credited in the README.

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
