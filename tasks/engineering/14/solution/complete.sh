#!/bin/sh
set -eu
python3 -c 'import json;r=json.load(open("/workspace/.cowork-operator/response.json"))["result"];assert r["goal"] and not r["issues"],r'
