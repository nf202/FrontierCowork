"""Independent public-source arithmetic and native object checks, no private spec imports."""
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
import csv,json
from openpyxl import load_workbook
def compact(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def eq(a,b):
 if isinstance(b,(int,float,Decimal)):return a is not None and abs(float(a)-float(b))<1e-6
 return a==b or (a is None and b=='')
def rows(w,s):return [r for r in w[s].iter_rows(min_row=2,values_only=True) if r[0] is not None]
def check_spend(inp,out,state=None):
 data=list(csv.DictReader((inp/'spend.csv').open()));rules=json.loads((inp/'active_rules.json').read_text());kind=rules['kind'];confirmed=set(json.loads((inp/'confirmations.json').read_text())['confirmed']) if kind=='mapping' else set()
 def key(r):return compact([r['source_id'],r['transaction_no_as_published']]) if kind=='negative' else compact([r['source_month'],r['service_area']]) if kind=='monthly' else compact([r['cost_centre'],r['service_area']]) if kind=='mapping' else r['supplier_alias']
 groups=defaultdict(list)
 for r in data:groups[key(r)].append(r)
 w=load_workbook(out/'control.xlsx',data_only=True);f=load_workbook(out/'control.xlsx');actual={r[0]:r for r in rows(w,'Lines')};assert len(actual)==len(rows(w,'Lines'))==len(data)
 count=0;journals={};oldnames={}
 if state is not None:
  initial=state['initial'];native=state['doctypes']['Journal Entry'];assert not state['unexpected_submitted']
  for d in native:
   mark=d['user_remark'].split('\n')[0];assert mark.startswith('C_GROUP ');g=mark[8:]
   try:g=compact(json.loads(g))
   except ValueError:pass
   assert g not in journals;journals[g]=d
  required={g for g in groups if kind!='mapping' or g in confirmed};assert set(journals)==required
  for g,d in journals.items():
   assert d['docstatus']==0 and d['company']==initial['company'] and str(d['posting_date'])[:10]=='2026-07-31'
   exp={r['source_id']+':'+r['source_record']:r for r in groups[g]};lines=[r for r in d['accounts'] if r['account']==initial['accounts']['expense']];assert len(lines)==len(exp)
   assert {r['user_remark'] for r in lines}==set(exp)
   for r in lines:
    src=exp[r['user_remark']];amount=Decimal(src['amount_gbp']);assert r['cost_center']==initial['cost_centres'][src['cost_centre']] and eq(r['debit'],max(amount,0)) and eq(r['credit'],max(-amount,0));count+=3
   clearing=[r for r in d['accounts'] if r['account']==initial['accounts']['clearing']];assert len(clearing)==1 and len(d['accounts'])==len(exp)+1;net=sum(Decimal(r['amount_gbp']) for r in groups[g]);assert eq(clearing[0]['debit'],max(-net,0)) and eq(clearing[0]['credit'],max(net,0));count+=5
 for r in data:
  k=r['source_id']+':'+r['source_record'];amount=Decimal(r['amount_gbp']);a=actual[k];exp=[r['source_month'],r['service_area'],r['cost_centre'],r['expense_type'],r['supplier_alias'],r['transaction_no_as_published'],amount,max(amount,0),min(amount,0),key(r)]
  assert all(eq(x,y) for x,y in zip(a[1:11],exp)),k;count+=10
  if state is not None:assert eq(a[11],journals[key(r)]['name'] if key(r) in journals else '')
 def totals(rs):return [sum(max(Decimal(r['amount_gbp']),0) for r in rs),sum(min(Decimal(r['amount_gbp']),0) for r in rs),sum(Decimal(r['amount_gbp']) for r in rs)]
 if kind=='negative':
  for r in rows(w,'Exceptions'):
   expected=totals(groups[r[0]])+[len(groups[r[0]])];assert all(eq(a,b) for a,b in zip(r[1:5],expected));count+=4
 elif kind=='monthly':
  for r in rows(w,'CostBridge'):
   month,service=json.loads(r[0]);v=totals(groups[r[0]]);inside=int(service not in rules['excluded_services']);expected=[month,service]+v+[inside,v[2]*inside];assert all(eq(a,b) for a,b in zip(r[1:8],expected));count+=7
  for r in rows(w,'Months'):
   rs=[x for x in data if x['source_month']==r[0]];full=totals(rs)[2];scope=totals([x for x in rs if x['service_area'] not in rules['excluded_services']])[2];assert all(eq(a,b) for a,b in zip(r[1:4],[full,scope,full-scope]));count+=3
 elif kind=='mapping':
  for r in rows(w,'Mappings'):
   cc,service=json.loads(r[0]);net=totals(groups[r[0]])[2];yes=r[0] in confirmed;expected=[cc,service,len(groups[r[0]]),net,'confirmed' if yes else 'unresolved',net if yes else 0,0 if yes else net];assert all(eq(a,b) for a,b in zip(r[1:8],expected));count+=7
 elif kind=='supplier':
  total=totals(data)
  for r in rows(w,'Suppliers'):
   v=totals(groups[r[0]]);expected=v+[v[0]/total[0] if total[0] else 0,v[2]/total[2] if total[2] else 0];assert all(eq(a,b) for a,b in zip(r[1:6],expected));count+=5
   if state is not None:assert any(d['name']==r[7] and d['supplier_name']==r[0] for d in state['doctypes']['Supplier'])
  for r in rows(w,'ExpenseMix'):
   alias,expense=json.loads(r[0]);v=totals([x for x in data if x['supplier_alias']==alias and x['expense_type']==expense]);den=totals([x for x in data if x['expense_type']==expense])[0];expected=[alias,expense]+v+[v[0]/den if den else 0];assert all(eq(a,b) for a,b in zip(r[1:7],expected));count+=6
 elif kind=='dashboard':
  for r in rows(w,'Dashboard'):
   v=totals([x for x in data if x['service_area']==r[0]]);assert all(eq(a,b) for a,b in zip(r[1:4],v));count+=3
 return {'source_rows':len(data),'groups':len(groups),'independent_checks':count,'native_journals':len(journals)},w,f,groups,journals
