#!/bin/bash
set -euo pipefail
# r2-20261119: Harbor runs steps/<step>/workdir/setup.sh as the task agent user (research), not root.
# Root branch keeps the original trusted preparation; non-root branch only verifies the image state.
if [ "$(id -u)" = 0 ]; then
  mkdir -p /work/out /work/scratch /work/collected /work/inbox
  chown research:research /work/out /work/scratch
  chown root:root /work/collected
  exit 0
fi
for d in /work/out /work/scratch; do
  [ -d "$d" ] && [ ! -L "$d" ] && [ -w "$d" ] || { echo "P47 setup: $d missing or not writable" >&2; exit 1; }
done
for d in /work/collected /work/inbox; do
  [ -d "$d" ] && [ ! -L "$d" ] || { echo "P47 setup: $d missing" >&2; exit 1; }
done
[ -z "$(ls -A /work/collected)" ] || { echo "P47 setup: /work/collected must be empty before the draft" >&2; exit 1; }
[ ! -e /work/inbox/revision.json ] && [ ! -e /work/input/update ] || { echo "P47 setup: revision material present before the draft" >&2; exit 1; }
echo "P47 draft setup verified (non-root mode)"
