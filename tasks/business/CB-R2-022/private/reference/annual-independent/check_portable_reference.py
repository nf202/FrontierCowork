"""Run portable reference outside repository with only the twelve input CSVs."""
from pathlib import Path
import ast,hashlib,json,shutil,subprocess,sys,tempfile
W=Path(__file__).resolve().parent;script=W/'portable_reference.py';task=Path('bench/business-real50-v2/construction/candidates/standard-v2-annual022-v6/CB-R2-022').resolve();old=W.parent/'independent-review-v5/independent-reference.json';source=Path('steps/stage-07/workdir/annual-sources');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();checks=[]
def ck(n,v):checks.append({'name':n,'passed':bool(v)})
result=W/'portable-reference.json'
r=subprocess.run([sys.executable,str(script),'--task',str(task),'--output',str(result)],capture_output=True,text=True,check=True)
a=json.loads(result.read_text());b=json.loads(old.read_text())
for key in ['rows','services','months','stage_references']:ck('accepted-reference-exact:'+key,a[key]==b[key])
for p in a['source_files']:
 oldfile=next(x for x in b['source_files'] if Path(x['file']).name==Path(p['file']).name)
 ck('source-binding:'+p['file'],p['sha256']==oldfile['sha256'] and p['rows']==oldfile['rows'] and p['month']==oldfile['month'] and p['source_id']==oldfile['source_id'])
with tempfile.TemporaryDirectory(prefix='cb022-portable-') as t:
 root=Path(t).resolve();portable=root/'tools/reference.py';portable.parent.mkdir();shutil.copyfile(script,portable)
 dest=root/'dataset with spaces/CB-R2-022';(dest/source).mkdir(parents=True)
 for p in (task/source).glob('*.csv'):shutil.copyfile(p,dest/source/p.name)
 cwd=root/'unrelated working directory';cwd.mkdir();output=root/'results/reference.json'
 env={'PATH':'/usr/bin:/bin','LANG':'en_US.UTF-8'}
 r=subprocess.run([sys.executable,'-I',str(portable),'--task',str(dest),'--output',str(output)],cwd=cwd,env=env,capture_output=True,text=True)
 ck('relocated-cli-exit',r.returncode==0)
 ck('relocated-identical-json',r.returncode==0 and output.read_bytes()==result.read_bytes())
 ck('task-only-source-files',len([p for p in dest.rglob('*') if p.is_file()])==12)
 # Missing input must fail rather than fabricate a month or silently shorten the window.
 missing=dest/source/'spend-2025-08.csv';backup=missing.read_bytes();missing.unlink()
 r=subprocess.run([sys.executable,'-I',str(portable),'--task',str(dest),'--output',str(root/'bad-missing.json')],cwd=cwd,env=env,capture_output=True,text=True)
 ck('reject-missing-month',r.returncode!=0 and not (root/'bad-missing.json').exists())
 missing.write_bytes(backup)
 # Duplicate source row identity must not silently double count.
 with missing.open('a') as f:f.write(backup.decode().splitlines()[1]+'\n')
 r=subprocess.run([sys.executable,'-I',str(portable),'--task',str(dest),'--output',str(root/'bad-duplicate.json')],cwd=cwd,env=env,capture_output=True,text=True)
 ck('reject-duplicate-source',r.returncode!=0 and not (root/'bad-duplicate.json').exists())
imports=[]
for node in ast.walk(ast.parse(script.read_text())):
 if isinstance(node,ast.Import):imports.extend(n.name for n in node.names)
 if isinstance(node,ast.ImportFrom):imports.append(node.module)
ck('stdlib-only-imports',set(imports)<={'argparse','csv','hashlib','json','sqlite3','decimal','fractions','pathlib'})
ck('no-repository-history-paths',all(x not in script.read_text() for x in ['/Users/','docs/research/','independent-review-v5','bench/business-real50-v2','evaluate.py','solve.py']))
def leaves(obj):
 if isinstance(obj,dict):return sum(leaves(x) for x in obj.values())
 if isinstance(obj,list):return sum(leaves(x) for x in obj)
 return 1
report={'status':'pass' if all(c['passed'] for c in checks) else 'needs_fix','checks':checks,'exact_stage_reference_scalar_values':leaves(a['stage_references']),'input_files':12,'rows':a['rows'],'services':len(a['services']),'months':len(a['months']),'source_reference_sha256':sha(old),'portable_script_sha256':sha(script),'portable_reference_sha256':sha(result),'verification_script_sha256':sha(Path(__file__)),'relocation':'Script and task copied outside repository; task contained only12 source CSVs; Python isolated mode, unrelated cwd with spaces and minimal environment. No author/grader imports or historic file dependency.','negative_cases':['missing publication month','duplicate source identity']}
(W/'portable-reference-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'status':report['status'],'checks':len(checks),'scalar_values':report['exact_stage_reference_scalar_values'],'sha256':sha(script),'failures':[c for c in checks if not c['passed']]}))
