#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -f /etc/fedora-release || "$EUID" -eq 0 ]]; then
  echo "Run in a regular Fedora desktop session." >&2
  exit 1
fi
command -v firefox >/dev/null || { echo "Install Fedora Firefox first." >&2; exit 1; }
systemd-run --user --scope --quiet true
test -r /sys/fs/cgroup/memory.stat
bash emberwing/build-linux.sh --bootstrap
python3 emberwing/live_fedora.py "$@"
