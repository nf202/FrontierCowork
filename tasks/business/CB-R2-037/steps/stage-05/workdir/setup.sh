#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
mkdir -p /workspace/input/trace
cp -R "$HERE/trace/." /workspace/input/trace/
python3 "$HERE/human_patch.py"

cp "$HERE/current-stage.json" /workspace/input/current-stage.json
mkdir -p /workspace/input/preparation
cp "$HERE"/preparation/*.json /workspace/input/preparation/
