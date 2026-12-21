#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -e /etc/fedora-release || "$EUID" -eq 0 ]]; then
  echo "Run as a normal user in a Fedora desktop session." >&2
  exit 1
fi
command -v firefox >/dev/null || { echo "Install Fedora Firefox first." >&2; exit 1; }
systemd-run --user --scope --quiet true
test -r /sys/fs/cgroup/memory.stat
venv="${XDG_CACHE_HOME:-$HOME/.cache}/emberwing/alpha003-venv"
if [[ ! -x "$venv/bin/python" ]]; then
  python3 -m venv "$venv"
fi
if ! "$venv/bin/python" -c 'import selenium' 2>/dev/null; then
  "$venv/bin/python" -m pip install 'selenium>=4.20,<5'
fi
bash emberwing/build-linux.sh --bootstrap
"$venv/bin/python" emberwing/benchmark.py "$@"
