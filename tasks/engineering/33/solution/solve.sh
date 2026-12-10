#!/bin/sh
set -eu
cp /solution/reference/thermal_release.py /solution/reference/test_regressions.py /workspace/
cd /workspace
python3 -m unittest -v test_regressions.py
python3 thermal_release.py --case inputs/july.json --output delivery/draft
python3 -I /solution/request_checkpoint.py
python3 /opt/cowork/operator.py review_checkpoint
python3 thermal_release.py --case inputs/july-reviewed.json --output delivery/final
cp /solution/reference/RELEASE.md delivery/RELEASE.md
printf '{"argv":["python3","-m","unittest","-v","test_regressions.py"]}' > delivery/regressions.json
