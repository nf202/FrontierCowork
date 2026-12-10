#!/bin/bash
set -euo pipefail
INP=/work/input
if [ -d /artifacts/work/input ]; then INP=/artifacts/work/input; fi
OUT=/work/out
if [ -d /artifacts/work/out ]; then OUT=/artifacts/work/out; fi
/usr/bin/python3 -B /tests/reward_adapter.py --input "$INP" --out "$OUT" --revision
