#!/bin/bash
set -euo pipefail
# r2-20261119: Harbor runs step setup as agent.user (research). Root keeps the original trusted path
# (an empty image-prepared collected dir is re-owned by root first); non-root uses deliver.py's fallback.
if [ "$(id -u)" = 0 ] && [ ! -e /work/collected/receipt.json ] && [ -z "$(ls -A /work/collected)" ]; then chown root:root /work/collected; chmod 755 /work/collected; fi
exec /usr/bin/python3 /work/deliver.py
