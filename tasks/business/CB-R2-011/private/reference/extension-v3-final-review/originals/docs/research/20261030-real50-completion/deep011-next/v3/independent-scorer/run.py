from pathlib import Path
import json,hashlib,subprocess,shutil
D=Path(__file__).resolve().parent;BASE=Path('/shared/CoworkBench/03_Business_Operations/_work/r2-011-extension-v3-20261031');T=BASE/'CB-R2-011';C=D/'gap-controls';C.mkdir(exist_ok=False);records=[]
cases=[(10,'helper_fixed',1),(10,'helper_dynamic',1),(10,'mixed_reverse',0),(10,'frozen_shares',0)]
for st,case,expected in cases:
 dest=C/f's{st}-{case}';shutil.copytree(BASE/f'native/author/steps/stage-{st:02}/artifacts',dest/'artifacts');v=dest/'verifier';v.mkdir();image=json.loads((T/f'steps/stage-{st:02}/tests/docker-compose.yaml').read_text())['services']['main']['image'];args=['docker','run','--rm','--network','none','--cpus','1','--memory','2g','-v',str(dest/'artifacts/workspace/output')+':/workspace/output','-v',str(dest/'artifacts/trusted-state')+':/trusted-state','-v',str(v)+':/logs/verifier','-v',str(D/'mutate.py')+':/control/mutate.py:ro',image]
 if case!='baseline':
  with (dest/'mutation.log').open('w') as f:subprocess.run(args+['python3','/control/mutate.py',case,str(st)],check=True,stdout=f,stderr=subprocess.STDOUT,timeout=120)
 with (dest/'verify.log').open('w') as f:subprocess.run(args+['sh','/tests/test.sh'],check=True,stdout=f,stderr=subprocess.STDOUT,timeout=300)
 r=json.loads((v/'evaluation.json').read_text());row={'case':dest.name,'expected':expected,'actual':r['reward'],'matches':r['reward']==expected,'failure_names':[c['name'] for c in r['checks'] if not c['passed']]};records.append(row);(C/'summary.json').write_text(json.dumps(records,indent=2)+'\n');print(json.dumps(row),flush=True)
(C/'complete.json').write_text(json.dumps({'controls':len(records),'all_expected':all(r['matches'] for r in records),'task_runtime_sha256':{str(p.relative_to(T)):hashlib.sha256(p.read_bytes()).hexdigest() for p in T.rglob('*') if p.is_file() and '__pycache__' not in p.parts}},indent=2)+'\n')
