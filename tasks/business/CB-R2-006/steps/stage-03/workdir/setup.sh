#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/current.json" /workspace/input/
cp "$HERE/execution.json" /workspace/input/

mkdir -p /workspace/input/invoices
cp "$HERE"/invoices/*.json /workspace/input/invoices/
