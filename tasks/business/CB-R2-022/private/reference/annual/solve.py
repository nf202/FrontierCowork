"""Authored witness for the annual extension; never exposed to the solver."""
from pathlib import Path
from collections import defaultdict
import csv
import hashlib
import json
import shutil
import subprocess
from openpyxl import load_workbook

I=Path('/workspace/input');O=Path('/workspace/output')
stage=json.loads((I/'annual-phase.json').read_text())['stage']
source=sorted((I/'annual-sources').glob('spend-*.csv'))
rows=[]
for p in source:rows.extend(csv.DictReader(p.open()))
months=sorted({r['source_month'] for r in rows});services=sorted({r['service_area'] for r in rows})
path=O/'annual_review.xlsx'
w=load_workbook(path if path.exists() else I/'annual_review.xlsx')
protected={cell.coordinate:cell.value for row in w['Review'] for cell in row if cell.value is not None}
source_sheet=w['Source']
if stage==7:
    # The inherited workbook contains only an import preview, not the annual facts.
    # Every monthly publication must supply its missing observations.
    seen={(r[0].value,str(r[1].value)) for r in source_sheet.iter_rows(min_row=2) if r[0].value}
    fields=list(rows[0])
    for row in rows:
        key=(row['source_id'],str(row['source_record']))
        if key not in seen:
            source_sheet.append([float(row[k]) if k=='amount_gbp' else row[k] for k in fields])
            seen.add(key)
for row in list(source_sheet.iter_rows(min_row=2)):
    if row[0].value:
        i=row[0].row
        source_sheet.cell(i,15,f'=MAX(K{i},0)');source_sheet.cell(i,16,f'=MIN(K{i},0)');source_sheet.cell(i,17,f'=K{i}')
end=source_sheet.max_row
for sheet in ['Monthly','ServiceMonths','WindowBridge','Decisions']:
    if sheet in w:w.remove(w[sheet])
monthly=w.create_sheet('Monthly');monthly.append(['month','observed_rows','positive_gbp','negative_gbp','net_gbp'])
sm=w.create_sheet('ServiceMonths');sm.append(['service_area','month','positive_gbp','negative_gbp','net_gbp'])
for mo in months:
    n=monthly.max_row+1;monthly.append([mo,f'=COUNTIF(Source!E$2:E${end},A{n})',
        *[f'=SUMIF(Source!E$2:E${end},A{n},Source!{c}$2:{c}${end})' for c in ['O','P','Q']]])
    for service in services:
        n=sm.max_row+1;sm.append([service,mo,*[f'=SUMIFS(Source!{c}$2:{c}${end},Source!E$2:E${end},B{n},Source!F$2:F${end},A{n})' for c in ['O','P','Q']]])
bridge=w.create_sheet('WindowBridge');bridge.append(['service_area','prior9_positive','prior9_negative','prior9_net','prior9_monthly_mean','current3_positive','current3_negative','current3_net','current3_monthly_mean','monthly_difference','relative_change','annual_net','comparable'])
se=sm.max_row
for service in services:
    n=bridge.max_row+1
    expressions=[]
    for col in ['C','D','E']:
        expressions.append(f'=SUMIFS(ServiceMonths!{col}$2:{col}${se},ServiceMonths!A$2:A${se},A{n},ServiceMonths!B$2:B${se},"<2026-05")')
    expressions.append(f'=D{n}/9')
    for col in ['C','D','E']:
        expressions.append(f'=SUMIFS(ServiceMonths!{col}$2:{col}${se},ServiceMonths!A$2:A${se},A{n},ServiceMonths!B$2:B${se},">=2026-05")')
    expressions.extend([f'=H{n}/3',f'=I{n}-E{n}',f'=IF(E{n}=0,"",J{n}/ABS(E{n}))',f'=D{n}+H{n}',f'=IF(COUNTIFS(ServiceMonths!A$2:A${se},A{n},ServiceMonths!C$2:C${se},">0")=12,1,0)'])
    bridge.append([service,*expressions])
scope=w['Scope']
for n in range(2,scope.max_row+1):
    service=scope.cell(n,1).value
    if stage==7:scope.cell(n,2,1);scope.cell(n,3,None)
    elif stage==8:
        scope.cell(n,2,0 if service=='Control Accounts' else 1)
        scope.cell(n,3,'AR-008' if service=='Control Accounts' else None)
    elif stage==9:
        scope.cell(n,2,0 if service in ['Control Accounts','Holding Accounts'] else 1)
        scope.cell(n,3,'AR-008' if service=='Control Accounts' else 'AR-009' if service=='Holding Accounts' else None)
dec=w.create_sheet('Decisions');dec.append(['service_area','included','annual_net','monthly_difference','review_required','authority','review_note'])
for service in services:
    n=dec.max_row+1;sn=next(i for i in range(2,scope.max_row+1) if scope.cell(i,1).value==service)
    bn=next(i for i in range(2,bridge.max_row+1) if bridge.cell(i,1).value==service)
    dec.append([service,f'=Scope!B{sn}',f'=WindowBridge!L{bn}',f'=WindowBridge!J{bn}',
        f'=IF(AND(B{n}=1,ABS(D{n})>=Policy!B2),1,0)',f'=IF(Scope!C{sn}="","",Scope!C{sn})',None])
tot=w['Management'];e=dec.max_row
for cell,formula in {'B2':f'=SUM(Decisions!C2:C{e})','B3':f'=SUMPRODUCT(Decisions!B2:B{e},Decisions!C2:C{e})','B4':'=B2-B3','B5':f'=SUM(Decisions!E2:E{e})'}.items():tot[cell]=formula
for loc,value in protected.items():w['Review'][loc]=value
w.save(path)
tmp=O/'annual_recalc.xlsx'
subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(path),'--output',str(tmp)],check=True,capture_output=True,timeout=180)
tmp.replace(path)
v=load_workbook(path,data_only=True)
with (O/'annual_delivery.csv').open('w',newline='') as stream:
    writer=csv.writer(stream);writer.writerow(['sheet','key','column','value'])
    for sh in ['Monthly','ServiceMonths','WindowBridge','Decisions']:
        for r in v[sh].iter_rows(min_row=2,values_only=True):
            key=json.dumps(list(r[:2] if sh=='ServiceMonths' else r[:1]),ensure_ascii=False,separators=(',',':'))
            for col,value in enumerate(r,1):writer.writerow([sh,key,col,'' if value is None else value])
    for n in range(2,6):writer.writerow(['Management',v['Management'].cell(n,1).value,2,v['Management'].cell(n,2).value])
text=('The annual review uses 12 independent Rushmoor monthly publications. Monthly publication dates define the windows; payment dates remain source facts. '
      'Full published net is preserved; management exclusions change only the internal comparison. '
      'Prior-nine and current-three monthly means have different denominators; no causal, efficiency, cash-flow or refund inference is made. '
      'Original service labels remain separate, including Electoral Regis and Electoral Registration; no identity merger is justified. '
      'The prior six-stage dashboard and concentration handoff remain intact. ')
if stage>=8:text+='AR-008 excludes Control Accounts from management scope only. '
if stage>=9:text+='AR-009 excludes Holding Accounts; the unapproved draft proposing deletion of source rows is rejected. The stage8 reviewed baseline and human notes are retained. '
(O/'annual_handoff.md').write_text(text+'\n')
archive=O/'annual_archive'/f'stage-{stage:02}'
archive.mkdir(parents=True,exist_ok=False)
for name in ['annual_review.xlsx','annual_delivery.csv','annual_handoff.md']:shutil.copy2(O/name,archive/name)
