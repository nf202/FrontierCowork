from pathlib import Path
import json,hashlib,tempfile,subprocess,sys,tarfile
R=Path.cwd();N=R/'docs/research/20261101-real50-standard-v2';O=N/'retail006/independent-review-v4';BASE=R/'bench/business-real50-v2/construction/candidates';h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();checks=[];reports={}
def ck(n,v):checks.append({'name':n,'passed':bool(v)})
for oldv,newv in [(2,3),(3,4)]:
 A=BASE/f'standard-v2-invoice006-v{oldv}/CB-R2-006';B=BASE/f'standard-v2-invoice006-v{newv}/CB-R2-006';a={str(p.relative_to(A)):h(p) for p in A.rglob('*') if p.is_file() and '__pycache__' not in p.parts};b={str(p.relative_to(B)):h(p) for p in B.rglob('*') if p.is_file() and '__pycache__' not in p.parts};same={k:v for k,v in a.items() if b.get(k)==v};delta={k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}
 for rel,sha in same.items():ck(f'v{newv}:unchanged:'+rel,h(B/rel)==sha)
 if newv==4:
  ck('v4-only-public-metadata',all(Path(k).name in ['task.json','instruction.md','stage_instruction.md','prompt.md','context_map.md','release_manifest.json'] for k in delta));ck('v4-1642-unchanged',len(same)==1642)
 else:
  for stage in range(1,11):
   root=f'steps/stage-{stage:02}'
   for rel in ['solution/invoice_inputs.py','tests/invoice_verify.py']:
    old=(A/root/rel).read_text();new=(B/root/rel).read_text();ck('only-current-usage-filename:'+str(stage)+':'+rel,new==old.replace("o/'invoice_usage.json'","o/('invoice_usage.json' if stage<=5 else 'relation_invoice_usage.json')").replace("output/'invoice_usage.json'","output/('invoice_usage.json' if stage<=5 else 'relation_invoice_usage.json')"))
   ck('base-history-checks-unchanged:'+str(stage),h(A/root/'tests/evaluate.py')==h(B/root/'tests/evaluate.py'));ck('source-author-solve-unchanged:'+str(stage),h(A/root/'solution/solve.py')==h(B/root/'solution/solve.py'))
   payloads=list((B/root/'tests/verifier-payload').glob('*.tar'));ck('one-payload:'+str(stage),len(payloads)==1)
   with tarfile.open(payloads[0]) as tar:
    for item in tar.getmembers():
     if item.isfile():ck('sealed-v3:'+str(stage)+':'+item.name,tar.extractfile(item).read()==(B/root/'tests'/item.name.lstrip('./')).read_bytes())
 reports[f'v{oldv}_to_v{newv}']={'unchanged':len(same),'changed_paths':sorted(delta)}
T=BASE/'standard-v2-invoice006-v4/CB-R2-006';active=[T/'instruction.md',T/'prompt.md',T/'environment/task/instruction.md']+[T/f'steps/stage-{i:02}/instruction.md' for i in range(1,11)]+[T/f'steps/stage-{i:02}/workdir/stage_instruction.md' for i in range(1,11)]
for p in active:
 text=p.read_text();ck('no-false-clamp:'+str(p.relative_to(T)),'incorrectly clamps negatives' not in text);ck('precise-replay:'+str(p.relative_to(T)),'exactly one input/invoices/<InvoiceNo>.json per unit' in text and 'provider does not deliver alternate-filename copies' in text);ck('usage-split:'+str(p.relative_to(T)),'For stages6–10 preserve that published file byte-for-byte' in text and 'output/relation_invoice_usage.json' in text);ck('raw-candidate-excluded-preserved:'+str(p.relative_to(T)),'including candidates currently excluded by policy' in text)
with tempfile.TemporaryDirectory(prefix='006 v4 independent reference ') as d:
 p=Path(d);proc=subprocess.run([sys.executable,'-I',str(O/'portable_reference.py'),'--task',str(T),'--output',str(p/'ref.json')],cwd=p,capture_output=True,text=True);ck('portable-task-exit',proc.returncode==0);ck('portable-exact-reference',(p/'ref.json').read_bytes()==(O/'portable-reference.json').read_bytes())
rights=T/'provenance/invoice-source-review';mapping=json.loads((rights/'rights-evidence-map.json').read_text());ck('rights-antecedent',h(rights/mapping['antecedent_file'])==mapping['antecedent_sha256']);ck('attribution-copies',h(T/'public/input/ATTRIBUTION.md')==h(T/'environment/public/input/ATTRIBUTION.md'))
report={'status':'accepted_with_conditions' if all(c['passed'] for c in checks) else 'needs_fix','scope':'v3 filename isolation and v4 precise public-scope revisions only; actual fresh native-v3 completion and grading controls remain separate.','check_count':len(checks),'checks':checks,'deltas':reports,'candidate_files':{str(p.relative_to(T)):h(p) for p in T.rglob('*') if p.is_file() and '__pycache__' not in p.parts},'closed_static_findings':['I006-INITIAL-01','I006-IDEMPOTENCY-02','I006-RIGHTS-03'],'idempotency_scope':'Only canonical same-filename replay is promised; no alternate-filename duplicate handling or injected conflict success is claimed.','native_failure_repair':'New late relation_invoice_usage filename; original evaluate.py history predicates unchanged. Must observe actual stage5file survives all late stages in new run.','model_calls':0};(O/'static-review.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],len(checks),[c for c in checks if not c['passed']][:10])
