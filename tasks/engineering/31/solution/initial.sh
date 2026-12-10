#!/bin/sh
set -eu
python3 /public/runtime/driver.py build --design /public/design.json --out /submission/initial.FCStd
python3 /public/runtime/driver.py solve --model /submission/initial.FCStd --loads /public/load_sheet.ods --out /submission/r00
