from pathlib import Path
import json,hashlib,tarfile,re,io
from openpyxl import load_workbook
W=Path(__file__).resolve().parent;H=W.parent;R=H.parents[3];B=R/'bench/business-real50-v2';C=B/'construction/candidates/root006-lineage-ready-v5/CB-R2-006';O=B/'tasks/CB-R2-006';M=H.parent/'model-measurement';E=M/'astra006-lineage-v4-h11-serial1-evidence';N=M/'astra006-lineage-v4-h11-serial1-native';D=H/'evidence';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());rep={'checks':0,'issues':[]}
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
ready=read(H/'READY-FOR-REVIEW.json');ck(sha(C/'release_manifest.json')==ready['manifest_sha256'],'candidate_manifest');man=read(C/'release_manifest.json')['sha256']
for n,h in man.items():ck(sha(C/n)==h,'candidate:'+n)
for n,h in read(D/'download-binding.json')['sha256'].items():ck(sha(D/n)==h,'download:'+n)
orig=next(t['execution_sha256'] for t in read(M/'corpus-evaluation-h11-snapshot-v2.json')['tasks'] if t['task_id']=='CB-R2-006');current=read(C/'EXECUTION-FROZEN.json')['files'];delta=read(C/'private/validation/lineage-counts-v5/execution-delta.json');ck(delta['original_frozen_execution_sha256']==orig and delta['current_execution_sha256']==current,'delta_maps')
changes={n for n in set(orig)|set(current) if orig.get(n)!=current.get(n)};ck(changes==set(delta['changed']) and len(changes)==30,'exact_changed_paths');ck(all(re.match(r'steps/stage-(06|07|08|09|10)/tests/',n) for n in changes),'scorer_only')
addition="        # Keep original and derived customer identity coherent. The public\n        # contract permits negative counts from either Source or Cases.\n        changes.append({'sheet':'Source','cell':'G'+str(index['129739']),'value':target_customer})\n"
for stage in range(6,11):
 p=Path(f'steps/stage-{stage:02}/tests');old=(O/p/'evaluate.py').read_text();new=(C/p/'evaluate.py').read_text();ck(new.count(addition)==1 and new.replace(addition,'')==old,'only_coherent_probe:'+str(stage))
 for name in ['source.csv','policy.json','test.sh']:ck((O/p/name).read_bytes()==(C/p/name).read_bytes(),'other_scoring_unchanged:'+str(stage)+':'+name)
 old_docker=(O/p/'Dockerfile').read_text();new_docker=(C/p/'Dockerfile').read_text();old_context=re.search(r'verifier-context=\"([a-f0-9]{64})',old_docker).group(1);new_context=re.search(r'verifier-context=\"([a-f0-9]{64})',new_docker).group(1);ck(old_docker.replace(old_context,new_context)==new_docker,'docker_seal_only:'+str(stage))
 payload=next((C/p/'verifier-payload').glob('*.tar')) if list((C/p/'verifier-payload').glob('*.tar')) else next((C/p/'verifier-payload').iterdir())
 if payload.is_file():
  with tarfile.open(payload) as tf:
   content={m.name:tf.extractfile(m).read() for m in tf if m.isfile()}
  ck(set(content)=={'evaluate.py','policy.json','source.csv','test.sh','context.sha256'},'sealed_inventory:'+str(stage))
  for n,b in content.items():ck(b==(C/p/n).read_bytes(),'sealed_bytes:'+str(stage)+':'+n)
  for line in content['context.sha256'].decode().splitlines():
   h,n=line.split();ck(hashlib.sha256(content[n]).hexdigest()==h,'sealed_checksum:'+str(stage)+':'+n)
 if payload.is_dir():
  for f in payload.rglob('*'):
   if f.is_file():ck(f.read_bytes()==(C/p/f.relative_to(payload)).read_bytes(),'payload:'+str(stage)+':'+str(f.relative_to(payload)))
for n,h in current.items():ck(sha(C/n)==h,'execution:'+n)
for name in ['release_manifest.json','task.json','reset_report.json','review.md','EXECUTION-FROZEN.json','private/construction-review.json']:ck((C/'private/validation/lineage-counts-v5/before-v5'/name).read_bytes()==(O/name).read_bytes(),'old_signed_preserved:'+name)
a=read(C/'private/validation/lineage-counts-v5/archive-binding.json');ck(sha(C/a['path'])==a['sha256'],'archive_sha');seen={}
with tarfile.open(C/a['path'],mode='r|gz') as tf:
 for m in tf:
  ck(m.isfile() and m.name not in seen and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts,'archive_member');seen[m.name]=hashlib.sha256(tf.extractfile(m).read()).hexdigest()
ck(seen==a['members'],'archive_members_exact');rows=read(D/'controls/results.json');ck(len(rows)==15,'15_controls');root=next(E.glob('jobs/*/*/steps'));nr=next(N.glob('jobs/*/*/steps'))
for r in rows:
 name=r['case'];p=D/'controls'/name;ev=read(p/'verifier/evaluation.json');ck(ev['reward']==r['actual']==r['expected'] and r['matched'] and r['original_unchanged'] and r['readonly_unchanged'],'control:'+name)
 for n,h in r['submitted_sha256'].items():ck(sha(p/'output'/n)==h,'submitted:'+name+':'+n)
 if r['role']=='model':
  s=r['stage'];source=root/f'stage-{s:02}/artifacts';native=nr/f'stage-{s:02}/artifacts'
  for n,h in r['source_sha256'].items():
   path=source/n
   if not path.is_file():path=native/n
   ck(path.is_file() and sha(path)==h,'actual_source:'+name+':'+n)
  if name.startswith('model') or name.startswith('original-model'):
   for n,h in r['submitted_sha256'].items():ck(sha(source/'workspace/output'/n)==h,'frozen_exact:'+name+':'+n)
  if name.startswith(('equivalent_cases','freeze_negative','freeze_status')):
   origbook=load_workbook(source/'workspace/output/return_review.xlsx',data_only=False);book=load_workbook(p/'output/return_review.xlsx',data_only=False);cache=load_workbook(source/'workspace/output/return_review.xlsx',data_only=True);head={c.value:c.column for c in book['CustomerCoverage'][1]};allowed=['negative_rows'] if name.startswith(('equivalent_cases','freeze_negative')) else ['proposed_cases','approved_cases','unmatched_cases','amendment_cases']
   for sheet in book:
    for line in sheet:
     for cell in line:
      v=cell.value;before=origbook[sheet.title][cell.coordinate].value
      if v!=before:ck(sheet.title=='CustomerCoverage' and cell.row>=2 and cell.column in [head[x] for x in allowed],'control_scope:'+name+':'+sheet.title+':'+cell.coordinate)
   for row in range(2,book['CustomerCoverage'].max_row+1):
    for col in allowed:
     v=book['CustomerCoverage'].cell(row,head[col]).value
     if name.startswith('equivalent_cases'):ck(v==f'=COUNTIF(Cases!B$2:B${book["Cases"].max_row},A{row})','valid_cases_formula')
     else:ck(v==cache['CustomerCoverage'].cell(row,head[col]).value and not isinstance(v,str),'numeric_fixed_counterexample')
rep.update(status='pass' if not rep['issues'] else 'needs_fix',changed_execution_paths=len(changes),controls=15,model_visible_bytes_unchanged=True,candidate_manifest_sha256=ready['manifest_sha256'],model_calls=0,fresh_resets=0);(W/'revision-review.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep))
