#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/2011-09.csv" /workspace/input/
cp "$HERE/2011-10.csv" /workspace/input/
cp "$HERE/2011-11.csv" /workspace/input/
cp "$HERE/active_rules.json" /workspace/input/
