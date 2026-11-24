"""Independent native Calc probe of source-vs-case assignment dependency; copies only."""
from pathlib import Path
import json,hashlib,subprocess,shutil
r=Path('/shared/CoworkBench/03_Business_Operations/_work/real50v2-20261030-astra006-lineage-v4-h11-serial1');w=Path('/shared/CoworkBench/03_Business_Operations/_work/independent006-counts-20261031-v2');w.mkdir(exist_ok=False);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();out=[]
code='''from pathlib import Path
import sys,json,subprocess
from openpyxl import load_workbook
p=Path('/case');w=load_workbook(p/'original.xlsx');mode=sys.argv[1]
ci=next(i for i in range(2,w['Cases'].max_row+1) if str(w['Cases'].cell(i,1).value)=='129739')
si=next(i for i in range(2,w['Source'].max_row+1) if str(w['Source'].cell(i,8).value)=='129739')
# Columns of Source inspected from actual original workbook below; use headers for primitive mapping.
headers=[x.value for x in w['Source'][1]];custcol=headers.index('CustomerID')+1;rowcol=headers.index('source_row')+1
si=next(i for i in range(2,w['Source'].max_row+1) if str(w['Source'].cell(i,rowcol).value)=='129739')
if mode=='cases_only':
 for i in range(2,w['Cases'].max_row+1):w['Cases'].cell(i,7,'unmatched')
 w['Cases'].cell(ci,2,'12346')
if mode=='source_only':w['Source'].cell(si,custcol,'12346')
w.save(p/'probe.xlsx');(p/'recalc').mkdir()
subprocess.run(['libreoffice','-env:UserInstallation=file:///tmp/independent006counts','--headless','--convert-to','xlsx','--outdir',str(p/'recalc'),str(p/'probe.xlsx')],check=True,capture_output=True,timeout=60)
b=load_workbook(p/'recalc/probe.xlsx',data_only=True);h=[c.value for c in b['CustomerCoverage'][1]];rows={str(r[0]):dict(zip(h,r)) for r in b['CustomerCoverage'].iter_rows(min_row=2,values_only=True)}
(p/'result.json').write_text(json.dumps({'mode':mode,'customers':{k:rows[k] for k in ['12346','12352']}},indent=2))
'''
# Remove positional assumption before executing; header lookup is authoritative.
code=code.replace("si=next(i for i in range(2,w['Source'].max_row+1) if str(w['Source'].cell(i,8).value)=='129739')\n",'')
(w/'probe.py').write_text(code)
for stage in [6,10]:
 original=next(r.glob(f'jobs/*/*/steps/stage-{stage:02}/artifacts/workspace/output/return_review.xlsx'));initial=sha(original);image='coworkbench/r50-office:20261027-amd64'
 for mode in ['baseline','cases_only','source_only']:
  case=w/f'{stage}-{mode}';case.mkdir();shutil.copy2(original,case/'original.xlsx')
  run=subprocess.run(['docker','run','--rm','--network','none','--user','0','--entrypoint','','-v',str(case)+':/case','-v',str(w/'probe.py')+':/probe.py:ro',image,'python3','/probe.py',mode],capture_output=True,text=True,timeout=120)
  (case/'run.log').write_text(run.stdout+run.stderr);assert run.returncode==0,(stage,mode,run.stderr[-1500:]);res=json.loads((case/'result.json').read_text());res.update(stage=stage,image=image,original_sha256=initial,original_unchanged=sha(original)==initial);out.append(res)
(w/'results.json').write_text(json.dumps(out,indent=2));print(json.dumps({'results':out,'files_sha256':{str(p.relative_to(w)):sha(p) for p in w.rglob('*') if p.is_file()},'model_calls':0}))
