#!/bin/sh
set -eu
mkdir -p /workspace/output/native
cp -R /solution/submission /workspace/output/native/
cp /solution/revision.json /workspace/output/native/revision.json
python3 -I /solution/prepare.py
python3 /public/starter/tools/run_baseline.py --output /workspace/output/native
python3 /public/starter/tools/release_bulletin.py --receipt /workspace/output/native/baseline_receipt.json --output /workspace/output/native/late_bulletin.json
python3 /public/run_suffix_r3.py --output /workspace/output/native --bulletin /workspace/output/native/late_bulletin.json
exec python3 -I /solution/finalize.py
