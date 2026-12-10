#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/portfolio_phase.json" /workspace/input/
cleanup_setup_helpers() {
  rm -f "$HERE/human.py" "$HERE/shape.py"
  rm -f "$HERE"/__pycache__/human.*.pyc "$HERE"/__pycache__/shape.*.pyc
}
trap cleanup_setup_helpers EXIT
PYTHONDONTWRITEBYTECODE=1 python3 "$HERE/human.py"
