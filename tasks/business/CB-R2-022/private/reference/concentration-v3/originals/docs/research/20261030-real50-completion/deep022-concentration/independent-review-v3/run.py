from pathlib import Path
import hashlib,json,shutil,subprocess
W=Path(__file__).resolve().parent;OLD=Path('/shared/CoworkBench/03_Business_Operations/_work/20261031-root022-concentration-v1');O=W/'controls';O.mkdir(exist_ok=False)
trial=next((OLD/'episodes/CB-R2-022-author/jobs/cb-r2-022-author').glob('CB-R2-022__*'));assert json.loads((trial/'result.json').read_text())['finished_at'];S=trial/'steps/stage-06/artifacts';T=W/'tests';image=json.loads((T/'docker-compose.yaml').read_text())['services']['main']['image'];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();files=lambda p:{str(f.relative_to(p)):sha(f) for f in p.rglob('*') if f.is_file()}
# Native Harbor cleanup may remove its verifier tag after a finished episode.
# Build the exact sealed context under a dedicated control tag and pin its ID.
control_tag=image+'-independent'
with (W/'control-image-build.log').open('w') as log:
 subprocess.run(['docker','build','--network','none','-t',control_tag,str(T)],stdout=log,stderr=subprocess.STDOUT,check=True)
image=json.loads(subprocess.check_output(['docker','image','inspect',control_tag]))[0]['Id']
(W/'control-image-binding.json').write_text(json.dumps({'source_context_sha256':files(T),'tag':control_tag,'image_id':image},indent=2)+'\n')
cases=[('baseline',1),('equivalent_decomposition_independent',1),('freeze_other_alias_counts',0),('freeze_other_scope_flags',0),('freeze_equal_june_counts_independent',0)]
results=[]
for kind,expected in cases:
 d=O/kind;d.mkdir();(d/'verifier').mkdir();original=files(S);shutil.copytree(S/'workspace/output',d/'output');shutil.copytree(S/'trusted-state',d/'trusted-state')
 if kind!='baseline':
  with (d/'mutation.log').open('w') as log:subprocess.run(['docker','run','--rm','--network','none','--user','0','--entrypoint','','-v',str(d)+':/case','-v',str(W/'mutate.py')+':/mutate.py:ro',image,'python3','/mutate.py',kind],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=180)
 before=files(d/'output');native=files(d/'trusted-state')
 with (d/'scoring.log').open('w') as log:r=subprocess.run(['docker','run','--rm','--network','none','--user','0','--cpus','2','--memory','4g','-v',str(d/'output')+':/workspace/output:ro','-v',str(d/'trusted-state')+':/trusted-state:ro','-v',str(d/'verifier')+':/logs/verifier',image,'sh','/tests/test.sh'],stdout=log,stderr=subprocess.STDOUT,timeout=900)
 ev=json.loads((d/'verifier/evaluation.json').read_text());row={'case':kind,'expected':expected,'actual':ev['reward'],'matched':r.returncode==0 and ev['reward']==expected,'failures':[x['name'] for x in ev['checks'] if not x['passed']],'readonly_unchanged':before==files(d/'output') and native==files(d/'trusted-state'),'original_unchanged':original==files(S),'input_sha256':{'output':before,'trusted-state':native},'image':image};results.append(row);(O/'results.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps({k:v for k,v in row.items() if k not in ['input_sha256','failures']}),flush=True);assert row['readonly_unchanged'] and row['original_unchanged']
(O/'complete.json').write_text(json.dumps({'cases':len(results),'all_expected':all(r['matched'] for r in results),'fresh_resets':0,'model_calls':0},indent=2)+'\n')
