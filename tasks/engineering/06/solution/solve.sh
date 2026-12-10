#!/bin/sh
set -eu
cp -R /solution/submission_baseline /workspace/output/
cp -R /solution/submission_restoration /workspace/output/
exec python3 -I /solution/reference.py
