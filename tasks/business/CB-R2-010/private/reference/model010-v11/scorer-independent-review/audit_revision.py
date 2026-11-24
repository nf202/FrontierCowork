from pathlib import Path
import json,hashlib,tarfile,re,difflib
W=Path(__file__).resolve().parent;H=W.parent;R=H.parents[3];M=H.parent/'model-measurement';C=R/'bench/business-real50-v2/construction/candidates/root010-delivered-pdf-ready-v5/CB-R2-010';O=M/'astra010-standardization-v4-h11-serial1/CB-R2-010';E=M/'astra010-standardization-v4-h11-serial1-evidence';D=H/'evidence';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();rep={'checks':0,'issues':[]}
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
ready=read(H/'READY-FOR-REVIEW.json');ck(sha(C/'release_manifest.json')==ready['manifest_sha256'],'manifest_seal')
for n,h in read(C/'release_manifest.json')['sha256'].items():ck(sha(C/n)==h,'manifest:'+n)
for n,h in read(D/'download-binding.json')['sha256'].items():ck(sha(D/n)==h,'download:'+n)
orig=next(t['execution_sha256'] for t in read(M/'corpus-evaluation-h11-snapshot-v2.json')['tasks'] if t['task_id']=='CB-R2-010');new=read(C/'EXECUTION-FROZEN.json')['files'];changes={n for n in set(orig)|set(new) if orig.get(n)!=new.get(n)};ck(changes==set(read(C/'private/scoring-delta.json')['changed_execution']),'exact_delta');ck(all(n.startswith('tests/') or re.match(r'steps/stage-0[1-6]/tests/',n) for n in changes),'only_scoring')
for n,h in new.items():ck(sha(C/n)==h,'exec:'+n)
for prefix in ['tests']+[f'steps/stage-{s:02}/tests' for s in range(1,7)]:
 p=Path(prefix);context=(C/p/'context.sha256').read_text();names={line.split()[1] for line in context.splitlines()}|{'context.sha256'};tar=next((C/p/'verifier-payload').iterdir())
 with tarfile.open(tar) as tf:
  seen=set()
  for m in tf:
   ck(m.isfile() and m.name not in seen and '..' not in Path(m.name).parts and not Path(m.name).is_absolute(),'payload_member');seen.add(m.name);ck(tf.extractfile(m).read()==(C/p/m.name).read_bytes(),'payload:'+prefix+':'+m.name)
  ck(seen==names,'complete_payload:'+prefix)
 for line in context.splitlines():h,n=line.split();ck(sha(C/p/n)==h,'context:'+prefix+':'+n)
 for n in names-{'context.sha256'}:
  current=(C/p/n).read_bytes()
  if n=='delivered_pdf.py':ck(current==(H/n).read_bytes(),'reviewed_new_inspector')
  elif n=='test.sh':ck(current==(O/p/n).read_bytes()+b'python3 /tests/delivered_pdf.py\n','only_appended_pdf_check')
  else:ck(current==(O/p/n).read_bytes(),'other_scorer_unchanged:'+prefix+n)
 for filename in ['Dockerfile','docker-compose.yaml']:
  normalize=lambda s:re.sub(r'[a-f0-9]{20,64}','<SHA>',s)
  ck(normalize((O/p/filename).read_text())==normalize((C/p/filename).read_text()),'seal_only:'+prefix+':'+filename)
afile=next((C/'private/validation').glob('*/archive-bindings.json'))
for name,a in read(afile).items():
 ck(sha(C/a['path'])==a['sha256'],'archive_sha:'+name);seen={}
 with tarfile.open(C/a['path'],'r|gz') as tf:
  for m in tf:
   ck(m.isfile() and m.name not in seen and '..' not in Path(m.name).parts and not Path(m.name).is_absolute(),'archive_member');seen[m.name]=hashlib.sha256(tf.extractfile(m).read()).hexdigest()
 ck(seen==a.get('members',a.get('member_sha256')),'archive_inventory:'+name)
rows=read(D/'controls/model-results.json');ck(len(rows)==6,'6frozenregrades');root=next(E.glob('jobs/*/*/steps'))
for r in rows:
 name=r['case'];p=D/'controls'/name;ev=read(p/'verifier/evaluation.json');ck(ev['reward']==r['actual']==r['expected']==int(r['stage']!=1) and r['matched'] and r['readonly_unchanged'] and r['original_unchanged'],'control_expected:'+name)
 for n,h in r['output_sha256'].items():ck(sha(p/'output'/n)==h==sha(root/f"stage-{r['stage']:02}/artifacts/workspace/output"/n),'frozen_original:'+name+n)
 old=read(root/f"stage-{r['stage']:02}/verifier/evaluation.json");ck(ev['checks'][:len(old['checks'])]==old['checks'],'old_checks_preserved:'+name)
 newchecks=ev['checks'][len(old['checks']):];ck(len(newchecks)==(2 if r['stage']<4 else 4) and all(c['name'].startswith('submitted_pdf_') for c in newchecks),'only_pdf_checks:'+name)
 if r['stage']==1:ck(next(c for c in newchecks if c['name']=='submitted_pdf_one_page:dashboard.pdf')['detail']['pages']==987,'actual987retained')
rows=read(D/'controls/shape-results.json');ck(len(rows)==12,'12shapecontrols')
for r in rows:
 ck(r['matched'] and r['expected']==r['accepted'] and r['readonly_unchanged'],'shape_expected:'+r['case']);ck(sha(D/'controls/pdf-fixtures'/(r['case']+'.pdf'))==r['sha256'],'shape_bytes:'+r['case'])
rep.update(status='pass' if not rep['issues'] else 'needs_fix',changed_execution_paths=len(changes),candidate_manifest_sha256=ready['manifest_sha256'],model_calls=0,fresh_resets=0);(W/'revision-review.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep))
