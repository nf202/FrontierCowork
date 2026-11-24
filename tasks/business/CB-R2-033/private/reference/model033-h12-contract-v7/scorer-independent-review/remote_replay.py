from pathlib import Path
import json,hashlib,subprocess
W=Path('/shared/CoworkBench/03_Business_Operations/_work/20261031-model033-contract-v7');rows=json.loads((W/'controls/results.json').read_text());dest=W/'independent-controls';dest.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();rep={'checks':0,'issues':[],'image_payloads':[],'replays':[]}
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
for st in range(7,15):
 row=next(r for r in rows if r['case']==f'model{st}');ctx=W/f'candidate/CB-R2-033/steps/stage-{st:02}/tests';expected={}
 for line in (ctx/'context.sha256').read_text().splitlines():h,n=line.split(None,1);expected[n.lstrip('*')]=h
 command="from pathlib import Path;import hashlib,json;p=Path('/tests');print(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file()}))"
 actual=json.loads(subprocess.check_output(['docker','run','--rm','--network','none','--pull','never','--entrypoint','python3',row['image_id'],'-c',command],timeout=60))
 for n,h in expected.items():ck(actual.get(n)==h,f'image{st}:{n}')
 rep['image_payloads'].append({'stage':st,'image_id':row['image_id'],'context_sha256':sha(ctx/'context.sha256'),'files':actual})
for name in ['model10','model14','freeze_sensitivity_mae','change_human']:
 row=next(r for r in rows if r['case']==name);source=W/'controls'/name;out=dest/name;out.mkdir(exist_ok=True);before={str(p.relative_to(source/'output')):sha(p) for p in (source/'output').rglob('*') if p.is_file()}
 run=subprocess.run(['docker','run','--rm','--network','none','--pull','never','--user','0','--cpus','2','--memory','4g','-v',str(source/'output')+':/workspace/output:ro','-v',str(source/'trusted-state')+':/trusted-state:ro','-v',str(out)+':/logs/verifier',row['image_id'],'sh','/tests/test.sh'],capture_output=True,text=True,timeout=900)
 (out/'stdout.log').write_text(run.stdout+run.stderr);ev=json.loads((out/'evaluation.json').read_text());ck(run.returncode==0 and ev['reward']==row['expected'],name+':reward');ck(before=={str(p.relative_to(source/'output')):sha(p) for p in (source/'output').rglob('*') if p.is_file()},name+':unchanged');rep['replays'].append({'case':name,'image_id':row['image_id'],'expected':row['expected'],'actual':ev['reward'],'failures':[c for c in ev['checks'] if not c['passed']],'source_sha256':before,'evaluation_sha256':sha(out/'evaluation.json')})
rep.update(status='pass' if not rep['issues'] else 'needs_fix',model_calls=0,fresh_resets=0);(dest/'independent-results.json').write_text(json.dumps(rep,indent=2));print(json.dumps(rep))
