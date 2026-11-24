from pathlib import Path
import json,hashlib,tempfile,subprocess,sys
R=Path.cwd();N=R/'docs/research/20261101-real50-standard-v2';O=N/'retail006/independent-review-v2';A=R/'bench/business-real50-v2/construction/candidates/standard-v2-invoice006-v1/CB-R2-006';B=R/'bench/business-real50-v2/construction/candidates/standard-v2-invoice006-v2/CB-R2-006';h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();checks=[]
def ck(n,v):checks.append({'name':n,'passed':bool(v)})
a={str(p.relative_to(A)):h(p) for p in A.rglob('*') if p.is_file() and '__pycache__' not in p.parts};b={str(p.relative_to(B)):h(p) for p in B.rglob('*') if p.is_file() and '__pycache__' not in p.parts};same={k:v for k,v in a.items() if b.get(k)==v};changed=[k for k in a.keys()&b.keys() if a[k]!=b[k]];added=sorted(b.keys()-a.keys());removed=sorted(a.keys()-b.keys());ck('no-files-removed',not removed)
for rel,sha in same.items():ck('unchanged:'+rel,h(B/rel)==sha)
for rel in changed:ck('only-public-metadata:'+rel,Path(rel).name in ['instruction.md','stage_instruction.md','prompt.md','task.json','release_manifest.json','context_map.md'])
for stage in range(1,11):
 root=f'steps/stage-{stage:02}'
 for folder in ['solution','tests']:
  for p in (A/root/folder).rglob('*'):
   if p.is_file() and '__pycache__' not in p.parts:ck('exact-executable:'+str(stage)+':'+str(p.relative_to(A/root)),h(p)==h(B/p.relative_to(A)))
 ck('exact-stage-setup:'+str(stage),h(A/root/'workdir/setup.sh')==h(B/root/'workdir/setup.sh'))
rights=B/'provenance/invoice-source-review';mapping=json.loads((rights/'rights-evidence-map.json').read_text());original=json.loads((rights/'review.json').read_text());ck('exact-antecedent',h(rights/mapping['antecedent_file'])==mapping['antecedent_sha256']==original['rights']['antecedent_sha256'])
for e in mapping['publisher_evidence']:ck('exact-publisher-evidence',h(rights/e['bundled'])==e['sha256'])
attr=(B/'public/input/ATTRIBUTION.md').read_text();ck('full-attribution',all(s in attr for s in ['Daqing Chen','10.24432/C5BW33','https://creativecommons.org/licenses/by/4.0/','2026-10-29','2026-11-01','Changes:','not original invoice PDFs','constructed']));ck('attribution-copies',attr==(B/'environment/public/input/ATTRIBUTION.md').read_text())
texts=[B/'instruction.md',B/'prompt.md',B/'environment/task/instruction.md']+[B/f'steps/stage-{i:02}/instruction.md' for i in range(1,11)]+[B/f'steps/stage-{i:02}/workdir/stage_instruction.md' for i in range(1,11)]
for p in texts:
 s=p.read_text();ck('public-current-interface:'+str(p.relative_to(B)),"Read input/lineage_source.csv" not in s and 'source_dictionary.json, source.csv' not in s);ck('string-null-precision:'+str(p.relative_to(B)),'null' in s and 'empty string' in s)
with tempfile.TemporaryDirectory(prefix='006 v2 reference ') as d:
 p=Path(d);r=subprocess.run([sys.executable,'-I',str(O/'portable_reference.py'),'--task',str(B),'--output',str(p/'ref.json')],cwd=p,capture_output=True,text=True);ck('portable-isolated-exit',r.returncode==0);ck('portable-reference-identical',(p/'ref.json').read_bytes()==(O/'portable-reference.json').read_bytes())
report={'status':'accepted_with_conditions' if all(c['passed'] for c in checks) else 'needs_fix','scope':'V2 public-interface and exact rights-chain revision only. Initial-clamp and duplicate-file issues remain open separately.','check_count':len(checks),'checks':checks,'unchanged_files':len(same),'changed_existing_files':sorted(changed),'added_files':added,'candidate_files':b,'inheritance':'Input records/setup/author/grader/native logic unchanged; completed v1 native runs may be carried only with explicit v2 public-interface/attribution differences. Not new model validation.','open_findings':['I006-INITIAL-01','I006-IDEMPOTENCY-02'],'closed_findings':['I006-RIGHTS-03'],'model_calls':0};(O/'static-review.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],len(checks),'same',len(same),'changed',len(changed),'added',len(added),[c for c in checks if not c['passed']][:5])
