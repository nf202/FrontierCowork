#!/bin/bash
set -euo pipefail
mkdir -p /work/out
cp /solution/{pipeline.py,refresh.py,office.py,README.md} /work/out/
/usr/bin/python3 /work/out/pipeline.py --input-dir /work/input --output-dir /work/out
