from pathlib import Path
import json,hashlib,tarfile,ast
W=Path(__file__).resolve().parent;H=W.parent;R=H.parents[3];C=R/'bench/business-real50-v2/construction/candidates/root022-contract-ready-v4/CB-R2-022';V=C/'private/validation/contract-v4';M=H.parent/'model-measurement';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());rep={'checks':0,'issues':[],'controls':[]}
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
ck(sha(C/'release_manifest.json')=='ac32aa58341c5126fed1e435c25bcd985185c7ed53964a541ddf589d21eae185','manifest')
for n,h in read(C/'release_manifest.json')['sha256'].items():ck(sha(C/n)==h,'manifest:'+n)
snap=read(M/'corpus-evaluation-h12-snapshot-v1.json');old=next(t['execution_sha256'] for t in snap['tasks'] if t['task_id']=='CB-R2-022');new=read(C/'EXECUTION-FROZEN.json')['files'];delta=read(V/'execution-delta.json');observed={n for n in old.keys()|new.keys() if old.get(n)!=new.get(n)};ck(len(observed)==46 and observed==set(delta['changed']),'exact_delta');ck(delta['original_frozen_execution_sha256']==old and delta['current_execution_sha256']==new,'delta_binding')
for n in observed:ck(n.startswith('tests/') or any(n.startswith(f'steps/stage-{s:02}/tests/') for s in range(1,7)),'scoring_only:'+n)
for n,h in new.items():ck(sha(C/n)==h,'execution:'+n)
for n,h in old.items():
 if n not in observed:ck(sha(C/n)==h,'unchanged:'+n)
for p in (C/'tests').rglob('*'):
 if p.is_file():ck(sha(p)==sha(C/'steps/stage-06/tests'/p.relative_to(C/'tests')),'root_final_stage_alias:'+str(p))
for n,h in read(H/'candidate-recalc-binding.json')['sha256'].items():ck(sha(H/n)==h,'final_candidate_binding:'+n);ck(sha(C/Path(n).relative_to('candidate-recalc/CB-R2-022'))==h,'assembled:'+n)
for e in ['evidence-initial','evidence-recalc','evidence-colors','evidence-inherit']:
 for n,h in read(H/e/'download-binding.json')['sha256'].items():ck(sha(H/e/n)==h,'download:'+e+n)
a=read(V/'archive-binding.json');ck(sha(C/a['path'])==a['sha256'],'archive');seen={}
with tarfile.open(C/a['path'],'r|gz') as tar:
 for x in tar:
  ck(x.isfile() and x.name not in seen and '..' not in Path(x.name).parts and not Path(x.name).is_absolute(),'archive_safe');seen[x.name]=hashlib.sha256(tar.extractfile(x).read()).hexdigest()
ck(seen==a['members'],'archive_inventory')
for n,h in seen.items():ck(sha(H/n)==h,'archive_member:'+n)
rows=read(V/'selected-control-results.json')['cases_by_name'];ck(len(rows)==30,'30_controls')
for name,row in rows.items():
 e=H/row['evidence_directory'];folder={'evidence-initial':'controls','evidence-recalc':'controls-recalc','evidence-colors':'controls-colors','evidence-inherit':'controls-inherit'}[e.name];case=e/folder/name;full=read(e/folder/'results.json');ck(row|{}==next(x for x in full if x['case']==name)|{'evidence_directory':e.name},'selected_exact:'+name)
 ck(row['matched'] and row['readonly_unchanged'] and row['original_unchanged'] and row['actual']==row['expected'],'control:'+name);ev=read(case/'verifier/evaluation.json');ck(ev.get('reward',int(ev.get('strict_pass',False)))==row['actual'],'control_reward:'+name)
 for n,h in row['submitted_sha256'].items():ck(sha(case/'output'/n)==h,'submitted:'+name+n)
 if row['role']=='model':
  for n,h in row['source_sha256'].items():
   base=M/('astra022-concentration-v3-h12-serial1-native' if n.startswith('trusted-state/') else 'astra022-concentration-v3-h12-serial1-evidence');art=next(base.glob(f'jobs/*/*/steps/stage-{row["stage"]:02}/artifacts'));ck(sha(art/n)==h,'model_original:'+name+n)
 rep['controls'].append({'case':name,'expected':row['expected'],'actual':row['actual'],'image_id':row['image_id'],'evidence':str(case.relative_to(R))})
# Public/setup/reference same as frozen original; baseline root alias is final stage6.
for st in range(1,7):
 oldp=M/f'astra022-concentration-v3-h12-serial1/CB-R2-022/steps/stage-{st:02}/tests/evaluate.py';p=C/f'steps/stage-{st:02}/tests/evaluate.py';a0=ast.parse(oldp.read_text());a1=ast.parse(p.read_text());f0={n.name:ast.dump(n) for n in a0.body if isinstance(n,ast.FunctionDef)};f1={n.name:ast.dump(n) for n in a1.body if isinstance(n,ast.FunctionDef)}
 for n in f0:
  if n not in (['recalc'] if st<=2 else ['verify']):ck(f0[n]==f1[n],'unchanged_function:'+str(st)+n)
 if st>=3:
  s=p.read_text();ck("skip_sheets=('ShareBridge',) if label.startswith('cohort_membership_') else ()" in s,'narrow_skip:'+str(st));ck('type(actual) is int' in s and 'len(actual)==len(v) and set(actual)==set(v)' in s,'strict_state:'+str(st))
rep.update(status='pass' if not rep['issues'] else 'needs_fix',candidate_manifest_sha256=sha(C/'release_manifest.json'),execution_files=len(new),changed_paths=len(observed),archive_members=len(seen));(W/'assembly-review.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps({k:v for k,v in rep.items() if k!='controls'}))
