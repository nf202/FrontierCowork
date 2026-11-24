#!/bin/bash
set -euo pipefail
exec /usr/bin/python3 "$(dirname "$0")/reference.py" --input-dir /work/input --output-dir /work/out --policy /work/input/update/policy.json --prior-dir /work/collected/draft
