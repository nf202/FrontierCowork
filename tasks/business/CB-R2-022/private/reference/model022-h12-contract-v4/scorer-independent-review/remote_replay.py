from pathlib import Path
import json,subprocess,hashlib
BASE=Path('/shared/CoworkBench/03_Business_Operations/_work');bases={'evidence-initial':BASE/'20261031-model022-contract-v4','evidence-recalc':BASE/'20261031-model022-contract-v4-recalc','evidence-colors':BASE/'20261031-model022-contract-v4-colors','evidence-inherit':BASE/'20261031-model022-contract-v4-inherit'};folders={'evidence-initial':'controls','evidence-recalc':'controls-recalc','evidence-colors':'controls-colors','evidence-inherit':'controls-inherit'};read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();rep={'checks':0,'issues':[],'image_payloads':[],'replays':[]}
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
rows={}
for e,b in bases.items():
 for row in read(b/folders[e]/'results.json'):
  if row.get('matched') and row.get('readonly_unchanged') and row.get('original_unchanged'):rows[row['case']]=(b,folders[e],row)
for stage in range(1,7):
 b,f,row=rows[f'model{stage}'];ctx=b/f"{'candidate-recalc' if stage<=2 else 'candidate'}/CB-R2-022/steps/stage-{stage:02}/tests";expected={}
 for line in (ctx/'context.sha256').read_text().splitlines():h,n=line.split(None,1);expected[n.lstrip('*')]=h
 command="from pathlib import Path;import hashlib,json;p=Path('/tests');print(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file()}))"
 actual=json.loads(subprocess.check_output(['docker','run','--rm','--network','none','--pull','never','--entrypoint','python3',row['image_id'],'-c',command],timeout=60))
 for n,h in expected.items():ck(actual.get(n)==h,f'image{stage}:{n}')
 rep['image_payloads'].append({'stage':stage,'image_id':row['image_id'],'context_sha256':sha(ctx/'context.sha256'),'files':actual})
dest=bases['evidence-recalc']/'independent-controls-v4';dest.mkdir(exist_ok=True)
for name in ['model1','model2','model6','wrong_note','wrong_point_color','freeze_bridge_included','freeze_membership_common']:
 b,f,row=rows[name];source=b/f/name;out=dest/name;out.mkdir(exist_ok=True);before={str(p.relative_to(source/'output')):sha(p) for p in (source/'output').rglob('*') if p.is_file()}
 run=subprocess.run(['docker','run','--rm','--network','none','--pull','never','--user','0','--cpus','2','--memory','4g','-v',str(source/'output')+':/workspace/output:ro','-v',str(source/'trusted-state')+':/trusted-state:ro','-v',str(out)+':/logs/verifier',row['image_id'],'sh','/tests/test.sh'],capture_output=True,text=True,timeout=900)
 (out/'stdout.log').write_text(run.stdout+run.stderr);ev=read(out/'evaluation.json');score=ev.get('reward',int(ev.get('strict_pass',False)));ck(run.returncode==0 and score==row['expected'],name+':score');ck(before=={str(p.relative_to(source/'output')):sha(p) for p in (source/'output').rglob('*') if p.is_file()},name+':unchanged');rep['replays'].append({'case':name,'image_id':row['image_id'],'expected':row['expected'],'actual':score,'failed':[c for c in ev['checks'] if not c['passed']],'source_sha256':before,'evaluation_sha256':sha(out/'evaluation.json')})
rep.update(status='pass' if not rep['issues'] else 'needs_fix',model_calls=0,new_resets=0);(dest/'result.json').write_text(json.dumps(rep,indent=2));print(json.dumps(rep))
