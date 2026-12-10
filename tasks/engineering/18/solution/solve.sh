#!/bin/sh
set -eu
sh /solution/prepare.sh
sh /solution/baseline.sh
sh /solution/issue.sh
sh /solution/suffix.sh
