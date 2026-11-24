from pathlib import Path
import hashlib,json,shutil,subprocess,sys,tempfile,tomllib
R=Path.cwd();O=Path(__file__).resolve().parent;N=O.parent;B=R/'bench/business-real50-v2/construction/candidates';T=B/'standard-v2-history040-v2/CB-R2-040';OLD=B/'standard-v2-history040-v1/CB-R2-040';P=N/'independent-review-v1';C=N/'server-controls-v2';checks=[]
def js(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ck(n,v):checks.append({'name':n,'passed':bool(v)})
public=js(P/'public-review.json');native=js(N/'independent-native-v1/review.json');ck('public4108',public['check_count']==4108 and all(x['passed'] for x in public['checks']));ck('native24826',native['check_count']==24826 and native['status']=='accepted_native_reference_scope' and all(x['passed'] for x in native['checks']))
changes=[]
for p in OLD.rglob('*'):
 if not p.is_file() or '__pycache__' in p.parts:continue
 rel=str(p.relative_to(OLD));q=T/rel
 if rel in ['task.json','release_manifest.json'] or rel.startswith(('steps/stage-15/tests/','steps/stage-16/tests/')):continue
 ck('unchanged:'+rel,q.is_file() and sha(q)==sha(p))
for stage in [15,16]:
 rel=f'steps/stage-{stage}/tests/history_verify.py';old=(OLD/rel).read_text();current=(T/rel).read_text();changed=current.replace('   if set(obs)!=set(want):return checks\n','',1).replace("   if set(quarters)!={(name,) for name in s['source_sha256']} or set(packages)!={(name,) for name in s['packages']} or set(stress)!={(f,p) for f in s['source_sha256'] for p in s['packages']} or set(summary)!=set(packages):return checks\n",'',1).replace("risk_changes={key:'Salmonella' if 'salmonella' not in row['RiskToConsumers'].lower() else 'Internal routing probe with no target token' for key,row in want.items()}","risk_changes={key:'Salmonella' if i%2 else 'Internal routing probe with no target token' for i,key in enumerate(chosen.values())}",1);ck('only_guard_routing_delta:'+str(stage),changed==old)
for rel,h in js(C/'server-evidence-manifest.json')['files'].items():ck('controls:'+rel,sha(C/rel)==h)
for rel,h in js(C/'upload-manifest.json')['sha256'].items():
 p=T/Path(rel).relative_to('CB-R2-040') if rel.startswith('CB-R2-040/') else C/rel;ck('uploaded:'+rel,p.is_file() and sha(p)==h)
images={r['image']:r for r in js(C/'runtime-built-images.json')['images']}
for name,r in images.items():ck('amd64:'+name,r['passed'] and r['architecture']=='amd64' and r['os']=='linux' and r['id'].startswith('sha256:'))
results=js(C/'controls/results.json');ck('24controls',len(results)==24);categories={'baseline':[],'negative':[],'equivalent':[]};details=[]
for r in results:
 case=r['case'];kind=case.split('_')[0].split('-')[0];categories[kind].append(case);ev=js(C/'controls'/case/'verifier/evaluation.json');failed=[x.get('name',x.get('id')) for x in ev['checks'] if not x['passed']];ck('control:'+case,r['exit_code']==0 and r['reward']==r['expected']==float((C/'controls'/case/'verifier/reward.txt').read_text()) and r['passed'] and not r['verifier_exception'] and failed==r['failed_checks']);ck('semantic:'+case,bool(failed)==(r['expected']==0) and not any(str(f) in ['execution','history_execution','evaluation_execution'] for f in failed));ck('image:'+case,r['image'] in images);details.append({'case':case,'kind':kind,'failed_checks':failed})
ck('breakdown',{k:len(v) for k,v in categories.items()}=={'baseline':2,'negative':17,'equivalent':5})
# Every one of272observations has a distinct recomputed routing assertion in baseline regrade.
for case in ['baseline-author-15','baseline-author-16']:
 ev=js(C/'controls'/case/'verifier/evaluation.json');ids={x.get('name',x.get('id')) for x in ev['checks'] if x['passed']};routing=[n for n in ids if n.startswith('history_routing_flag_')];ck(case+':272routing_assertions',len(routing)==272)
expected=js(P/'expected-public-only.json')
with tempfile.TemporaryDirectory(prefix='040v2public-',dir='/tmp') as tmp:
 root=Path(tmp);task=root/'task'
 for rel,h in expected['input_sha256'].items():
  ck('public:'+rel,sha(T/rel)==h);dst=task/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(T/rel,dst)
 shutil.copy2(P/'portable_reference.py',root/'reference.py');run=subprocess.run([sys.executable,'-I',str(root/'reference.py'),'--task',str(task),'--output',str(root/'expected.json')],capture_output=True,text=True,cwd=root);ck('isolated_current_public',run.returncode==0)
 if run.returncode==0:
  new=js(root/'expected.json')
  for k,v in expected.items():ck('reference:'+k,({n:x['feasible'] for n,x in new[k].items()}=={n:x['feasible'] for n,x in v.items()}) if k=='renewal_feasibility' else new[k]==v)
prior=T/'private/reference/contingency-v2-independent-acceptance/independent-review.json';j=js(prior);ck('original14independent',j['status']=='accepted' and j['checks']['actual_native_stages']==42 and j['checks']['independent_milp_cross_checks']==18 and not j['blocking_findings']);canonical=R/'bench/business-real50-v2/tasks/CB-R2-040';ck('prior_independent_unchanged',sha(prior)==sha(canonical/'private/reference/contingency-v2-independent-acceptance/independent-review.json'))
for rel in ['source_record.json','context_map.md','rights.md','reset_report.json','review.md','release_manifest.json','task.toml']:ck('SOP:'+rel,(T/rel).is_file())
cfg=tomllib.loads((T/'task.toml').read_text());ck('16step_only',len(cfg['steps'])==16 and 'timeout_sec' not in cfg.get('agent',{}) and all('timeout_sec' not in s.get('agent',{}) for s in cfg['steps']))
files={str(p.relative_to(T)):sha(p) for p in T.rglob('*') if p.is_file() and '__pycache__' not in p.parts};manifest=js(T/'release_manifest.json')['sha256'];ck('candidate_manifest_exclusions',all(Path(p).name=='release_manifest.json' for p in set(files)-set(manifest)))
for rel,h in manifest.items():ck('manifest:'+rel,files.get(rel)==h)
r={'status':'accepted_with_conditions' if all(x['passed'] for x in checks) else 'needs_fix','check_count':len(checks),'checks':checks,'candidate_sha256':files,'prior_source_public_checks':4108,'prior_native_reference_checks':24826,'public_review_sha256':sha(P/'public-review.json'),'native_review_sha256':sha(N/'independent-native-v1/review.json'),'prior14review_sha256':sha(prior),'controls':{'baseline':2,'business_assertion_rejections':17,'equivalent_correct':5},'control_details':details,'native_calls':0,'model_calls':0,'features_accepted':[],'limits':['v1actualamd64author16/nop16/reset16; v2onlyscorerguardsand272routingprobe, regraded2newphasebaselines17negatives5equivalents; no freshv2fullnative run claimed.','Original14phaseoptimization/commitment acceptance inherited by exactbytes and prior independent proof; rewards alone not independent optimization proof.','Sixteen quarterly publications272observations belong to one family; original encodingwarnings/unknowns remain.','Historical cost assumptions are constructed, not futureincident forecasts, clinical severity or actual labour time.','Current model/read/20minute/tenresourcefeature acceptance is not inferred; historical featurelabels are retained only under oldscope.','FinalSOPmapping/reference/evaluator/fullmanifest assembly required.','Native v1upload rootmanifest differs because source-provenance audit added after upload; all otheruploadedbytes exact, initialfailure retained.']};(O/'review.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r['status'],len(checks));print([x for x in checks if not x['passed']][:12])
