#!/bin/sh
set -eu
cp /solution/make_witness.py /workspace/.author-make.py
cp /solution/amend.py /workspace/.author-amend.py
sh /solution/baseline.sh
sh /solution/advance.sh
sh /solution/r1.sh
sh /solution/advance.sh
sh /solution/advance.sh
sh /solution/advance.sh
sh /solution/r2.sh
sh /solution/release.sh
