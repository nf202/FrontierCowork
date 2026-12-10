#!/bin/bash
set -euo pipefail
# r2-20261119 dual-mode stage setup: root = original trusted controller (collected
# restored to root:root first); non-root (Harbor default) = deliver.py fallback that
# records producer=harbor_step_setup_nonroot and verifies the host-uploaded event files.
if [ "$(id -u)" = 0 ]; then
  chown root:root /work/collected
  chmod 755 /work/collected
fi
/usr/bin/python3 /work/deliver.py
