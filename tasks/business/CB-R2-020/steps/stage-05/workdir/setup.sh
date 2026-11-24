#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/spend.csv" /workspace/input/
cp "$HERE/active_rules.json" /workspace/input/
cp "$HERE/scope_request.json" /workspace/input/
cp "$HERE/governance.json" /workspace/input/
cp "$HERE/decision_register.json" /workspace/input/
mkdir -p /workspace/input/months
cp "$HERE/review_scope.json" /workspace/input/
cp "$HERE/label_proposal.json" /workspace/input/
python3 "$HERE/proposal_patch.py"
