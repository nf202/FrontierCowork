#!/bin/bash
set -euo pipefail
# r2-20261119 dual-mode stage setup. Harbor runs step setup as agent.user
# (research); the original "test $(id -u) = 0" gate exited 1 before the agent ran.
# The future-material absence checks apply in both modes.
if [ "$(id -u)" = 0 ]; then
  chown root:root /work/collected
  chmod 755 /work/collected
else
  for d in /work/out /work/scratch /work/collected /work/inbox; do
    test -d "$d" && test ! -L "$d" || { echo "P43 setup: missing directory $d" >&2; exit 1; }
  done
  test -w /work/out && test -w /work/scratch || { echo 'P43 setup: /work/out and /work/scratch must be writable' >&2; exit 1; }
  test -z "$(ls -A /work/collected)" || { echo 'P43 setup: /work/collected must be empty before the draft' >&2; exit 1; }
fi
test ! -e /work/payload
test ! -e /work/input/update
test ! -e /work/inbox/revision.json
