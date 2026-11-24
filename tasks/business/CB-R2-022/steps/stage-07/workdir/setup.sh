#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/annual-phase.json" /workspace/input/
cp -r "$HERE/annual-sources" /workspace/input/
cp "$HERE/annual_review.xlsx" "$HERE/annual-contract.md" /workspace/input/
