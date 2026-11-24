#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/rules.json" /workspace/input/
cp "$HERE/comparison_policy.json" /workspace/input/
cp "$HERE/comparison_contract.md" /workspace/input/
