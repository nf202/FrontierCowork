from pathlib import Path
import json,hashlib,tarfile
R=Path('/Users/xfz/enisia/CoworkAgent');D=Path(__file__).resolve().parent;H=D.parent;B=R/'bench/business-real50-v2';T=B/'construction/candidates/root022-concentration-ready-v1/CB-R2-022';S=B/'construction/candidates/root022-concentration-v1/CB-R2-022';BASE=B/'tasks/CB-R2-022';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());r={'checks':0,'issues':[],'archives':{}}
def ck(x,n):
 r['checks']+=1
 if not x:r['issues'].append(n)
ck(sha(T/'release_manifest.json')=='d27e929b7f2f772a7162c5e4777db4f765cac5c62fd69cf8654e254aef48a38c','manifest_receipt');ck(sha(T/'EXECUTION-FROZEN.json')=='0e2c8c4276f7acf1f464823100ef769da7f1cc12e8159d4170f2e8099459735c','execution_receipt')
for n,h in read(T/'release_manifest.json')['sha256'].items():ck(sha(T/n)==h,'manifest:'+n)
for n,h in read(T/'EXECUTION-FROZEN.json')['files'].items():ck(sha(T/n)==sha(S/n)==h,'execution:'+n)
for stage in [1,2]:
 for p in (BASE/f'steps/stage-{stage:02}').rglob('*'):
  if p.is_file():ck(sha(T/p.relative_to(BASE))==sha(p),'prior_stage:'+str(p.relative_to(BASE)))
N=H/'native-v1';col=read(N/'collection.json')
for folder,manifest in [('native-v1','collection.json'),('native-v1-bindings','download-binding.json'),('controls-v2','download-binding.json'),('controls-v1-failure','download-binding.json')]:
 for n,h in read(H/folder/manifest)['sha256'].items():ck(sha(H/folder/n)==h,'download:'+folder+n)
for role in ['author','nop','reset']:
 job=next(j for j in col['jobs'] if f'CB-R2-022-{role}/jobs/' in j['job']);ck(job['error_count']==0 and not job['trials'][0]['exception_info'],'native_errors:'+role);key=job['trials'][0]['task_snapshot_key']
 for n,h in col['server_task_snapshots'][key].items():ck(sha(T/n)==h,'actual_execution_exact:'+role+n)
rows=read(H/'controls-v2/controls/results.json');ck(len(rows)==19,'controls19')
for x in rows:ck(x['matched'] and x['readonly_unchanged'] and x['original_unchanged'],'control:'+x['case'])
for n,h in read(H/'controls-v2/control-image-binding.json')['source_context_sha256'].items():ck(sha(T/'steps/stage-06/tests'/n)==h,'control_context:'+n)
records=read(T/'private/validation/concentration-v1/witness-summary.json')['archives']
for label,a in records.items():
 path=T/a['path'];ck(sha(path)==a['sha256'],'archive_sha:'+label);seen=set()
 with tarfile.open(path,'r|gz') as tar:
  for m in tar:
   ck(m.isfile() and m.name not in seen,'member_unique:'+label+m.name);seen.add(m.name);ck(hashlib.sha256(tar.extractfile(m).read()).hexdigest()==a['member_sha256'][m.name],'member_hash:'+label+m.name)
 ck(seen==set(a['member_sha256']),'member_population:'+label);r['archives'][label]=len(seen)
# Prior screenshot approval reports remain byte-identical where inherited.
prior_reviews=[p for p in (BASE/'private').rglob('*') if p.is_file() and ('review' in p.name or 'binding' in p.name) and p.suffix in ['.json','.md']]
for p in prior_reviews:
 n=p.relative_to(BASE)
 if n.as_posix()=='private/construction-review.json':
  current=read(T/n);ck(current['status']=='needs_review' and current['independent_of_author'] is False and current['accepted_features']==[],'current_review_honestly_pending')
 elif (T/n).is_file():ck(sha(T/n)==sha(p),'inherited_review:'+str(n))
meta=read(T/'task.json');ck(meta['apps']==['LibreOffice Calc'],'single_real_app');ck(meta['features_accepted']==[] and not meta['long_horizon_accepted'] and not meta['long_horizon_claim'],'unmeasured_not_claimed');ck(meta['execution']['stage_count']==6,'six_stages')
r.update(status='pass' if not r['issues'] else 'needs_fix',feature_scope={'multimodal':'Inherited stages1/2 chart/PDF/PNG; screenshot visually checked and its bytes retained through stages3–6.','continuation':'Inherited dashboard and human notes immutable;stage4archive retained;human exclusion and Review note preserved through later decomposition.','dynamic_adaptation':'Constructed stage5 exclusion changes only sensitivity, stage6 preserves decision while adding bridge; design evidence, no model acceptance.','multi_software':'Not claimed; only native LibreOffice Calc.','need_confirmation':'Not demonstrated by automatic staged commissions.','long_horizon':'Not measured; six stages alone do not establish20minutes or deep memory.'});(D/'assembly-checks.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
