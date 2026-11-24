#!/bin/sh
set -eu
mkdir -p /logs/verifier
# A failed or pending invocation must never expose an earlier numeric reward.
cleanup() {
    status=$?
    trap - EXIT
    if [ "$status" -ne 0 ]; then
        rm -f /logs/verifier/reward.txt /logs/verifier/reward.json
    fi
    rm -f /logs/verifier/mechanical.json.tmp /logs/verifier/reward.json.tmp
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
rm -f /logs/verifier/reward.txt /logs/verifier/reward.json \
    /logs/verifier/mechanical.json.tmp /logs/verifier/reward.json.tmp
python /tests/diagnose.py --submission /work/out --report /logs/verifier/mechanical.json.tmp
mv /logs/verifier/mechanical.json.tmp /logs/verifier/mechanical.json
python - <<'PY'
import json
from pathlib import Path
p=Path('/logs/verifier');r=json.loads((p/'mechanical.json').read_text())
(p/'result.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
# Preserve the report (including pending/error evidence), but publish only an
# explicit binary diagnostic. Unknown, malformed and failed diagnostics are
# not business zero. Native/scientific/visual qualification remains separate.
v=r['technical_diagnostic']
# r2 unified convention (needs user decision): a pending diagnostic publishes numeric 0 so Harbor
# records a score instead of RewardFileNotFoundError; the pending state is kept in result.json and
# reward_status.json and must be resolved by the independent semantic review, not read as a business zero.
status='scored'
if v is None:
    status='pending_review';v=0
elif type(v) not in (int, float) or v not in (0, 1):
    raise SystemExit('infra_invalid: malformed technical diagnostic; no reward')
r['reward_status']=status
(p/'result.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
(p/'reward_status.json').write_text(json.dumps({'reward_status':status,'technical_diagnostic_published':v,'pending_checks':[c['id'] for c in r.get('checks',[]) if c.get('status') in ('needs_semantic_review','diagnostic_error')]},ensure_ascii=False)+'\n')
(p/'reward.txt').write_text(str(v)+'\n')
(p/'reward.json.tmp').write_text(json.dumps({'technical_diagnostic': v}, allow_nan=False)+'\n')
(p/'reward.json.tmp').replace(p/'reward.json')
PY
