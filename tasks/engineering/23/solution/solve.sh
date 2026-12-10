#!/bin/sh
set -eu
# Only the independently authored witness may populate reference/ at release.
test -f /solution/reference/rtl/capture_bridge.sv
cp /solution/reference/rtl/capture_bridge.sv /work/rtl/capture_bridge.sv
cp /solution/reference/host/decode_capture.py /work/host/decode_capture.py
cp /solution/reference/tests/regression.py /work/tests/regression.py
cp /solution/reference/release.md /work/release.md
