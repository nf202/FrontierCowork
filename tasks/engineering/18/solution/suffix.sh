#!/bin/sh
set -eu
/usr/bin/python3 /public/tools/run.py replay --design /workspace/output/design.json --out /workspace/output/run
