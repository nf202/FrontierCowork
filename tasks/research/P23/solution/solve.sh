#!/bin/bash
set -euo pipefail
mkdir -p /work/out
/usr/bin/python3 /solution/reference.py --input-dir /work/input --output-dir /work/out
