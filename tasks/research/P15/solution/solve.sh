#!/bin/bash
set -euo pipefail
python /solution/build_reference.py --input /work/input --out /work/out
/usr/bin/python3 /solution/native_office.py --input /work/out/bridge.xlsx --output /work/out/native/bridge.xlsx --evidence /work/out/native/evidence.json
cp /work/out/native/bridge.xlsx /work/out/bridge.xlsx
python /work/out/refresh.py --workbook /work/out/bridge.xlsx --output-dir /work/out
