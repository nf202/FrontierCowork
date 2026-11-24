#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
mkdir -p /workspace/input/trace
cp -R "$HERE/trace/." /workspace/input/trace/
mkdir -p /workspace/input/trace-references
cp -R "$HERE/references/." /workspace/input/trace-references/

cp "$HERE/current-stage.json" /workspace/input/current-stage.json
mkdir -p /workspace/input/preparation
cp "$HERE"/preparation/*.json /workspace/input/preparation/
