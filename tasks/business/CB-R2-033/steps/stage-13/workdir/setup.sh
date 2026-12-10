#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/risk_policy.json" /workspace/input/
cp "$HERE/commitments.csv" /workspace/input/
cleanup_reviewer_helpers() {
  rm -f "$HERE/human_risk.py" "$HERE/risk_reference.py" "$HERE/risk_delivery.py"
  rm -f "$HERE"/__pycache__/human_risk.*.pyc "$HERE"/__pycache__/risk_reference.*.pyc "$HERE"/__pycache__/risk_delivery.*.pyc
}
trap cleanup_reviewer_helpers EXIT
PYTHONDONTWRITEBYTECODE=1 python3 "$HERE/human_risk.py"
