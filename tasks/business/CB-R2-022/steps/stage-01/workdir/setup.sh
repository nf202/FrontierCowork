#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/spend.csv" /workspace/input/
cp "$HERE/active_rules.json" /workspace/input/

cp "$HERE/review-card.png" /workspace/input/
cp "$HERE/focus_round.json" /workspace/input/
