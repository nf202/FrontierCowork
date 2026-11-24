#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/selection_source.csv" /workspace/input/
cp "$HERE/current.json" /workspace/input/
cp "$HERE/execution.json" /workspace/input/
python3 "$HERE/human_patch.py"
