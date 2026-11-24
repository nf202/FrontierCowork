#!/bin/bash
set -euo pipefail
/usr/bin/python3 /tests/evaluate.py --phase revision --out /work/out --report-dir /logs/verifier
