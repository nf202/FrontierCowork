#!/bin/bash
set -euo pipefail
mkdir -p /work/out
cp /solution/analysis.py /work/out/analysis.py
python3 /solution/analysis.py
