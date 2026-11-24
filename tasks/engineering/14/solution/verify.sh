#!/bin/sh
set -eu
python3 -c 'import json;r=json.load(open("/workspace/.cowork-operator/response.json"))["result"];assert r["checkpoint_accepted"] and not r["goal"] and not r["issues"],r'
python3 /opt/cowork/operator.py verify
