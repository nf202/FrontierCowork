#!/bin/bash
set -euo pipefail
mkdir -p /workspace/output
python3 /solution/control.py "${CB_CONTROL:-reference}" /workspace/output
