#!/usr/bin/env bash
# Put the assistant package inside the app before it is built.
#
# There is one copy of the code in this repository and it lives in assistant/.
# The app carries that same copy, taken at build time, so the phone can never
# drift from the desktop: a fix made for one is a fix for both. Gradle does the
# same thing on its own; this script is here so a build by hand matches.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$here/.." && pwd)"
target="$here/app/src/main/python/assistant"
rm -rf "$target"
mkdir -p "$target"
cp -a "$repo/assistant/." "$target/"
find "$target" -name '__pycache__' -type d -prune -exec rm -rf {} +
echo "The app now carries $(find "$target" -name '*.py' | wc -l) Python files from $repo/assistant"
