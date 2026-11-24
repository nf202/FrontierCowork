#!/bin/sh
# OR2 private reference: preserve r1 and apply the actual superseding directive.
set -eu
python3 /workspace/.author-amend.py 2
python3 /opt/cowork/operator.py commit --arguments '{"project":"r2","ack":"ack2.json"}'
