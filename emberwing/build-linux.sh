#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export MOZCONFIG="$PWD/emberwing/linux.mozconfig"
if [[ $(uname -s) != Linux || ! -x ./mach ]]; then
  echo "Run this script in a full Emberwing checkout on Linux." >&2
  exit 1
fi
if [[ ${1:-} == --bootstrap ]]; then
  ./mach bootstrap --application-choice browser
fi
nice -n 15 ./mach build -j1
bin="$PWD/obj-emberwing/dist/bin/emberwing"
test -x "$bin"
"$bin" --version | grep -F Emberwing
printf 'Launch with a fresh test profile using\n'
printf '  %q -no-remote -profile "$(mktemp -d)" %q\n' "$bin" "$PWD/emberwing/long-page.html"
