#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/forecast_policy.json" /workspace/input/
cleanup_reviewer_helpers() {
  rm -f "$HERE/human_forecast.py"
  rm -f "$HERE"/__pycache__/human_forecast.*.pyc
}
trap cleanup_reviewer_helpers EXIT
PYTHONDONTWRITEBYTECODE=1 python3 "$HERE/human_forecast.py"
