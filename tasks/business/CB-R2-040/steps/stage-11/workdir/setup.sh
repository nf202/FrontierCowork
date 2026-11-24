#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/contingency_phase.json" /workspace/input/
cp "$HERE/contingency.json" /workspace/input/
