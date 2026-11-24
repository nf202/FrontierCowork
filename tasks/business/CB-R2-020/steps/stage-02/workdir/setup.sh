#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/spend.csv" /workspace/input/
cp "$HERE/active_rules.json" /workspace/input/
python3 "$HERE/human_patch.py"
cp "$HERE/scope_request.json" /workspace/input/
cp "$HERE/governance.json" /workspace/input/
cp "$HERE/decision_register.json" /workspace/input/
python3 "$HERE/scope_human_patch.py"
mkdir -p /workspace/input/months
cp "$HERE/review_scope.json" /workspace/input/
cp "$HERE"/months/*.csv /workspace/input/months/
