#!/bin/sh
set -eu
SOLUTION_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
mkdir -p /workspace/output
cp "$SOLUTION_DIR/report.xlsx" /workspace/output/report.xlsx
