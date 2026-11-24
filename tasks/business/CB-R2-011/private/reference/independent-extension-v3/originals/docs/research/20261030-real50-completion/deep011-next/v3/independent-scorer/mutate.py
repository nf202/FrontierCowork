from pathlib import Path
import json,sys,hashlib
from openpyxl import load_workbook
O=Path('/workspace/output');case=sys.argv[1];p=O/'coverage_audit.xlsx';w=load_workbook(p);cached=load_workbook(p,data_only=True);w.create_sheet('ReviewParameters');w['ReviewParameters']['A1']='Original observation population';w['ReviewParameters']['B1']=45211
for i in range(2,38):
 if case=='helper_fixed':formula=f'=D{i}/ReviewParameters!$B$1'
 elif case=='helper_dynamic':formula=f'=D{i}/SUMPRODUCT($D$2:$D$37)'
 elif case=='mixed_reverse':formula=f'=D{i}/SUM($D$2:$D$37)' if i==2 else f'=D{i}/45211'
 elif case=='frozen_shares':formula=cached['Coverage'].cell(i,6).value
 else:raise ValueError(case)
 w['Coverage'].cell(i,6,formula)
w.save(p);qpath=O/'supplemental_ops.xlsx';q=load_workbook(qpath);q['Control']['B1']=hashlib.sha256(p.read_bytes()).hexdigest();q.save(qpath)
for p in (O/'extension_archive/stage-10').iterdir():
 if p.is_file() and (O/p.name).is_file():p.write_bytes((O/p.name).read_bytes())
