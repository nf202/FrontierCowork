#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
mkdir -p /workspace/input/quarters
cp "$HERE"/quarters/*.csv /workspace/input/quarters/
cp "$HERE/archive_policy.json" "$HERE/archive_acknowledgements.json" /workspace/input/
python3 "$HERE/archive_human.py"
