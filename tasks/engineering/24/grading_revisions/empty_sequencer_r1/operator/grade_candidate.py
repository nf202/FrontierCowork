"""Hash-pinned private overlay grading; never exposes private tests to a solver."""
import argparse
import hashlib
import json
import pathlib
import re
import sys
from grader_process import run_grader

REVISION=pathlib.Path(__file__).resolve().parents[1]
ROOT=REVISION.parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):return json.loads(path.read_text())
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
p=argparse.ArgumentParser()
p.add_argument('--session',required=True)
p.add_argument('--owner',required=True)
p.add_argument('--cid',required=True)
p.add_argument('--evidence',required=True)
p.add_argument('--mode',choices=['full','same-seal-scenes'],default='full')
a=p.parse_args()
if not re.fullmatch(r'[a-zA-Z0-9_-]{6,80}',a.session) or not re.fullmatch(r'[a-zA-Z0-9_/-]{3,120}',a.owner) or not re.fullmatch(r'[a-f0-9]{64}',a.cid):raise SystemExit('invalid exact identity')
manifest=load(REVISION/'REVISION.json')
for relative,digest in manifest['revision_files'].items():
    if sha(REVISION/relative)!=digest:raise SystemExit('grading revision changed: '+relative)
for item in manifest['unchanged_sources']:
    path=ROOT/item['task_relative_path']
    if sha(path)!=item['sha256']:raise SystemExit('historical source changed: '+str(path))
record_path=ROOT/'runtime/sessions'/a.session/'session.json'
r=load(record_path)
if r['session']!=a.session or r['owner']!=a.owner or r['cid']!=a.cid or r['status'] not in ['sealed','graded','cleaned']:
    raise SystemExit('exact sealed session identity/status mismatch')
candidate=pathlib.Path(r['sealed']).resolve()
if candidate!=record_path.parent/'sealed/submission':raise SystemExit('unexpected sealed path')
receipt_path=candidate.parent/'receipt.json'
receipt=load(receipt_path)
actual=[]
for f in sorted(candidate.rglob('*')):
    if f.is_symlink():raise SystemExit('sealed symlink')
    if f.is_file():actual.append({'path':str(f.relative_to(candidate)),'sha256':sha(f),'bytes':f.stat().st_size})
if actual!=receipt['files'] or receipt['cid']!=a.cid:raise SystemExit('sealed bytes/CID changed')
evidence=pathlib.Path(a.evidence).resolve()
evidence.mkdir(parents=True,exist_ok=True)
if any(evidence.iterdir()):raise SystemExit('fresh evidence directory required')
if a.mode=='same-seal-scenes':
    if sha(receipt_path)!=manifest['original_seal']['sha256']:raise SystemExit('scene reassessment requires the original seal')
    command=('python3','/tests/scene_reassessment.py')
else:command=('sh','/tests/test.sh')
lifecycle=run_grader(manifest['verifier_image'],candidate,evidence,a.session,a.owner,
                     timeout=600,command=command,test_overlay=REVISION/'tests')
if lifecycle['status']!='completed' or not lifecycle['reaped'] or lifecycle.get('exit_code')!=0 or lifecycle.get('stopped_state',{}).get('OOMKilled') or not (evidence/'result.json').is_file():
    save(evidence/'result.json',{'task':'replacement-display24-source30','evaluation_status':'infrastructure_error',
         'strict_pass':None,'scientific_outcome':None,'error':'versioned grader supervision failed',
         'grading_revision':'empty_sequencer_r1'})
    (evidence/'reward.txt').write_text('0.0\n')
save(evidence/'grading_binding.json',{'grading_revision':'empty_sequencer_r1',
     'revision_manifest_sha256':sha(REVISION/'REVISION.json'),'mode':a.mode,
     'session':a.session,'owner':a.owner,'original_cid':a.cid,'candidate':str(candidate),
     'seal_sha256':sha(receipt_path),'verifier_image':manifest['verifier_image'],
     'private_tests_mount':str(REVISION/'tests'),'candidate_changed':False})
print((evidence/'result.json').read_text())
if load(evidence/'result.json')['evaluation_status']=='infrastructure_error':sys.exit(2)
