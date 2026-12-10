#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/policy.json" /workspace/input/
cp "$HERE/projection.json" /workspace/input/
cp "$HERE/source.csv" /workspace/input/
python3 "$HERE/human_patch.py"
cp "$HERE/decision_policy.json" /workspace/input/
