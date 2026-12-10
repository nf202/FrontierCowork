#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/history_finance.json" /workspace/input/
mkdir -p /workspace/input/history-quarters
cp "$HERE"/history-quarters/*.csv /workspace/input/history-quarters/
cp "$HERE/history_rates.xlsx" /workspace/input/
