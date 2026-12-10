#!/usr/bin/env python3
"""Host-side custody diagnostic; never trusts solver-authored provenance alone."""
import argparse,json,hashlib
from pathlib import Path

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('--draft-out',type=Path,required=True,help='controller-owned first-stage artifact out directory');ap.add_argument('--final-work',type=Path,required=True,help='controller-owned final-stage work artifact directory');ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
checks=[]
def check(k,ok,detail):checks.append({'id':k,'pass':bool(ok),'detail':detail})
try:
 rec=json.loads((a.final_work/'collected/receipt.json').read_text());check('event_identity',rec['event_id']=='P47-scope-v2',rec.get('event_id'))
 initial={str(p.relative_to(a.draft_out)):sha(p) for p in a.draft_out.rglob('*') if p.is_file()};check('actual_host_draft_vs_receipt',initial==rec['draft_sha256'],{'host_files':len(initial),'receipt_files':len(rec['draft_sha256'])})
 check('archive_vs_host',all(sha(a.final_work/'collected/draft'/n)==h for n,h in initial.items()),'compare every collected original byte')
 payload=Path(__file__).resolve().parents[1]/'steps/revision/workdir/payload'
 check('payload_vs_frozen_source',all(sha(payload/n)==h for n,h in rec['payload_sha256'].items()) and set(rec['payload_sha256'])=={'policy.json','revision.json'},'only frozen policy and local event')
 check('delivered_policy',sha(a.final_work/'input/update/policy.json')==sha(payload/'policy.json'),'actual delivered bytes')
 check('delivered_notification',sha(a.final_work/'inbox/revision.json')==sha(payload/'revision.json'),'actual delivered bytes')
except Exception as e:check('custody_inputs',False,type(e).__name__)
result={'status':'custody_diagnostic_only','checks':checks,'technical_diagnostic':int(bool(checks) and all(c['pass'] for c in checks)),'strict_pass':None,'still_required':['independent proof that supplied paths are controller-owned actual artifacts','initial future/solution/test isolation and scoped UID','trusted setup timing after actual draft collection; separate verifier identities and COPY mode','whole-episode complete raw tool logs, cumulative 5400 seconds and 600 actions; missing telemetry invalid','independent business review for both stages and controlled replay renders','formal freeze, Harbor reference and authorized Sol scheduling by lead']}
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(json.dumps({'technical_diagnostic':result['technical_diagnostic'],'strict_pass':None}))
