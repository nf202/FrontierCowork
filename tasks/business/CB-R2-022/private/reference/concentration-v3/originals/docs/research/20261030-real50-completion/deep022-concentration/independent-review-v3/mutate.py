from pathlib import Path
from openpyxl import load_workbook
import csv,json,hashlib,sys,shutil,subprocess
O=Path('/case/output');V=Path('/case/trusted-state');kind=sys.argv[1];p=O/'concentration.xlsx';w=load_workbook(p);cached=load_workbook(p,data_only=True);sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def freeze(sh,cols):
 for row in w[sh].iter_rows(min_row=2):
  for col in cols:w[sh].cell(row[0].row,col,cached[sh].cell(row[0].row,col).value)
if kind=='equivalent_decomposition_independent':
 for i in range(2,w['ShareBridge'].max_row+1):w['ShareBridge'].cell(i,11,f'=(E{i}*(F{i}-G{i}))/(G{i}*F{i})')
elif kind=='freeze_other_alias_counts':
 for i in range(2,w['Panel'].max_row+1):
  if w['Panel'].cell(i,1).value!='SUP-0114':w['Panel'].cell(i,3,cached['Panel'].cell(i,3).value)
 for i in range(2,w['Membership'].max_row+1):
  if w['Membership'].cell(i,1).value!='SUP-0114':
   for col in [2,3,4,5]:w['Membership'].cell(i,col,cached['Membership'].cell(i,col).value)
elif kind=='freeze_other_scope_flags':
 stable=sorted(r[0] for r in cached['Membership'].iter_rows(min_row=2,values_only=True) if r[4]==1);target=next(a for a in stable if a!='SUP-0114')
 for i in range(2,w['ShareBridge'].max_row+1):
  if w['ShareBridge'].cell(i,1).value=='sensitivity' and w['ShareBridge'].cell(i,2).value not in ['SUP-0114',target]:w['ShareBridge'].cell(i,3,cached['ShareBridge'].cell(i,3).value)
elif kind=='freeze_equal_june_counts_independent':
 selected={r[0] for r in cached['Membership'].iter_rows(min_row=2,values_only=True) if r[1]==r[2]==r[3]==1}
 assert len(selected)==19
 for i in range(2,w['Membership'].max_row+1):
  if w['Membership'].cell(i,1).value in selected:w['Membership'].cell(i,3,1)
 for i in range(2,w['Panel'].max_row+1):
  if w['Panel'].cell(i,1).value in selected and w['Panel'].cell(i,2).value=='2026-06':w['Panel'].cell(i,3,1)
else:raise ValueError(kind)

w.save(p);temp=O/'recalc.xlsx';subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(p),'--output',str(temp)],check=True,capture_output=True);temp.replace(p);w=load_workbook(p,data_only=True)
counts={'Panel':7,'Full':9,'Membership':7,'Cohort':10,'Sensitivity':10,'ShareBridge':13}
with (O/'concentration.csv').open('w') as f:
 out=csv.writer(f);out.writerow(['sheet','key','column','value'])
 for sh,cols in counts.items():
  for row in w[sh].iter_rows(min_row=2,max_col=cols,values_only=True):
   key='|'.join(map(str,row[:2])) if sh in ['Panel','ShareBridge'] else str(row[0])
   for col,value in enumerate(row,1):
    if value is not None and value!='' and not (kind=='missing_export' and sh=='Membership' and col==7):out.writerow([sh,key,col,value])
s=json.loads((O/'concentration_state.json').read_text());s['current_workbook_sha256']=sha(p);(O/'concentration_state.json').write_text(json.dumps(s,indent=2)+'\n')
for n in ['concentration.xlsx','concentration.csv','concentration_state.json','concentration_handoff.md']:shutil.copy2(O/n,O/'concentration_archive/stage-06'/n)
snapshot={'output_sha256':{str(f.relative_to(O)):sha(f) for f in O.rglob('*') if f.is_file()}}
for n in ['after.json','stage-6.json']:(V/n).write_text(json.dumps(snapshot,sort_keys=True)+'\n')
