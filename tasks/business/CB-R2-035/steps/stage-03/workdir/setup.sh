#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/balances.csv" /workspace/input/
cp "$HERE/flows.csv" /workspace/input/
cp "$HERE/active_rules.json" /workspace/input/
python3 "$HERE/human_patch.py"

cp -R "$HERE/materials/." /workspace/input/
