"""C-group author reference. Reads only public sources and maintains native documents."""
import csv,json,sys,subprocess,shutil,collections,hashlib
from pathlib import Path
from decimal import Decimal
from openpyxl import load_workbook
from openpyxl.chart import BarChart,Reference
P=Path('/workspace');I=P/'input';O=P/'output';O.mkdir(exist_ok=True)
rules=json.loads((I/'active_rules.json').read_text());kind=rules['kind']
w=load_workbook(O/'control.xlsx' if (O/'control.xlsx').exists() else I/'control.xlsx')
def read(name):return list(csv.DictReader((I/name).open()))
def put(sheet,rows):
 s=w[sheet];old={str(s.cell(i,1).value):s.cell(i,s.max_column).value for i in range(2,s.max_row+1)}
 # Stable-key incremental update preserves reviewer notes and existing rows.
 index={str(s.cell(i,1).value):i for i in range(2,s.max_row+1) if s.cell(i,1).value is not None}
 for row in rows:
  k=str(row[0]);i=index.get(k,s.max_row+1)
  for c,v in enumerate(row[:-1],1):s.cell(i,c,v)
  if k not in index:s.cell(i,len(row),row[-1] or '')
 return {str(s.cell(i,1).value):i for i in range(2,s.max_row+1) if s.cell(i,1).value is not None}
def numeric(x):return None if x in ('null','') else float(x)
def key(*v):return json.dumps(v,separators=(',',':'),ensure_ascii=False)
def formula_rows(sheet,rows):
 index=put(sheet,rows)
 for row in rows:
  i=index[str(row[0])]
  for c,v in enumerate(row[:-1],1):
   if isinstance(v,str) and '{r}' in v:w[sheet].cell(i,c,v.replace('{r}',str(i)))
 return index
if kind=='reserve':
 bal={r['record_date']:float(r['open_today_bal']) for r in read('balances.csv') if r['account_type'].endswith('Closing Balance')}
 put('Policy',[[k,v,''] for k,v in rules['floors'].items()]);row=[]
 for d,value in sorted(bal.items()):
  row.append([d,value,'=VLOOKUP(LEFT(A{r},7),Policy!$A$2:$B$4,2,0)','=B{r}-C{r}','=MAX(0,-D{r})','=IF(D{r}<0,"review","within_floor")',int(rules['window_start']<=d<=rules['window_end']),'=IF(G{r}=1,E{r},0)',''])
 idx=formula_rows('Scenario',row)
 formula_rows('Window',[['active_window','=SUM(Scenario!H2:H%d)'%(len(row)+1),'=COUNTIFS(Scenario!F2:F%d,"review",Scenario!G2:G%d,1)'%(len(row)+1,len(row)+1),'=MAX(Scenario!H2:H%d)'%(len(row)+1),'']])
elif kind=='classification':
 rows=read('flows.csv');policy=json.loads((I/'classification.json').read_text());bals=read('balances.csv');by=collections.defaultdict(list)
 for r in rows:by[r['record_date']].append(r)
 cats=collections.defaultdict(float)
 for r in rows:
  if r['account_type']=='Treasury General Account (TGA)' and r['transaction_today_amt']!='null':cats[key(r['transaction_type'],r['transaction_catg'])]+=float(r['transaction_today_amt'])
 classifications=[]
 for k,total in sorted(cats.items()):
  typ,cat=json.loads(k);label=policy['mapping'].get(cat,'unresolved');classifications.append([k,typ,cat,label,total,'=IF(D{r}="operating",E{r},0)','=IF(D{r}="financing",E{r},0)','=IF(D{r}="unresolved",E{r},0)',''])
 ci=formula_rows('Categories',classifications)
 details=[]
 for r in rows:
  if r['account_type']=='Treasury General Account (TGA)':
   details.append([r['source_page']+':'+r['source_record'],r['record_date'],r['transaction_type'],key(r['transaction_type'],r['transaction_catg']),numeric(r['transaction_today_amt']),'=VLOOKUP(D{r},Categories!$A$2:$D$%d,4,0)'%(len(classifications)+1),''])
 formula_rows('Detail',details);de=w['Detail'].max_row
 for k,n in ci.items():w['Categories'].cell(n,5,f'=SUMIF(Detail!D$2:D${de},A{n},Detail!E$2:E${de})')
 bridge=[]
 for d,rr in sorted(by.items()):
  vals={r['account_type']:float(r['transaction_today_amt']) for r in rr if 'Total ' in r['account_type']}
  td=vals['Treasury General Account Total Deposits'];tw=vals['Treasury General Account Total Withdrawals']
  buckets=[]
  for typ in ('Deposits','Withdrawals'):
   for cl in ('operating','financing','unresolved'):
    buckets.append(f'=SUMIFS(Detail!E$2:E${de},Detail!B$2:B${de},A{{r}},Detail!C$2:C${de},"{typ}",Detail!F$2:F${de},"{cl}")')
  bb={r['account_type']:float(r['open_today_bal']) for r in bals if r['record_date']==d}
  bridge.append([d,td,tw,*buckets,'=B{r}-SUM(D{r}:F{r})','=C{r}-SUM(G{r}:I{r})','=B{r}-C{r}','=D{r}-G{r}',bb['Treasury General Account (TGA) Opening Balance'],bb['Treasury General Account (TGA) Closing Balance'],'=N{r}+L{r}-O{r}',''])
 formula_rows('Bridge',bridge)
 count=len(classifications)+1
 formula_rows('Management',[[typ,f'=SUMIF(Categories!B2:B{count},A{{r}},Categories!E2:E{count})',f'=SUMIF(Categories!B2:B{count},A{{r}},Categories!F2:F{count})',f'=SUMIF(Categories!B2:B{count},A{{r}},Categories!G2:G{count})',f'=SUMIF(Categories!B2:B{count},A{{r}},Categories!H2:H{count})','=B{r}-C{r}-D{r}-E{r}',''] for typ in ('Deposits','Withdrawals')])
elif kind=='cumulative':
 rows=[r for r in read('flows.csv') if 'Total ' in r['account_type']];by=collections.defaultdict(list)
 for r in rows:by[(r['record_date'][:7],r['transaction_type'])].append(r)
 daily=[]
 for r in rows:daily.append([key(r['record_date'],r['transaction_type']),r['record_date'],r['transaction_type'],numeric(r['transaction_today_amt']),numeric(r['transaction_mtd_amt']),numeric(r['transaction_fytd_amt']),r['source_page']+':'+r['source_record'],''])
 ix=put('Daily',daily);months=[]
 for (month,typ),rr in sorted(by.items()):
  rr.sort(key=lambda r:r['record_date']);a=ix[key(rr[0]['record_date'],typ)];z=ix[key(rr[-1]['record_date'],typ)]
  refs='+'.join(f'Daily!D{ix[key(x["record_date"],typ)]}' for x in rr)
  months.append([key(month,typ),month,typ,'='+refs,f'=Daily!E{z}','=D{r}-E{r}',f'=Daily!F{a}-Daily!D{a}',f'=Daily!F{z}','=G{r}+D{r}-H{r}',rr[0]['record_date'],rr[-1]['record_date'],''])
 formula_rows('Periods',months)
 balances=read('balances.csv');bb=collections.defaultdict(list)
 for r in balances:
  if r['account_type'].endswith('Closing Balance'):bb[r['record_date'][:7]].append(r)
 put('SourceBalances',[[r['record_date'],float(r['open_today_bal']),''] for r in balances if r['account_type'].endswith('Closing Balance')]);sb=w['SourceBalances'].max_row
 put('Stock',[[m,sorted(rr,key=lambda r:r['record_date'])[-1]['record_date'],f'=VLOOKUP(B{{r}},SourceBalances!A$2:B${sb},2,0)','end_of_period_not_sum',''] for m,rr in sorted(bb.items())])
else:raise ValueError(kind)
w.save(O/'control.xlsx')
subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(O/'control.xlsx'),'--output',str(O/'recalculated.xlsx')],check=True);shutil.move(O/'recalculated.xlsx',O/'control.xlsx')
v=load_workbook(O/'control.xlsx',data_only=True)
with (O/'delivery.csv').open('w',newline='') as f:
 writer=csv.writer(f);writer.writerow(['sheet','key','column','value'])
 for sh in rules['export_sheets']:
  for row in v[sh].iter_rows(min_row=2,values_only=True):
   if row[0] is None:continue
   for i,val in enumerate(row[1:-1],2):writer.writerow([sh,row[0],i,'' if val is None else val])
(O/'handoff.md').write_text('Official Treasury source observations are retained with original date and page/record locators. Values are USD millions. Internal classifications, reserve floors, working draft and reviewer notes are constructed analysis rules, not Treasury policy, a commercial-bank account or authorization to transact. Nulls remain missing; aggregate lines are not summed with details; rounding/coverage differences remain visible. Continue control.xlsx; independently delivered source tables feed the analysis and delivery.csv is synchronized with the saved native workbook. Reviewer notes and historical source facts are preserved.\n')
