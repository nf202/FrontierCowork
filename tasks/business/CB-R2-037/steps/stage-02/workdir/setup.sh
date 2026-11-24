#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/delivery.csv" /workspace/input/deliveries/receipt-02.csv
python3 "$HERE/human_patch.py"

cp "$HERE/current-stage.json" /workspace/input/current-stage.json
