"""Replay actual sealed scoring images against immutable native witnesses."""
from pathlib import Path
import hashlib,json,shutil,subprocess
D=Path(__file__).resolve().parent;W=Path('/shared/CoworkBench/03_Business_Operations/_work/20261031-root006-lineage-v2');O=D/'controls';O.mkdir(exist_ok=False)
root=next((W/'episodes/CB-R2-006-author/jobs/cb-r2-006-author').glob('CB-R2-006__*/steps'))
images={};results=[];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for stage in [10]:
    tests=Path('/shared/CoworkBench/03_Business_Operations/_work/20261031-root006-scorer-v4')/f'CB-R2-006/steps/stage-{stage:02}/tests'
    image=json.loads((tests/'docker-compose.yaml').read_text())['services']['main']['image']+'-independent-v4' 
    with (O/f'build-{stage}.log').open('w') as out:subprocess.run(['docker','build','--network','none','-t',image,str(tests)],stdout=out,stderr=subprocess.STDOUT,check=True,timeout=300)
    images[stage]=image
cases=[('baseline',10,None,1)]+[(n,10,n,e) for n,e in [('equivalent_signed',1),('direct_date_monthly',1),('ignore_selected_positive_quantity',0),('freeze_february_row_count',0)]]
for name,stage,mutation,expected in cases:
    d=O/name;d.mkdir();(d/'verifier').mkdir()
    source=root/f'stage-{stage:02}/artifacts/workspace/output';trusted=root/f'stage-{stage:02}/artifacts/trusted-state'
    hashes={str(p.relative_to(source)):sha(p) for p in source.rglob('*') if p.is_file()}
    shutil.copytree(source,d/'output');shutil.copytree(trusted,d/'trusted-state')
    if mutation:
        with (d/'mutation.log').open('w') as stream:
            subprocess.run(['docker','run','--rm','--user','0','--network','none','--entrypoint','',
                '-v',str(d)+':/case','-v',str(D/'mutate.py')+':/mutate.py:ro',images[stage],
                'python3','/mutate.py',mutation,str(stage)],stdout=stream,stderr=subprocess.STDOUT,check=True,timeout=180)
    before={str(p.relative_to(d/'output')):sha(p) for p in (d/'output').rglob('*') if p.is_file()}
    with (d/'scoring.log').open('w') as stream:
        run=subprocess.run(['docker','run','--rm','--user','0','--network','none','--cpus','2','--memory','4g',
            '-v',str(d/'output')+':/workspace/output:ro','-v',str(d/'trusted-state')+':/trusted-state:ro',
            '-v',str(d/'verifier')+':/logs/verifier',images[stage],'sh','/tests/test.sh'],stdout=stream,stderr=subprocess.STDOUT,timeout=900)
    ev=json.loads((d/'verifier/evaluation.json').read_text())
    row={'case':name,'stage':stage,'expected':expected,'actual':ev['reward'],'matched':run.returncode==0 and ev['reward']==expected,
         'readonly_unchanged':before=={str(p.relative_to(d/'output')):sha(p) for p in (d/'output').rglob('*') if p.is_file()},
         'original_unchanged':hashes=={str(p.relative_to(source)):sha(p) for p in source.rglob('*') if p.is_file()},
         'failed':[c for c in ev['checks'] if not c['passed']],'image':images[stage],'output_sha256':before}
    results.append(row);(O/'results.json').write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps({k:row[k] for k in ['case','expected','actual','matched','failed']}),flush=True)
    assert row['readonly_unchanged'] and row['original_unchanged']
(O/'complete.json').write_text(json.dumps({'cases':len(results),'all_expected':all(r['matched'] for r in results),'external_model_calls':0},indent=2)+'\n')
