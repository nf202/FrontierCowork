#!/bin/sh
set -eu
python3 /workspace/control.py --phase baseline
python3 /workspace/fixture.py --phase baseline
python3 /opt/cowork/operator.py baseline
