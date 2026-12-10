#!/bin/bash
set -euo pipefail
python3 /tests/verify.py --output /workspace/output --logs /logs/verifier
