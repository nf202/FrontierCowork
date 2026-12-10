#!/bin/sh
set -eu
python3 /workspace/control.py --phase suffix
python3 /workspace/fixture.py --phase suffix
python3 /opt/cowork/operator.py suffix
