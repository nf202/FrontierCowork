from pathlib import Path
import json,hashlib,tarfile,csv,collections
R=Path('/Users/xfz/enisia/CoworkAgent');D=Path(__file__).resolve().parent;H=D.parent;T=R/'bench/business-real50-v2/construction/candidates/root022-concentration-ready-v3/CB-R2-022';OLD=R/'bench/business-real50-v2/construction/candidates/root022-concentration-ready-v1/CB-R2-022';A=H/'revision-v3';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();result={'checks':0,'issues':[],'archives':{}}
def ck(ok,key):
 result['checks']+=1
 if not ok:result['issues'].append(key)
ck(sha(T/'release_manifest.json')=='b35c3a3c8b6fbab1e2b17a3db4f1687918ed59e4fa4dca050cd8a2bf4ba73db3','manifest_receipt')
ck(sha(T/'EXECUTION-FROZEN.json')=='c363255209fcadf7d8d270aca2606c63c2ba0b53c8da497f83fe36a5fbb1fc5d','execution_receipt')
for n,h in read(T/'release_manifest.json')['sha256'].items():ck((T/n).is_file() and sha(T/n)==h,'manifest:'+n)
for n,h in read(T/'EXECUTION-FROZEN.json')['files'].items():ck((T/n).is_file() and sha(T/n)==h,'execution:'+n)
delta=read(T/'private/validation/concentration-v2/revision-v3-build.json');unchanged=delta['unchanged_execution_sha256']
for n,h in unchanged.items():ck(sha(T/n)==sha(OLD/n)==h,'unchanged:'+n)
# Every prior execution change must be contained in the new stage3-6 verifier context.
oldf=read(OLD/'EXECUTION-FROZEN.json')['files']; changed=[]
for n,h in oldf.items():
 if not (T/n).is_file() or sha(T/n)!=h:
  changed.append(n);ck(n.startswith('tests/') or any(n.startswith(f'steps/stage-{s:02}/tests/') for s in range(3,7)),'change_scope:'+n)
for p in (T/'tests').rglob('*'):
 if p.is_file():ck(sha(p)==sha(T/'steps/stage-06/tests'/p.relative_to(T/'tests')),'root_verifier_matches_final:'+str(p.relative_to(T/'tests')))
result['unchanged_execution_files']=len(unchanged);result['changed_old_execution_files']=changed
prior=read(H/'independent-review/REVIEW.json')
for n,h in prior['evidence_sha256'].items():ck(sha(R/n)==h,'prior_review_evidence:'+n)
for n,h in read(A/'download-binding.json')['sha256'].items():ck(sha(A/n)==h,'download:'+n)
for s,b in read(A/'control-image-binding.json').items():
 for n,h in b['source_context_sha256'].items():ck(sha(T/f'steps/stage-{int(s):02}/tests'/n)==h,'actual_image_context:'+s+n)
controls=read(A/'controls/results.json');ck(len(controls)==34,'control_count')
for c in controls:
 ck(c['matched'] and c['readonly_unchanged'] and c['original_unchanged'],'control_result:'+c['case'])
 for area,entries in c['input_sha256'].items():
  for n,h in entries.items():ck(sha(A/'controls'/c['case']/area/n)==h,'control_input:'+c['case']+area+n)
 b=read(A/'control-image-binding.json')[str(c['stage'])];ck(c['image_id']==b['image_id'],'control_image:'+c['case'])
 ev=read(A/'controls'/c['case']/'verifier/evaluation.json');ck(ev['reward']==c['actual'],'reward:'+c['case'])
 if c['case'].startswith(('author','nop','reset')):
  root=next((H/f'native-v1/episodes/CB-R2-022-{c["role"]}/jobs/cb-r2-022-{c["role"]}').glob('CB-R2-022__*'))/f'steps/stage-{c["stage"]:02}/artifacts'
  for area,entries in c['input_sha256'].items():
   for n,h in entries.items():ck(sha(root/('workspace/output' if area=='output' else 'trusted-state')/n)==h,'frozen_regrade_exact:'+c['case']+area+n)
archives=read(T/'private/validation/concentration-v1/witness-summary.json')['archives']|read(T/'private/validation/concentration-v2/archive-bindings.json')
for label,b in archives.items():
 ck(sha(T/b['path'])==b['sha256'],'archive:'+label);seen=set()
 with tarfile.open(T/b['path'],'r|gz') as tar:
  for m in tar:
   ck(m.isfile() and m.name not in seen,'member_unique:'+label+m.name);seen.add(m.name);ck(hashlib.sha256(tar.extractfile(m).read()).hexdigest()==b['member_sha256'][m.name],'member_hash:'+label+m.name)
 ck(seen==set(b['member_sha256']),'member_set:'+label);result['archives'][label]=len(seen)
# Independent structural coverage count; no author/scorer imports.
rows=list(csv.DictReader((T/'environment/input/spend.csv').open()));months=sorted({r['source_month'] for r in rows});counts=collections.Counter((r['supplier_alias'],r['source_month']) for r in rows);aliases=sorted({r['supplier_alias'] for r in rows});stable=[a for a in aliases if all(counts[a,m] for m in months)];equal=[a for a in stable if len({counts[a,m] for m in months})==1];ones=[a for a in equal if counts[a,months[0]]==1]
ck(len(stable)==50 and len(ones)==19,'population');covered=set();scope=set()
for parity in [0,1]:
 group=set(stable[parity::2]);remaining=set(stable)-group;ck(bool(remaining),'nonempty_common:'+str(parity));covered|=group;scope|=group;ck(bool(set(stable)-({'SUP-0114'}^group)),'nonempty_scope:'+str(parity))
ck(covered==set(stable) and scope==set(stable),'all_common_and_scope_covered');result['probe_coverage']={'stable_aliases':len(stable),'equal_count_aliases':len(equal),'one_each_month_aliases':len(ones),'scope_flags':len(scope),'single_software':'LibreOffice Calc'}
meta=read(T/'task.json');ck(meta['features_accepted']==[] and not meta['long_horizon_accepted'],'conservative_features')
result['status']='pass' if not result['issues'] else 'needs_fix';(D/'binding-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
