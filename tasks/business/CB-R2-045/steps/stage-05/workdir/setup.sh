#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/regional_policy.json" "$HERE/delegations.json" "$HERE/revocations.json" "$HERE/holds.json" /workspace/input/
mkdir -p /workspace/input/attestations
cp "$HERE"/attestations/*.csv /workspace/input/attestations/
python3 "$HERE/human_patch.py"
