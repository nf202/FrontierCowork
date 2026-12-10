#!/bin/sh
set -eu
cp -R /workspace/output/. /tmp/author-root/workspace/output/
python3 /workspace/prepare.py --session-root /tmp/author-root --phase suffix
cp -R /tmp/author-root/workspace/output/. /workspace/output/
python3 /opt/cowork/operator.py run --arguments '{"stage":"spice"}'
