from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,subprocess,hashlib
W=Path('/shared/CoworkBench/03_Business_Operations/_work/20261031-root040-contingency-controls-v2-retry')
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();inventory=lambda p:{str(f.relative_to(p)):sha(f) for f in p.rglob('*') if f.is_file()}
D=W/'independent-controls-v2';D.mkdir(exist_ok=True);rows={}
for subset in ['ready','final']:
 for row in read(W/f'controls-{subset}/results.json'):rows[row['case']]=(subset,row)
assert len(rows)==38
source_bindings=[]
for name,(subset,row) in rows.items():
 source=Path(row['source_path']);actual=inventory(source);assert actual==row['source_sha256'],name
 source_bindings.append({'case':name,'path':str(source),'source_sha256':actual})
images={};payloads=[]
for stage in range(10,15):
 row=rows[f'author{stage}'][1];image=row['image_id'];images[stage]=image;ctx=W/f'scorer-v2/CB-R2-040/steps/stage-{stage:02}/tests'
 expected={}
 for line in (ctx/'context.sha256').read_text().splitlines():
  digest,name=line.split(None,1);expected[name.lstrip('*')]=digest
 code="from pathlib import Path;import hashlib,json;p=Path('/tests');print(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file()}))"
 actual=json.loads(subprocess.check_output(['docker','run','--rm','--network','none','--pull','never','--entrypoint','python3',image,'-c',code],timeout=60))
 assert all(actual.get(n)==d for n,d in expected.items())
 payloads.append({'stage':stage,'image_id':image,'files':actual,'context_sha256':sha(ctx/'context.sha256')})
def run(name):
 subset,row=rows[name];source=W/f'controls-{subset}'/name;out=D/name;out.mkdir(exist_ok=True);image=row['image_id']
 before=inventory(source/'output');assert before==row['submitted_sha256']
 process=subprocess.run(['docker','run','--rm','--network','none','--pull','never','--user','0','--cpus','2','--memory','4g','-v',str(source/'output')+':/workspace/output:ro','-v',str(source/'trusted-state')+':/trusted-state:ro','-v',str(out)+':/logs/verifier',image,'sh','/tests/test.sh'],capture_output=True,text=True,timeout=900)
 (out/'stdout.log').write_text(process.stdout+process.stderr);ev=read(out/'evaluation.json');score=ev['reward']
 assert process.returncode==0 and score==row['expected'],name
 assert inventory(source/'output')==before and inventory(Path(row['source_path']))==row['source_sha256'],name
 result={'case':name,'stage':row['stage'],'image_id':image,'expected':row['expected'],'actual':score,'checks':len(ev['checks']),'failed':[c for c in ev['checks'] if not c['passed']],'evaluation_sha256':sha(out/'evaluation.json'),'submitted_sha256':before,'original_unchanged':True,'submitted_unchanged':True}
 print(json.dumps({k:v for k,v in result.items() if k not in ['failed','submitted_sha256']}),flush=True);return result
with ThreadPoolExecutor(max_workers=2) as pool:
 results=list(pool.map(run,['author10','author11','author12','author13','author14','hindsight_as_shared','change_commitment','freeze_movement','append_api_history','alter_api_history']))
report={'status':'pass','replays':results,'image_payloads':payloads,'source_bindings':source_bindings,'model_calls':0,'new_resets':0}
(D/'result.json').write_text(json.dumps(report,indent=2)+'\n');print('INDEPENDENT_REPLAY_COMPLETE',flush=True)
