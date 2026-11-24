#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/annual-phase.json" /workspace/input/
cp "$HERE/approved-scope-addendum.eml" "$HERE/unapproved-proposal.eml" /workspace/input/
python3 "$HERE/human_annual.py"
