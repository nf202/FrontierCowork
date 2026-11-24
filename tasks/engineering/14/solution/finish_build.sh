#!/bin/sh
set -eu
python3 -c 'import json;r=json.load(open("/workspace/.cowork-operator/response.json"))["result"];assert r["checkpoint_accepted"] and not r["goal"] and not r["issues"],r'
test -s /workspace/output/release_manifest.json
test -s /workspace/output/inspection.mkv
# The separate final grader now performs the complete independent native final.
