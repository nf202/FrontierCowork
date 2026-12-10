from pathlib import Path
import json,csv,subprocess,shutil,collections
from openpyxl import load_workbook
P=Path('/workspace');I=P/'input';O=P/'output';decision=json.loads((O/'scope_decision.json').read_text());d={x['key']:x for x in decision['decisions']};w=load_workbook(O/'control.xlsx')
def put(sheet,headers,rows):
 s=w[sheet] if sheet in w else w.create_sheet(sheet)
 if s.max_row==1 and s['A1'].value is None:
  for c,v in enumerate(headers,1):s.cell(1,c,v)
 idx={str(s.cell(n,1).value):n for n in range(2,s.max_row+1) if s.cell(n,1).value is not None}
 for row in rows:
  n=idx.get(str(row[0]),s.max_row+1)
  for c,v in enumerate(row[:-1],1):s.cell(n,c,v.replace('{r}',str(n)) if isinstance(v,str) else v)
  if str(row[0]) not in idx:s.cell(n,len(row),row[-1])
  idx[str(row[0])]=n
 return idx
if decision['kind']=='mapping':
 mapping={r[0]:r for r in w['Mappings'].values if r[0]!='relation_key'}
 put('ScopeDecisions',['relation_key','action','basis','native_journal','review_note'],[[k,item['action'],';'.join(item['basis']),mapping[k][8],''] for k,item in d.items()])
else:
 lines={r[0]:n for n,r in enumerate(w['Lines'].values,1) if n>1 and r[0]};values=[]
 for k,item in d.items():
  n=lines[k];values.append([k,f'=Lines!F{n}',f'=Lines!C{n}',f'=Lines!E{n}',int(item['action']=='include'),f'=Lines!I{n}*E{{r}}',f'=Lines!H{n}*E{{r}}',';'.join(item['basis']),''])
 put('CommitteeLines',['source_key','supplier_alias','service_area','expense_type','in_scope','scoped_positive_gbp','scoped_net_gbp','basis','review_note'],values);end=w['CommitteeLines'].max_row
 ss={r[0]:n for n,r in enumerate(w['Suppliers'].values,1) if n>1 and r[0]};vals=[]
 for alias,n in ss.items():
  vals.append([alias,f'=SUMIF(CommitteeLines!B$2:B${end},A{{r}},CommitteeLines!F$2:F${end})',f'=SUMIF(CommitteeLines!B$2:B${end},A{{r}},CommitteeLines!G$2:G${end})',f'=IFERROR(B{{r}}/SUM(CommitteeLines!F$2:F${end}),0)',f'=Suppliers!H{n}',f'=Suppliers!G{n}',f'=IF(COUNTIFS(CommitteeLines!B$2:B${end},A{{r}},CommitteeLines!E$2:E${end},1)>0,"within_scope","outside_scope")',''])
 put('CommitteeSuppliers',['supplier_alias','scoped_positive_gbp','scoped_net_gbp','capacity_share','native_supplier','native_journal','disposition','review_note'],vals)
w.save(O/'control.xlsx');subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(O/'control.xlsx'),'--output',str(O/'scope-recalc.xlsx')],check=True);shutil.move(O/'scope-recalc.xlsx',O/'control.xlsx');v=load_workbook(O/'control.xlsx',data_only=True)
# Regenerate complete original export after native recalculation; append scoped sheets.
export=json.loads((I/'active_rules.json').read_text())['export_sheets']+(['ScopeDecisions'] if decision['kind']=='mapping' else ['CommitteeLines','CommitteeSuppliers'])
with (O/'delivery.csv').open('w',newline='') as f:
 out=csv.writer(f);out.writerow(['sheet','key','column','value'])
 for sh in export:
  for row in v[sh].iter_rows(min_row=2,values_only=True):
   if row[0] is not None:
    for col,value in enumerate(row[1:-1],2):out.writerow([sh,row[0],col,'' if value is None else value])
if decision['kind']=='supplier':
 with (O/'committee-package.csv').open('w',newline='') as f:
  wr=csv.writer(f);wr.writerow([x.value for x in v['CommitteeSuppliers'][1]][:-1]);wr.writerows([r[:-1] for r in v['CommitteeSuppliers'].iter_rows(min_row=2,values_only=True) if r[0]])
with (O/'handoff.md').open('a') as f:f.write('\nScope determination: decision as of '+decision['as_of']+' for request '+decision['request_id']+'. See scope_decision.json and its source/governance/decision citations. Original public spend and the full historical evidence remain separate from constructed internal authority. Receipt order is not an authorization revision; unrelated purposes, expired authority and withdrawals are resolved before action.\n')
