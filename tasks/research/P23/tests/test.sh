#!/bin/bash
set -euo pipefail
mkdir -p /logs/verifier
/usr/bin/python3 /tests/check.py --input-dir /tests/input --output-dir /work/out --result /logs/verifier/result.json
