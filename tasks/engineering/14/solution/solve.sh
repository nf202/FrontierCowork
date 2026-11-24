#!/bin/sh
set -eu
python3 /opt/cowork/operator.py reference_control --arguments "{\"token\":\"$(cat /solution/oracle-token)\"}"
python3 /opt/cowork/operator.py checkpoint
python3 /opt/cowork/operator.py reference_control --arguments "{\"token\":\"$(cat /solution/oracle-token)\"}"
