#!/bin/sh
set -eu
sh /solution/prepare.sh
cp -R /solution/inputs/. /workspace/output/
chmod -R u+rwX /workspace/output
for stage in r0 path0 export0 checkpoint r1 path1 export1 manifest; do sh /solution/$stage.sh; done
