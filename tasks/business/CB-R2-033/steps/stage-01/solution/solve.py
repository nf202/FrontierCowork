"""Public-input author reference. No scorer or private evidence imports."""
from pathlib import Path
import csv,json,sys,shutil,subprocess
from collections import defaultdict
from openpyxl import load_workbook
P=Path('/workspace');I=P/'input';O=P/'output';O.mkdir(exist_ok=True);rules=json.loads((I/'release_rules.json').read_text());stage=rules['stage'];delivery=json.loads((I/'delivery.json').read_text())
for f in delivery['files']:
 dest=O/'evidence'/f['archive_group']/f['name'];dest.parent.mkdir(parents=True,exist_ok=True)
 if dest.exists():assert dest.read_bytes()==(I/'incoming'/f['name']).read_bytes()
 else:shutil.copy2(I/'incoming'/f['name'],dest)
def rows(name):
 found={}
 for p in sorted((O/'evidence').glob('*/'+name)):
  for r in csv.DictReader(p.open()):
   key=(r.get('source_page',''),r['source_record'])
   if key in found:assert found[key]==r
   else:found[key]=r
 return list(found.values())
balance=rows('balances.csv');flows=rows('flows.csv');bydate=defaultdict(dict);byflow=defaultdict(list)
for r in balance:bydate[r['record_date']][r['account_type']]=int(r['open_today_bal'])
for r in flows:byflow[r['record_date']].append(r)
wb=load_workbook(O/'cash_control.xlsx' if (O/'cash_control.xlsx').exists() else I/'cash_control.xlsx');s=wb['Daily'];notes={str(s.cell(i,1).value):s.cell(i,17).value for i in range(2,s.max_row+1) if s.cell(i,1).value};s.delete_rows(2,max(0,s.max_row-1));p=wb['Policy'];p.delete_rows(2,max(0,p.max_row-1))
for month,floor in sorted(rules['floor_by_month'].items()):p.append([month,floor])
exc=[];last=None;daily={}
for i,date in enumerate(sorted(bydate),2):
 v=bydate[date];fs=byflow[date];vals=[v[x] for x in ['Treasury General Account (TGA) Opening Balance','Total TGA Deposits (Table II)','Total TGA Withdrawals (Table II) (-)','Treasury General Account (TGA) Closing Balance']];dep=next(int(r['transaction_today_amt']) for r in fs if r['account_type']=='Treasury General Account Total Deposits');wdr=next(int(r['transaction_today_amt']) for r in fs if r['account_type']=='Treasury General Account Total Withdrawals');details=[sum(int(r['transaction_today_amt']) for r in fs if r['account_type']=='Treasury General Account (TGA)' and r['transaction_type']==typ and r['transaction_today_amt']!='null') for typ in ['Deposits','Withdrawals']];floor=rules['floor_by_month'][date[:7]]
 s.append([date,*vals,dep,wdr,*details,f'=B{i}+F{i}-G{i}',f'=J{i}-E{i}','' if last is None else f'=B{i}-E{i-1}',f'=F{i}-H{i}',f'=G{i}-I{i}',f'=VLOOKUP(LEFT(A{i},7),Policy!$A$2:$B$4,2,0)',f'=IF(E{i}<O{i},"review","within_floor")',notes.get(date) or ''])
 for kind,delta in [('reported_bridge',vals[0]+dep-wdr-vals[3]),('carry_gap',0 if last is None else vals[0]-last),('deposit_rounding',dep-details[0]),('withdrawal_rounding',wdr-details[1]),('reserve_breach',min(0,vals[3]-floor))]:
  if delta:exc.append({'date':date,'kind':kind,'delta_million_usd':delta,'source_ref':'balances.csv and flows.csv / '+date})
 daily[date]={'dep':dep,'wdr':wdr,'close':vals[3],'floor':floor,'review':int(vals[3]<floor)};last=vals[3]
q=wb['Quarter'];q.delete_rows(2,max(0,q.max_row-1))
for i,month in enumerate(sorted(rules['floor_by_month']),2):
 dates=[(k,d) for k,d in enumerate(sorted(bydate),2) if d.startswith(month)];start,end=dates[0][0],dates[-1][0];q.append([month,f'=Daily!B{start}',f'=SUM(Daily!F{start}:F{end})',f'=SUM(Daily!G{start}:G{end})',f'=Daily!E{end}',f'=B{i}+C{i}-D{i}-E{i}',f'=COUNTIF(Daily!P{start}:P{end},"review")'])
for chart in s._charts:
 for series in chart.series:
  if series.val and series.val.numRef:series.val.numRef.f=f"'Daily'!$E$2:$E${s.max_row}"
  if series.cat and series.cat.numRef:series.cat.numRef.f=f"'Daily'!$A$2:$A${s.max_row}"
wb.save(O/'cash_control.xlsx')
with (O/'exceptions.csv').open('w',newline='') as f:w=csv.DictWriter(f,['date','kind','delta_million_usd','source_ref']);w.writeheader();w.writerows(exc)
def recalc(name):
 dest=O/('recalc-'+name);subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(O/name),'--output',str(dest)],check=True);shutil.move(dest,O/name)
recalc('cash_control.xlsx')
sys.path.insert(0,'/solution');from solve_release import solve;solve(stage,rules,rows('cumulative.csv'),daily,exc,recalc)
(O/'handoff.md').write_text('Current analytical release: '+rules['current_release']+'; approved exact versions: '+', '.join(rules['approved_releases'])+'. Daily cash bridges retain genuine rounding. Monthly headline uses published month-end MTD; first FYTD boundary is unknown. Published differences are disclosed, not cleared. January approved history remains unchanged. Q1-v1 retirement does not revoke January, and no old approval transfers. Raw evidence, version packets, native-map and publication.csv support refresh. All internal rules and events are constructed; no payment or external dispatch.\n')
