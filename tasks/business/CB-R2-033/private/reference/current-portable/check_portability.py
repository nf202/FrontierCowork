"""Isolated public reference, projection receipts, current task and observed evidence binding."""
from pathlib import Path
import hashlib,json,shutil,subprocess,sys,tempfile
from portable_reference import derive,default
R=Path.cwd();N=R/'docs/research/20261101-real50-standard-v2';O=Path(__file__).resolve().parent;T=R/'bench/business-real50-v2/construction/candidates/standard-v2-step-only-batch-a/CB-R2-033';E=N/'runtime/recovered-native/20261101-observed033-v1';checks=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ck(name,value):checks.append({'name':name,'passed':bool(value)})
ref=derive(T);expected=json.loads((O/'expected-public-only.json').read_text());ck('deterministic_public_reference',json.loads(json.dumps(ref,default=default))==expected)
with tempfile.TemporaryDirectory(prefix='033-public-',dir='/tmp') as tmp:
 root=Path(tmp);task=root/'task'
 for rel,h in ref['input_sha256'].items():
  dest=task/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(T/rel,dest);ck('public_input:'+rel,sha(dest)==h)
 shutil.copyfile(O/'portable_reference.py',root/'reference.py');run=subprocess.run([sys.executable,'-I',str(root/'reference.py'),'--task',str(task),'--output',str(root/'out.json')],cwd=root,capture_output=True,text=True)
 ck('isolated_exit',run.returncode==0);ck('isolated_equal',run.returncode==0 and json.loads((root/'out.json').read_text())==expected);ck('only_public_inputs',all(not {'private','tests','solution','environment','provenance'}&set(p.relative_to(task).parts) for p in task.rglob('*')))
for st in ref['stages'][:6]:
 for f in st['delivery']['files']:
  p=T/f"steps/stage-{st['stage']:02}/workdir/delivery_{f['name']}";ck('public_delivery_receipt:'+str(st['stage'])+f['name'],sha(p)==f['sha256'])
manifest=json.loads((E/'server-evidence-manifest.json').read_text())['files']
for rel,h in manifest.items():ck('server_evidence:'+rel,(E/rel).is_file() and sha(E/rel)==h)
upload=json.loads((E/'upload-manifest.json').read_text())['sha256'];differences={}
for rel,h in upload.items():
 if not rel.startswith('CB-R2-033/'):continue
 p=T/Path(rel).relative_to('CB-R2-033')
 if p.exists() and sha(p)==h:ck('observed_task_binding:'+rel,True)
 else:differences[rel]={'upload':h,'current':sha(p) if p.exists() else None}
allowed={'task.toml','task.json','review.md','reset_report.json','release_manifest.json'}
ck('only_migration_metadata_diff',all(str(Path(rel).relative_to('CB-R2-033')) in allowed for rel in differences))
receipt=json.loads((T.parent/'CB-R2-033-protocol-migration.json').read_text())
for rel,pair in receipt['files'].items():ck('migration_candidate_binding:'+rel,(T/rel).is_file() and sha(T/rel)==pair['after'])
ck('public_final_counts',ref['stages'][-1]['visible_counts']=={'balances':244,'flows':11163,'cumulative':122})
ck('five_late_is_idempotent',ref['stages'][3]['visible_counts']==ref['stages'][4]['visible_counts'])
for rel in ['output-review.json','base-forecast-source-native.json','independent-source-native.json']:
 d=json.loads((O/rel).read_text());ck('business_comparison:'+rel,d['status']=='pass')
observed=json.loads((E/'observed-native-result.json').read_text());ck('14_observed_author_not_model',observed['role']=='observed_author_not_model' and observed['model_calls']==0 and len(observed['stages'])==14 and all(s['reward']==1 for s in observed['stages']))
report={'status':'passed' if all(c['passed'] for c in checks) else 'needs_fix','check_count':len(checks),'checks':checks,'metadata_differences':differences,'public_input_files':len(ref['input_sha256']),'server_files':len(manifest),'model_calls':0,'new_native_runs':0,'limits':['Stage3 native note observed written but not confirmed read back; no read/use claim.','Original source API/projection/licence proof inherited separately.']}
(O/'portability-and-binding.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(report['status'],len(checks));print([c for c in checks if not c['passed']][:20])
