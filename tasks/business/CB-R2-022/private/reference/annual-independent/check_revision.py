from pathlib import Path
import hashlib,json,math
import openpyxl
W=Path(__file__).resolve().parent;A=W.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
checks=[]
def ck(n,v):checks.append({'name':n,'passed':bool(v)})
build=json.loads((A/'candidate-build-v6.json').read_text());new=Path(build['candidate']);old=Path(build['source_candidate'])
def inventory(root):return {str(p.relative_to(root)):sha(p) for p in sorted(root.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc'}
prior=inventory(old);current=inventory(new);changed=[]
for rel,digest in current.items():
 if prior.get(rel)!=digest:changed.append(rel)
removed=sorted(set(prior)-set(current))
ck('only-old-grader-payloads-removed',all('/verifier-payload/' in r and any(r.startswith(f'steps/stage-{n:02}/tests/') for n in [7,8,9]) for r in removed))
allowed=lambda r: r.startswith('steps/stage-0') and int(r.split('/')[1].split('-')[1]) in [7,8,9] and '/tests/' in r or r == 'release_manifest.json'
ck('only-grader-artifact-changes',all(allowed(r) for r in changed))
for rel,digest in build['unchanged_files'].items():ck('unchanged:'+rel,current.get(rel)==digest and prior.get(rel)==digest)
for stage in [7,8,9]:ck('same-current-evaluator:'+str(stage),sha(new/f'steps/stage-{stage:02}/tests/evaluate.py')==sha(A/'evaluate.py'))
# The nine-stage v4 runs establish native behavior of the unchanged inputs/solutions,
# not approval of the new v6 scoring until its controls have been inspected.
ev=A/'full-native-v4-evidence';manifest=json.loads((ev/'server-evidence-manifest.json').read_text())
for rel,digest in manifest['files'].items():ck('native-evidence:'+rel,sha(ev/rel)==digest)
results=[]
for p in sorted(ev.glob('episodes/*/jobs/*/*/result.json')):
 d=json.loads(p.read_text());steps=d['step_results'];kind=p.parts[p.parts.index('episodes')+1].split('-')[-1];want=0.0 if kind=='nop' else 1.0
 ck('native-stage-count:'+kind,len(steps)==9)
 ck('native-order:'+kind,[s['step_name'] for s in steps]==[f'stage-{s:02}' for s in range(1,10)])
 ck('native-no-exception:'+kind,d['exception_info'] is None and all(s['exception_info'] is None for s in steps))
 ck('native-rewards:'+kind,all(s['verifier_result']['rewards']['reward']==want for s in steps))
 results.append({'kind':kind,'path':str(p),'sha256':sha(p),'stage_rewards':[s['verifier_result']['rewards']['reward'] for s in steps]})
ck('three-native-trials',len(results)==3)
refpath=A/'independent-review-v5/independent-reference.json';ref=json.loads(refpath.read_text());numeric=0;diff=[]
for kind in ['author','reset']:
 stage9=next(ev.glob(f'episodes/CB-R2-022-{kind}/jobs/*/*/steps/stage-09/artifacts/workspace/output'))
 for stage in [7,8,9]:
  w=openpyxl.load_workbook(stage9/f'annual_archive/stage-{stage:02}/annual_review.xlsx',data_only=True)
  for sheet,rows in ref['stage_references'][str(stage)].items():
   if sheet=='Management':
    for i,(key,want) in enumerate(rows.items(),2):
     numeric+=1
     if w[sheet].cell(i,1).value!=key or abs(float(w[sheet].cell(i,2).value)-float(want))>1e-6:diff.append([kind,stage,sheet,key])
    continue
   width=2 if sheet=='ServiceMonths' else 1;found={tuple(row[:width]):row for row in w[sheet].iter_rows(min_row=2,values_only=True) if row[0] is not None}
   ck(f'keys:{kind}:{stage}:{sheet}',set(found)=={tuple(r[:width]) for r in rows})
   for row in rows:
    actual=found[tuple(row[:width])]
    for col,want in enumerate(row):
     if sheet=='Decisions' and col==6:continue
     numeric+=1;got=actual[col]
     if got==want or want is None and got=='':continue
     try:ok=got is not None and math.isfinite(float(got)) and abs(float(got)-float(want))<=1e-6
     except (ValueError,TypeError):ok=False
     if not ok:diff.append([kind,stage,sheet,row[:width],col,got,want])
ck('independent-v4-numeric-reference',not diff)
result={'status':'pass' if all(c['passed'] for c in checks) else 'needs_fix','scope':'Static v6 revision and frozen full-native v4 evidence only; v6 native controls pending','changed_files':changed,'candidate_sha256':current,'checks':checks,'native_evidence_files':len(manifest['files']),'native_trials':results,'independent_reference_sha256':sha(refpath),'numeric_comparisons':numeric,'numeric_mismatches':diff,'build_sha256':sha(A/'candidate-build-v6.json'),'script_sha256':sha(Path(__file__))}
(W/'static-and-native-binding.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'status':result['status'],'checks':len(checks),'changed':changed,'numeric':numeric,'failures':[c for c in checks if not c['passed']]}))
