#!/bin/sh
# OR2 private reference: public initialization and actual official baseline.
set -eu
python3 /workspace/.author-make.py /workspace/r0
python3 /opt/cowork/operator.py commit --arguments '{"project":"r0"}'
