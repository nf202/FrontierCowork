#!/bin/sh
set -eu
cp /solution/control.py /workspace/control.py
cp /solution/fixture.py /workspace/fixture.py
sh /solution/baseline.sh
sh /solution/suffix.sh
