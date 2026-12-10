#!/bin/sh
# OR2 participant publication; final machine replay remains mandatory.
set -eu
python3 /workspace/.author-amend.py release
python3 /opt/cowork/operator.py finalize --arguments '{"memo":"release_memo.json"}'
