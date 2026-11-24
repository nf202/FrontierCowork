from pathlib import Path
import os,sys,subprocess
import openpyxl
P=Path(__file__).parent;mode=os.environ.get('CB_CONTROL','reference');env=dict(os.environ)
new={'raw_missing_blank_valid','raw_missing_zero','summary_missing_blank'}
if mode in new:env['CB_CONTROL']='reference'
subprocess.run([sys.executable,str(P/'solve_original.py')],env=env,check=True)
if mode not in new:raise SystemExit()
out=Path(os.environ.get('CB_OUTPUT','/workspace/output'))/'analysis.xlsx';w=openpyxl.load_workbook(out);count=0
if mode in {'raw_missing_blank_valid','raw_missing_zero'}:
 s=w['Data'];heads={str(c.value).strip():c.column for c in s[1]}
 for row in range(2,s.max_row+1):
  if s.cell(row,heads['Year']).value==2024:
   for field in ['ICO known','ICO upheld full','ICO upheld part','ICO overturned']:
    c=s.cell(row,heads[field]);assert str(c.value).strip().casefold() in {'-','not reported','not available','unreported','n/a'}
    c.value=None if mode=='raw_missing_blank_valid'else 0;count+=1
 assert count==164
else:
 s=w['Summary']
 for row in s:
  if row[0].value=='ICO known outcomes 2024':row[1].value=None;count+=1
 assert count==1
w.save(out)
