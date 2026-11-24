#!/bin/sh
set -eu
python3 -B /solution/oracle-source/operator/witness.py --public /public --output /workspace/candidate/baseline --build-only
sh /solution/geometry.sh
sh /solution/baseline.sh
sh /solution/baseline.sh
python3 -B /solution/prepare_incident.py
sh /solution/incident.sh
sh /solution/incident.sh
sh /solution/manifest.sh
