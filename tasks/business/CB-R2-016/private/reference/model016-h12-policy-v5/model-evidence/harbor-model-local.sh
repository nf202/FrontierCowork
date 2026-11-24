#!/bin/bash
set -euo pipefail
CACHE=/tmp/cb-r2-harbor-cache-20261029-fangzhouxiong
MEASUREMENT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
export PYTHONPATH="$MEASUREMENT_DIR/harness/harbor:$CACHE/harbor/src:$CACHE/harbor"
export LITELLM_LOCAL_MODEL_COST_MAP=True
exec "$CACHE/venv/bin/python" -m harbor.cli.main "$@"
