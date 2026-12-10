#!/bin/bash
set -euo pipefail
python /tests/verify.py --output /workspace/output --logs /logs/verifier
