#!/bin/sh
# OR2 private reference: only the actually issued first amendment.
set -eu
python3 /workspace/.author-amend.py 1
python3 /opt/cowork/operator.py commit --arguments '{"project":"r1","ack":"ack1.json"}'
