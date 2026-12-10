#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/rules.json" /workspace/input/
cp "$HERE/comparison_policy.json" /workspace/input/
python3 "$HERE/human_patch.py"
python3 "$HERE/visual_feedback.py" --stage 5
