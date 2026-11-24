#!/bin/sh
set -eu
mkdir -p /tmp/author-root/workspace /workspace/output
cp -R /workspace/starter /tmp/author-root/workspace/starter
python3 /workspace/prepare.py --session-root /tmp/author-root --phase pnr
cp -R /tmp/author-root/workspace/output/. /workspace/output/
python3 /opt/cowork/operator.py run --arguments '{"stage":"pnr"}'
