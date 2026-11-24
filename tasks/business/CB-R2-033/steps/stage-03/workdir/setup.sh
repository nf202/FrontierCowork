#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
rm -rf /workspace/input/incoming
mkdir -p /workspace/input/incoming
for NAME in balances.csv flows.csv cumulative.csv; do
  if [ -f "$HERE/delivery_$NAME" ]; then cp "$HERE/delivery_$NAME" "/workspace/input/incoming/$NAME"; rm "$HERE/delivery_$NAME"; fi
done
cp "$HERE/release_rules.json" "$HERE/delivery.json" "$HERE/human_event.json" /workspace/input/
python3 "$HERE/human_event.py"
