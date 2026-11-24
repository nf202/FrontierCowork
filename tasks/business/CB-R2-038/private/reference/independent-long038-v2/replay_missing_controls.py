from pathlib import Path
import subprocess,json,shutil,hashlib
R=Path('/shared/CoworkBench/03_Business_Operations/_work')
W=R/'20261030-independent-long038-review-a1';W.mkdir(exist_ok=True)
T=R/'20261030-long038-v2-scorer-a2/CB-R2-038';N=R/'20261030-long038-v2-a1'
trial=next((N/'episodes/CB-R2-038-author/jobs/cb-r2-038-author').glob('CB-R2-038__*/result.json')).parent
cases=[('baseline6',6,None,1),('wrong_directory_initial_effort_dates',6,'directory',0),('allowed_dossiers_helper_column',8,'helper',1)]
results=[]
for label,s,mutation,expected in cases:
 d=W/label;shutil.copytree(trial/f'steps/stage-{s:02d}/artifacts',d/'artifacts');(d/'verifier').mkdir()
 im=json.loads((T/f'steps/stage-{s:02d}/tests/docker-compose.yaml').read_text())['services']['main']['image']
 if mutation=='directory':
  p=d/'artifacts/trusted-state/after.json';x=json.loads(p.read_text())
  for t in x['doctypes']['Task']:
   if t['subject'].startswith('B38 operations '):t.update(expected_time=999,exp_start_date='2020-01-01',exp_end_date='2020-01-02')
  p.write_text(json.dumps(x))
 if mutation=='helper':
  code="from openpyxl import load_workbook;p='/work/output/recall_relations.xlsx';w=load_workbook(p);w['Dossiers']['H1']='helper_note';w['Dossiers']['H2']='Optional working annotation';w.save(p)"
  subprocess.run(['docker','run','--rm','--network','none','--entrypoint','','-v',str(d/'artifacts/workspace')+':/work',im,'python3','-c',code],check=True)
  subprocess.run(['docker','run','--rm','--network','none','--entrypoint','','-v',str(d/'artifacts/workspace')+':/work',im,'python3','/opt/r50-office/native_calc.py','--input','/work/output/recall_relations.xlsx','--output','/work/output/recalc.xlsx'],stdout=(d/'recalc.log').open('w'),stderr=subprocess.STDOUT,check=True)
  (d/'artifacts/workspace/output/recalc.xlsx').replace(d/'artifacts/workspace/output/recall_relations.xlsx')
 p=subprocess.run(['docker','run','--rm','--network','none','--cpus','1','--memory','2g','-v',str(d/'artifacts/workspace')+':/workspace:ro','-v',str(d/'artifacts/trusted-state')+':/trusted-state:ro','-v',str(d/'verifier')+':/logs/verifier',im,'sh','/tests/test.sh'],stdout=(d/'stdout.log').open('w'),stderr=subprocess.STDOUT,timeout=300)
 ev=json.loads((d/'verifier/evaluation.json').read_text());row={'case':label,'stage':s,'image':im,'image_id':subprocess.check_output(['docker','inspect','--format','{{.Id}}',im],text=True).strip(),'expected':expected,'actual':ev['reward'],'exit':p.returncode,'failed':[x for x in ev['checks'] if not x['passed']]};results.append(row);(W/'summary.json').write_text(json.dumps(results,indent=2));print(json.dumps(row),flush=True)
files={str(p.relative_to(W)):hashlib.sha256(p.read_bytes()).hexdigest() for p in W.rglob('*') if p.is_file()};(W/'binding.json').write_text(json.dumps(files,indent=2))
