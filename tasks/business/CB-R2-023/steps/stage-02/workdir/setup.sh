#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/policy.json" /workspace/input/policy.json
mkdir -p /workspace/input/publications
cp "$HERE"/publications/*.json /workspace/input/publications/
python3 "$HERE/human_patch.py"
python3 /workspace/known_scenario.py --stage 2
