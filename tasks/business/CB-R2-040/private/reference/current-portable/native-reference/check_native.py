from pathlib import Path
import hashlib,json,math
import openpyxl
R=Path.cwd();O=Path(__file__).resolve().parent;N=O.parent;E=N/'server-native-v1';P=N/'independent-review-v1';T=R/'bench/business-real50-v2/construction/candidates/standard-v2-history040-v1/CB-R2-040';expected=json.loads((P/'expected-public-only.json').read_text());checks=[]
def js(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def same(a,b):
 if a in ['',None] and b in ['',None]:return True
 if isinstance(a,(int,float)) and isinstance(b,(int,float)):return math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-7)
 return a==b
def ck(n,a,b=True):checks.append({'name':n,'passed':same(a,b),**({} if same(a,b) else {'actual':a,'expected':b})})
def table(w,s,keys):
 rr=list(w[s].values);rows=[dict(zip(rr[0],r)) for r in rr[1:] if r[0] is not None];d={'|'.join(str(r[k]) for k in keys):r for r in rows};ck('unique:'+s,len(d),len(rows));return d
manifest=js(E/'server-evidence-manifest.json')['files']
for rel,h in manifest.items():ck('evidence:'+rel,sha(E/rel),h)
for rel,h in js(E/'upload-manifest.json')['sha256'].items():
 path=T/Path(rel).relative_to('CB-R2-040') if rel.startswith('CB-R2-040/') else E/rel
 if rel=='CB-R2-040/release_manifest.json':continue # Source-independent provenance was added after upload; no runtime bytes differ.
 ck('upload:'+rel,path.is_file() and sha(path)==h)
for image in js(E/'runtime-built-images.json')['images']:ck('amd64:'+image['image'],image['architecture']=='amd64' and image['os']=='linux' and image['id'].startswith('sha256:'))
for variant in ['author','nop','reset']:
 J=next((E/f'episodes/CB-R2-040-{variant}').glob('jobs/*/CB-R2-040__*/steps'));artifacts={}
 for stage in range(1,17):
  S=J/f'stage-{stage:02}';tag=variant+':'+str(stage)+':';ck(tag+'reward',float((S/'verifier/reward.txt').read_text()),0 if variant=='nop' else 1)
  if variant=='nop':continue
  A=S/'artifacts';out=A/'workspace/output';state=js(A/'trusted-state/after.json');artifacts[stage]=(out,state)
  for file,h in state.get('output_sha256',{}).items():ck(tag+'captured_output:'+file,(out/file).is_file() and sha(out/file)==h)
  if stage<15:continue
  ex=expected['stages'][stage-15];w=openpyxl.load_workbook(out/'history_budget.xlsx',data_only=True);wf=openpyxl.load_workbook(out/'history_budget.xlsx',data_only=False)
  for sheet,keys,want in [('Observations',['source_file','source_row'],expected['Observations']),('Quarters',['source_file'],expected['Quarters']),('Packages',['package'],ex['Packages']),('Stress',['source_file','package'],ex['Stress']),('Summary',['package'],ex['Summary'])]:
   tab=table(w,sheet,keys);ck(tag+sheet+':population',sorted(tab),sorted(want))
   for key,row in want.items():
    for field,value in row.items():ck(tag+sheet+':'+key+':'+field,tab[key][field],value)
  rates=table(w,'Rates',['setting'])
  for k,v in ex['rates'].items():ck(tag+'rate:'+k,rates[k]['value'],v)
  for sheet,cols in [('Observations',[15]),('Quarters',[3,4,5,6]),('Stress',[3,4,5]),('Summary',[2,3,4,5,6])]:
   for row in wf[sheet].iter_rows(min_row=2):
    if row[0].value is not None:
     for c in cols:ck(tag+'formula:'+sheet+':'+str(row[0].row)+':'+str(c),row[c-1].data_type,'f')
  ck(tag+'ReviewB1',w['Review']['B1'].value,expected['review_b1'])
  if stage==16:ck(tag+'ReviewB2',w['Review']['B2'].value,'Finance reviewer: preserve the old budget study and approved native schedule; revised pricing only changes this unexecuted comparison.')
  baseline=js(out/'history_budget_baseline.json');baseout,basestate=artifacts[14];ck(tag+'exact_original_baseline',baseline,basestate['output_sha256'])
  for file,h in baseline.items():ck(tag+'old_work_preserved:'+file,(out/file).is_file() and sha(out/file)==h==sha(baseout/file))
  if stage==16:
   oldout,oldstate=artifacts[15];ck(tag+'baseline_immutable',sha(out/'history_budget_baseline.json'),sha(oldout/'history_budget_baseline.json'))
   for f in (oldout/'history_budget_archive').rglob('*'):
    if f.is_file():ck(tag+'prior_study_archive:'+str(f.relative_to(oldout)),sha(out/f.relative_to(oldout)),sha(f))
  fields=['name','subject','project_name','status','description','notes','expected_time','exp_start_date','exp_end_date','expected_start_date','expected_end_date','depends_on']
  for kind in ['Task','Project']:
   projection=lambda state:sorted([{k:r.get(k) for k in fields} for r in state['doctypes'][kind]],key=lambda r:r['name']);ck(tag+'native_unchanged:'+kind,projection(state),projection(basestate))
  result=js(out/'history_budget.json');want={'stage':stage,'source_sha256':expected['source_sha256'],'finance_sha256':expected['input_sha256'][f'steps/stage-{stage}/workdir/history_finance.json'],'rate_card_sha256':expected['input_sha256']['steps/stage-15/workdir/history_rates.xlsx'],'baseline_sha256':sha(out/'history_budget_baseline.json'),'selected_package':ex['selected_package'],'historical_observations_are_forecast':False,'proposal_executed':False,'original_commitment_preserved':True}
  for k,v in want.items():ck(tag+'result:'+k,result[k],v)
  for name,row in ex['Summary'].items():
   for f in ['mean_fee','tail_mean_fee','eligible']:ck(tag+'result:'+name+':'+f,result['summary'][name][f],bool(row[f]) if f=='eligible' else row[f])
  for file in ['history_budget.xlsx','history_budget.json','history_budget_baseline.json','history_budget_handoff.md']:ck(tag+'archive_current:'+file,sha(out/file),sha(out/f'history_budget_archive/stage-{stage}'/file))
  renewal=js(out/'contingency.json')['renewal'];ck(tag+'independent_renewal_feasibility',{k:v['feasible'] for k,v in renewal.items()},{k:v['feasible'] for k,v in expected['renewal_feasibility'].items()})
r={'status':'accepted_native_reference_scope' if all(c['passed'] for c in checks) else 'needs_fix','check_count':len(checks),'checks':checks,'server_files':len(manifest),'metadata_upload_exception':{'file':'release_manifest.json','reason':'Source-independent provenance added after runtime upload; all other uploaded bytes checked exactly. Initial mismatch preserved.'},'public_reference_sha256':sha(P/'expected-public-only.json'),'native_calls':0,'model_calls':0,'features_accepted':[],'scope':'Actual48amd64author/nop/reset rewards and2newphasebusiness-source-reference/artifact/nativecontinuity. Original14phaseoptimizer acceptance inherited by unchangedbytes and original independent evidence, not newlyproved by rewardalone.'};(O/'review.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r['status'],len(checks));print([x for x in checks if not x['passed']][:15])
