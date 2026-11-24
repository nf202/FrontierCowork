from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,subprocess,hashlib
W=Path('/shared/CoworkBench/03_Business_Operations/_work/20261031-model016-policy-v5')
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inventory=lambda p:{str(f.relative_to(p)):sha(f) for f in p.rglob('*') if f.is_file()}
rows={v['case']:v for v in read(W/'controls/results.json')}
D=W/'independent-controls-v5';D.mkdir(exist_ok=True)
binding=read(W/'image-binding.json');image=binding['new']['image_id']
ctx=W/'candidate/CB-R2-016/steps/stage-03/tests'
expected={}
for line in (ctx/'context.sha256').read_text().splitlines():
    digest,name=line.split(None,1);expected[name.lstrip('*')]=digest
code="from pathlib import Path;import hashlib,json;p=Path('/tests');print(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file()}))"
actual=json.loads(subprocess.check_output(['docker','run','--rm','--network','none','--pull','never','--entrypoint','python3',image,'-c',code],timeout=60))
assert all(actual.get(n)==d for n,d in expected.items())
assert inventory(ctx)==binding['new']['context_sha256']
def run(name):
    r=rows[name];source=W/'controls'/name;out=D/name;out.mkdir(exist_ok=True)
    assert r['image_id']==image
    before=inventory(source/'output');assert before==r['submitted_sha256']
    original=Path(r['source_path']);assert inventory(original)==r['source_sha256']
    process=subprocess.run(['docker','run','--rm','--network','none','--pull','never','--user','0','--cpus','2','--memory','4g',
        '-v',str(source/'output')+':/workspace/output:ro','-v',str(source/'trusted-state')+':/trusted-state:ro',
        '-v',str(out)+':/logs/verifier',image,'sh','/tests/test.sh'],capture_output=True,text=True,timeout=900)
    (out/'stdout.log').write_text(process.stdout+process.stderr)
    ev=read(out/'evaluation.json');score=ev.get('reward',int(ev.get('strict_pass',False)))
    assert process.returncode==0 and score==r['expected'],name
    assert inventory(source/'output')==before and inventory(original)==r['source_sha256'],name
    answer={'case':name,'image_id':image,'expected':r['expected'],'actual':score,'checks':len(ev['checks']),
        'failed':[c for c in ev['checks'] if not c['passed']],'source_sha256':before,'evaluation_sha256':sha(out/'evaluation.json'),
        'original_unchanged':True,'submitted_unchanged':True}
    print(json.dumps({k:v for k,v in answer.items() if k not in ['failed','source_sha256']}),flush=True)
    return answer
with ThreadPoolExecutor(max_workers=2) as pool:
    results=list(pool.map(run,['model3','freeze_scope','freeze_threshold','freeze_selected_totals','wrong_source','wrong_note','equivalent_helper']))
report={'status':'pass','replays':results,'image_payload':actual,'context_sha256':sha(ctx/'context.sha256'),'image_id':image,
        'context_inventory':inventory(ctx),'new_model_calls':0,'new_resets':0}
(D/'result.json').write_text(json.dumps(report,indent=2)+'\n')
print('INDEPENDENT_REPLAY_COMPLETE',flush=True)
