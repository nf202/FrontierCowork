"""Grader-side genuine Calc perturbations, retained full bytes by calc_evidence."""
from pathlib import Path
from openpyxl import load_workbook
from calc_evidence import retained_calc_dir,logged_run
def checks(stage):
 result=[]
 def ck(n,v):result.append({'name':'candidate:'+n,'passed':bool(v)})
 for mode in ['responsibility_ready','comparison_inputs'] if stage==3 else ['responsibility_ready']:
  w=load_workbook('/workspace/output/procurement.xlsx')
  if mode=='responsibility_ready':
   for i in range(2,w['Responsibilities'].max_row+1):w['Responsibilities'].cell(i,9,0 if i%2 else 1)
  else:
   pair=[w['Comparison'].cell(2,c).value for c in [2,3]]
   positions={w['Metrics'].cell(i,1).value:i for i in range(2,w['Metrics'].max_row+1)}
   w['Metrics'].cell(positions[pair[0]],2,125);w['Metrics'].cell(positions[pair[1]],2,375)
  with retained_calc_dir() as d:
   d=Path(d);w.save(d/'input.xlsx');w.close()
   r=logged_run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(d/'input.xlsx'),'--output',str(d/'output.xlsx')],capture_output=True,timeout=180)
   ck(mode+'_native_recalc',r.returncode==0 and (d/'output.xlsx').is_file())
   if r.returncode==0 and (d/'output.xlsx').is_file():
    v=load_workbook(d/'output.xlsx',data_only=True)
    if mode=='responsibility_ready':ck(mode+'_propagates',all(v['Responsibilities'].cell(i,10).value==(1 if i%2 else 0) for i in range(2,v['Responsibilities'].max_row+1)))
    else:ck(mode+'_propagates',[v['Comparison'].cell(2,c).value for c in [4,5,7,8]]==[125,375,250,3])
    v.close()
 return result
