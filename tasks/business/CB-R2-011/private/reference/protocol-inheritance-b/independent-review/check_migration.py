"""Read-only six-task step-only migration review, no model/native runs."""
import hashlib,json,tomllib
from pathlib import Path
R=Path.cwd();O=Path(__file__).resolve().parent;N=R/'docs/research/20261101-real50-standard-v2';B=R/'bench/business-real50-v2';batch=B/'construction/candidates/standard-v2-step-only-batch-b';summary=json.loads((N/'protocol-migrations/standard-v2-step-only-batch-b.json').read_text());checks=[];tasks=[]
def ck(n,v):checks.append(dict(name=n,passed=bool(v)))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def strip_agent_timeouts(x,path=()):
 if isinstance(x,dict):return {k:strip_agent_timeouts(v,path+(k,)) for k,v in x.items() if not(k=='timeout_sec' and path and path[-1]=='agent')}
 if isinstance(x,list):return [strip_agent_timeouts(v,path) for v in x]
 return x
for item in summary:
 tid=item['task_id'];old=B/'tasks'/tid;new=batch/tid;receipt=json.loads((batch/(tid+'-protocol-migration.json')).read_text());ck(tid+':source_bound',Path(receipt['source_task'])==old)
 unchanged=[];metadata_changes=[]
 for rel,binding in receipt['files'].items():
  ck(tid+':before:'+rel,(old/rel).exists() and sha(old/rel)==binding['before'])
  ck(tid+':after:'+rel,(new/rel).exists() and sha(new/rel)==binding['after'])
  if rel not in ['task.toml','task.json','review.md','reset_report.json','release_manifest.json']:
   ck(tid+':business_unchanged:'+rel,binding['before']==binding['after']);unchanged.append(rel)
 ck(tid+':business_file_count',len(unchanged)==item['unchanged_business_files'])
 oldtoml=tomllib.loads((old/'task.toml').read_text());newtoml=tomllib.loads((new/'task.toml').read_text());ck(tid+':only_agent_total_timeout_removed',strip_agent_timeouts(oldtoml)==newtoml)
 removed=[oldtoml.get('agent',{})]+[s.get('agent',{}) for s in oldtoml.get('steps',[])];ck(tid+':removed_timeout_count',sum('timeout_sec' in s for s in removed)==len(receipt['removed'])==item['removed_total_timeouts']);ck(tid+':retained_verifier_timeouts',all('timeout_sec' in s.get('verifier',{}) for s in newtoml.get('steps',[])))
 m=json.loads((new/'task.json').read_text());oldmeta=json.loads((old/'task.json').read_text());ck(tid+':no_current_results',m['current_version_model_runs']==0 and m['validation']['current_version_model_runs']==0 and m['validation']['current_h13_native_runs']==0 and m['model_measurement']=='not_run_under_h13');ck(tid+':features_not_promoted',m['features_accepted']==[] and m['cross_resource_claim'] is False and m['long_horizon_claim'] is False and m['long_horizon_accepted'] is False);ck(tid+':history_features_preserved',m['historical_features_accepted']==oldmeta.get('features_accepted',[]))
 if 'validation' in oldmeta:ck(tid+':historical_validation_exact',m.get('historical_validation')==oldmeta['validation'])
 for name in ['task.json','review.md','reset_report.json','release_manifest.json']:ck(tid+':old_metadata_preserved:'+name,sha(old/name)==sha(new/'private/reference/pre-step-only'/name))
 reset=json.loads((new/'reset_report.json').read_text());ck(tid+':no_new_resets',reset['new_resets']==0 and reset['new_model_runs']==0)
 manifest=json.loads((new/'release_manifest.json').read_text())['sha256'];actual={str(p.relative_to(new)):sha(p) for p in new.rglob('*') if p.is_file() and p.name!='release_manifest.json'};ck(tid+':manifest_complete',set(actual)==set(manifest))
 for rel,h in manifest.items():ck(tid+':manifest:'+rel,actual.get(rel)==h)
 # Existing reference/validation bytes remain local, rather than links into a removed predecessor.
 reference_files=[rel for rel in unchanged if rel.startswith('private/reference/')];solution_files=[rel for rel in unchanged if rel.startswith('solution/')];tests=[rel for rel in unchanged if '/tests/' in rel or rel.startswith('tests/')]
 ck(tid+':reference_solution_verifier_retained',bool(reference_files) and bool(solution_files) and bool(tests))
 tasks.append(dict(task_id=tid,unchanged_business_files=len(unchanged),removed_agent_total_timeouts=len(receipt['removed']),reference_files=len(reference_files),solution_files=len(solution_files),verifier_files=len(tests),manifest_entries=len(manifest),new_model_runs=0,new_native_runs=0))
ck('six_expected_ids',[t['task_id'] for t in tasks]==['CB-R2-001','CB-R2-002','CB-R2-004','CB-R2-009','CB-R2-011','CB-R2-014']);ck('6504businessfiles',sum(t['unchanged_business_files'] for t in tasks)==6504);ck('31agent_timeouts_removed',sum(t['removed_agent_total_timeouts'] for t in tasks)==31)
r=dict(status='accepted_with_conditions' if all(c['passed'] for c in checks) else 'needs_fix',check_count=len(checks),checks=checks,tasks=tasks,scope='Protocol/content inheritance only. Unchanged predecessor reference and native feasibility can be inherited; performance/duration/feature acceptance under new runner cannot.',current_model_runs=0,new_native_runs=0,resource_claim='All6explicitlyexcludedfromten-resourceclaims; portfolio25–35targetstillrequiresactualevidencefromatleast25tasks,notcandidatepoolsize.')
(O/'review.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'],len(checks));print([c for c in checks if not c['passed']][:20])
