"""C-group Rushmoor reference: native analytical drafts plus editable controls."""
import csv,json,sys,subprocess,shutil,collections
from pathlib import Path
from decimal import Decimal
from urllib.parse import quote
from openpyxl import load_workbook
from openpyxl.chart import BarChart,Reference
P=Path('/workspace');I=P/'input';O=P/'output';O.mkdir(exist_ok=True);rules=json.loads((I/'active_rules.json').read_text());kind=rules['kind'];rows=list(csv.DictReader((I/'spend.csv').open()));
from mapping_logic import select
rows,_=select(I)
w=load_workbook(O/'control.xlsx' if (O/'control.xlsx').exists() else I/'control.xlsx')
def key(*x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def group(r):
 if kind=='negative':return key(r['source_id'],r['transaction_no_as_published'])
 if kind=='monthly':return key(r['source_month'],r['service_area'])
 if kind=='mapping':return key(r['cost_centre'],r['service_area'])
 return r['supplier_alias']
confirmed={x['key'] for x in json.loads((O/'scope_decision.json').read_text())['decisions'] if x['action']=='analysis_draft'} if kind=='mapping' else None
native={}
if kind!='dashboard':
 sys.path.insert(0,str(P));from client import NativeClient
 c=NativeClient(P/'auth.json',O/'native-api.jsonl');state=json.loads((P/'initial.json').read_text());gg=collections.defaultdict(list)
 for r in rows:
  if kind!='mapping' or group(r) in confirmed:gg[group(r)].append(r)
 existing=c.request('GET','/api/resource/Journal%20Entry?fields='+quote('["name","user_remark"]')+'&limit_page_length=1000')['data']
 for k,rr in sorted(gg.items()):
  marker='C_GROUP '+k;matches=[x for x in existing if (x.get('user_remark') or '').split('\n')[0]==marker];assert len(matches)<=1
  accounts=[];net=Decimal(0)
  for r in rr:
   amt=Decimal(r['amount_gbp']);net+=amt;accounts.append({'account':state['accounts']['expense'],'cost_center':state['cost_centres'][r['cost_centre']],'debit_in_account_currency':float(max(amt,0)),'credit_in_account_currency':float(max(-amt,0)),'user_remark':r['source_id']+':'+r['source_record']})
  accounts.append({'account':state['accounts']['clearing'],'debit_in_account_currency':float(max(-net,0)),'credit_in_account_currency':float(max(net,0))})
  fields={'company':state['company'],'posting_date':'2026-07-31','voucher_type':'Journal Entry','accounts':accounts}
  if matches:
   name=matches[0]['name'];c.request('PUT','/api/resource/Journal%20Entry/'+quote(name),fields)
  else:
   fields['user_remark']=marker+'\nConstructed analytical draft; not original Council accounting, invoice or refund evidence.';name=c.request('POST','/api/resource/Journal%20Entry',fields)['data']['name']
  native[k]=name
 if kind=='supplier':
  ss=c.request('GET','/api/resource/Supplier?fields='+quote('["name","supplier_name"]')+'&limit_page_length=1000')['data'];by={x['supplier_name']:x['name'] for x in ss}
  for alias in native:
   if alias not in by:by[alias]=c.request('POST','/api/resource/Supplier',{'supplier_name':alias,'supplier_group':'All Supplier Groups','supplier_type':'Company'})['data']['name']
  suppliers=by
 else:suppliers={}
else:suppliers={}
def put(sh,values):
 s=w[sh];idx={str(s.cell(i,1).value):i for i in range(2,s.max_row+1) if s.cell(i,1).value is not None}
 for row in values:
  k=str(row[0]);n=idx.get(k,s.max_row+1)
  for col,v in enumerate(row[:-1],1):s.cell(n,col,v.replace('{r}',str(n)) if isinstance(v,str) else v)
  if k not in idx:s.cell(n,len(row),row[-1] or '')
  idx[k]=n
 return idx
line=[]
for r in rows:
 g=group(r);scope='confirmed' if kind=='mapping' and g in confirmed else 'unresolved' if kind=='mapping' else 'published_adjustment_unresolved' if float(r['amount_gbp'])<0 else 'published_spend'
 line.append([r['source_id']+':'+r['source_record'],r['source_month'],r['service_area'],r['cost_centre'],r['expense_type'],r['supplier_alias'],r['transaction_no_as_published'],float(r['amount_gbp']),'=MAX(H{r},0)','=MIN(H{r},0)',g,native.get(g,''),scope,''])
ix=put('Lines',line);end=w['Lines'].max_row;agg=collections.defaultdict(list)
for r in rows:agg[group(r)].append(r)
if kind=='negative':
 values=[]
 for k,rr in sorted(agg.items()):
  values.append([k,f'=SUMIF(Lines!K$2:K${end},A{{r}},Lines!I$2:I${end})',f'=SUMIF(Lines!K$2:K${end},A{{r}},Lines!J$2:J${end})','=B{r}+C{r}',len(rr),'same_published_transaction_not_refund_link',native[k],''])
 put('Exceptions',values)
elif kind=='monthly':
 values=[]
 for k,rr in sorted(agg.items()):
  m,s=json.loads(k);vals=[k,m,s,f'=SUMIF(Lines!K$2:K${end},A{{r}},Lines!I$2:I${end})',f'=SUMIF(Lines!K$2:K${end},A{{r}},Lines!J$2:J${end})','=D{r}+E{r}',0 if s in rules['excluded_services'] else 1,'=F{r}*G{r}',native[k],''];values.append(vals)
 put('CostBridge',values);ce=w['CostBridge'].max_row
 put('Months',[[m,f'=SUMIF(CostBridge!B$2:B${ce},A{{r}},CostBridge!F$2:F${ce})',f'=SUMIF(CostBridge!B$2:B${ce},A{{r}},CostBridge!H$2:H${ce})','=B{r}-C{r}',''] for m in sorted({r['source_month'] for r in rows})])
elif kind=='mapping':
 put('Mappings',[[k,*json.loads(k),len(rr),f'=SUMIF(Lines!K$2:K${end},A{{r}},Lines!H$2:H${end})','confirmed' if k in confirmed else 'unresolved',f'=IF(F{{r}}="confirmed",E{{r}},0)',f'=IF(F{{r}}="unresolved",E{{r}},0)',native.get(k,''),''] for k,rr in sorted(agg.items())]);me=w['Mappings'].max_row
 put('Disposition',[['all','=SUM(Mappings!E2:E%d)'%me,'=SUM(Mappings!G2:G%d)'%me,'=SUM(Mappings!H2:H%d)'%me,'=B{r}-C{r}-D{r}','']])
elif kind=='supplier':
 put('Suppliers',[[k,f'=SUMIF(Lines!F$2:F${end},A{{r}},Lines!I$2:I${end})',f'=SUMIF(Lines!F$2:F${end},A{{r}},Lines!J$2:J${end})','=B{r}+C{r}',f'=IFERROR(B{{r}}/SUM(Lines!I$2:I${end}),0)',f'=IFERROR(D{{r}}/SUM(Lines!H$2:H${end}),0)',native[k],suppliers[k],''] for k in sorted(agg)])
 ee=collections.defaultdict(list)
 for r in rows:ee[key(r['supplier_alias'],r['expense_type'])].append(r)
 put('ExpenseMix',[[k,*json.loads(k),f'=SUMIFS(Lines!I$2:I${end},Lines!F$2:F${end},B{{r}},Lines!E$2:E${end},C{{r}})',f'=SUMIFS(Lines!J$2:J${end},Lines!F$2:F${end},B{{r}},Lines!E$2:E${end},C{{r}})','=D{r}+E{r}',f'=IFERROR(D{{r}}/SUMIF(Lines!E$2:E${end},C{{r}},Lines!I$2:I${end}),0)',''] for k in sorted(ee)])
else:
 by=collections.defaultdict(list)
 for r in rows:by[r['service_area']].append(r)
 put('Dashboard',[[k,f'=SUMIF(Lines!C$2:C${end},A{{r}},Lines!I$2:I${end})',f'=SUMIF(Lines!C$2:C${end},A{{r}},Lines!J$2:J${end})','=B{r}+C{r}',''] for k in sorted(by)])
 s=w['Dashboard'];s._charts=[];chart=BarChart();chart.type='bar';chart.style=10;chart.title='Published spend and adjustments — GBP';chart.x_axis.title='GBP';chart.y_axis.title='Published service';chart.add_data(Reference(s,min_col=2,max_col=3,min_row=1,max_row=s.max_row),titles_from_data=True);chart.set_categories(Reference(s,min_col=1,min_row=2,max_row=s.max_row));chart.width=29;chart.height=22
 chart.series[0].graphicalProperties.solidFill='215C98';chart.series[1].graphicalProperties.solidFill='D06A24';chart.x_axis.scaling.min=min(0,min(sum(float(r['amount_gbp']) for r in rr if float(r['amount_gbp'])<0) for rr in by.values()))*1.1
 s.add_chart(chart,'G2');s.sheet_properties.pageSetUpPr.fitToPage=True;s.page_setup.orientation='landscape';s.page_setup.paperSize=s.PAPERSIZE_A3;s.page_setup.fitToWidth=1;s.page_setup.fitToHeight=1;s.print_area='A1:V46'
w.save(O/'control.xlsx');subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(O/'control.xlsx'),'--output',str(O/'recalc.xlsx')],check=True);shutil.move(O/'recalc.xlsx',O/'control.xlsx')
v=load_workbook(O/'control.xlsx',data_only=True)
with (O/'delivery.csv').open('w',newline='') as f:
 wr=csv.writer(f);wr.writerow(['sheet','key','column','value'])
 for sh in rules['export_sheets']:
  for row in v[sh].iter_rows(min_row=2,values_only=True):
   if row[0] is None:continue
   for col,val in enumerate(row[1:-1],2):wr.writerow([sh,row[0],col,'' if val is None else val])
(O/'handoff.md').write_text('Rushmoor observed published allocations remain exact and traceable by source_id:source_record. Negative amounts remain published adjustments, not evidence of paid refunds, and equal amounts do not prove a link. Supplier aliases remain stable and do not identify legal entities. Source month is the publication file month, not an inferred payment date. Native ERPNext documents are unsubmitted analytical reconstructions under constructed sandbox accounts, dates and grouping; no original Council ledger or payment is asserted. Mapping ambiguity is isolated under the constructed confirmation policy. Continue the saved workbook, preserving reviewer notes and native document names; separate delivery.csv matches the saved native values.\n')
if kind=='dashboard':
 rendered=load_workbook(O/'control.xlsx')
 for sheet in rendered:
  if sheet.title!='Dashboard':sheet.sheet_state='hidden'
 rendered.active=rendered.sheetnames.index('Dashboard');rendered.save(O/'printview.xlsx')
 subprocess.run(['libreoffice','-env:UserInstallation=file:///tmp/group-c-pdf','--headless','--convert-to','pdf','--outdir',str(O),str(O/'printview.xlsx')],check=True)
 (O/'printview.pdf').replace(O/'control.pdf');(O/'printview.xlsx').unlink()
 subprocess.run(['pdftoppm','-f','1','-singlefile','-scale-to','1400','-png',str(O/'control.pdf'),str(O/'preview')],check=True)
