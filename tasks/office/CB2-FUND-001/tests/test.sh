#!/bin/sh
set -eu
python3 /tests/verify.py --output /workspace/output --logs /logs/verifier
