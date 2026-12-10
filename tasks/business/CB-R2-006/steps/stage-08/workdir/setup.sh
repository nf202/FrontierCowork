#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/lineage_policy.json" /workspace/input/
python3 "$HERE/human.py"

mkdir -p /workspace/input/invoices
cp "$HERE"/invoices/*.json /workspace/input/invoices/
