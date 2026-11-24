"""Independent live-input Decimal oracle. No builder imports or reference-result caches."""
from protocol_compat import unknown_display
from decimal import Decimal, InvalidOperation
from collections import Counter, defaultdict
import openpyxl
D=Decimal
CATEGORIES=('Revenue','Staff costs','Premises costs','Other operating costs','Interest payable','Interest receivable','Cash','Debtors','Stock and WIP','Short-term investments','Property plant equipment','Goodwill','Current liabilities','Long-term liabilities')
EXPECTED={f'{y}-{s}-{i:02}':y for y in (2013,2014) for s in ('L','O') for i in range(1,15)}
INPUT_FIELDS={28:'Revenue',29:'Operating profit',30:'Interest payable',31:'Interest receivable',33:'Cash',34:'Debtors',35:'Stock and WIP',36:'Short-term investments',38:'Property plant equipment',39:'Goodwill',41:'Current liabilities',42:'Long-term liabilities'}
REPORT_FIELDS={8:28,9:29,10:30,11:31,12:33,13:34,14:35,15:36,16:37,17:38,18:39,19:40,20:41,21:42,22:43,25:60,26:63,27:66,28:67,29:68}
def number(v):
 if isinstance(v,bool) or not isinstance(v,(int,float,Decimal)):return None
 try:
  n=D(str(v))
  return n if n.is_finite() and 0<=n<=D('1000000000') else None
 except InvalidOperation:return None

def derive(path):
 w=openpyxl.load_workbook(path,data_only=False)
 for name in ['FinancialInputs','Mapping','Report','EBFA Form']:
  if name not in w:raise ValueError('Missing sheet '+name)
 rows=[dict(zip(['id','year','segment','amount'],[w['FinancialInputs'].cell(r,c).value for c in range(1,5)]),row=r) for r in range(3,59)]
 maps=[dict(zip(['id','category','home'],[w['Mapping'].cell(r,c).value for c in range(1,4)]),row=r) for r in range(3,59)]
 # Mapping registry identity is public, fixed; moving whole rows is accepted.
 if Counter(m['id'] for m in maps)!=Counter(EXPECTED.keys()) or any(m['home']!=EXPECTED.get(m['id']) for m in maps):raise ValueError('Mapping fixed identity registry changed')
 mapping={m['id']:m for m in maps};counts=Counter(r['id'] for r in rows)
 good={2013:True,2014:True};rowstates={};mapstates={};rowyears={};mapyears={}
 for r in rows:
  m=mapping.get(r['id']);yr=r['year'] if r['year'] in good else m['home'] if m else 0
  valid=bool(m and counts[r['id']]==1 and r['year'] in good and r['segment'] in ('Legal aid','Other business') and number(r['amount']) is not None and m['category'] in CATEGORIES)
  rowstates[r['row']]='OK' if valid else 'REVIEW';rowyears[r['row']]=yr
  if not valid:
   for y in good:
    if yr in (0,y):good[y]=False
 for m in maps:
  matching=next((r for r in rows if r['id']==m['id']),None)
  yr=matching['year'] if matching and matching['year'] in good else m['home']
  valid=counts[m['id']]==1 and m['category'] in CATEGORIES
  mapstates[m['row']]='OK' if valid else 'REVIEW';mapyears[m['row']]=yr
  if not valid:good[yr]=False
 for yr in good:
  if not any(r['year']==yr for r in rows):good[yr]=False
 sums={y:defaultdict(lambda:D(0)) for y in good}
 for r in rows:
  if r['year'] in good and good[r['year']]:sums[r['year']][mapping[r['id']]['category']]+=number(r['amount'])
 values={}
 for y in good:
  if not good[y]:continue
  g=sums[y];v={row:g[name] for row,name in INPUT_FIELDS.items() if row!=29}
  v[29]=g['Revenue']-sum((g[c] for c in ('Staff costs','Premises costs','Other operating costs')),D(0))
  v[37]=sum((v[r] for r in (33,34,35,36)),D(0));v[40]=v[38]+v[39];v[43]=v[41]+v[42]
  v[66]=v[37]+v[40]-v[43]
  for r,num,den in [(60,v[29],v[28]),(63,v[37]-v[35],v[41]),(67,v[42],v[66]),(68,v[29],v[30])]:v[r]=num/den if den else None
  values[y]=v
 avg=(values[2013][28]+values[2014][28])/2 if all(good.values()) else None
 proposal=number(w['Report']['B35'].value)
 limit=avg*3 if avg is not None else None
 status='REVIEW' if proposal is None or limit is None else 'AT_OR_BELOW' if proposal<=limit else 'ABOVE'
 return {'valid':good,'values':values,'average':avg,'limit':limit,'proposal':proposal,'expansion_status':status,'headroom':limit-proposal if status!='REVIEW' else None,'rows':rows,'mapping':mapping,'rowstates':rowstates,'rowyears':rowyears,'mapstates':mapstates,'mapyears':mapyears}

def verify(native_path):
 expected=derive(native_path);w=openpyxl.load_workbook(native_path,data_only=True);errors=[];checks=[]
 def check(sh,addr,value,blank=False,unresolved=False):
  got=w[sh][addr].value
  if unresolved:ok=unknown_display(got)
  elif blank:ok=got in (None,'')
  elif isinstance(value,Decimal):
   try:ok=isinstance(got,(float,int)) and not isinstance(got,bool) and abs(D(str(got))-value)<=max(D('0.0000001'),abs(value)*D('0.00000000001'))
   except Exception:ok=False
  else:ok=got==value
  checks.append({'sheet':sh,'cell':addr,'expected':str(value) if isinstance(value,Decimal) else value,'actual':got,'passed':ok})
  if not ok:errors.append(f'{sh}!{addr}: expected {value!s}, got {got!r}')
 for r in expected['rows']:
  i=r['row'];m=expected['mapping'].get(r['id'])
  check('FinancialInputs',f'E{i}',m['category'] if m else 'UNKNOWN',unresolved=m is None);check('FinancialInputs',f'F{i}',expected['rowstates'][i]);check('FinancialInputs',f'G{i}',expected['rowyears'][i])
 for i,state in expected['mapstates'].items():
  check('Mapping',f'E{i}',state);check('Mapping',f'D{i}',expected['mapyears'][i])
 for y,sc,rc,st in [(2013,'C','B','D'),(2014,'D','C','E')]:
  valid=expected['valid'][y];check('Report',rc+'6','OK' if valid else 'REVIEW')
  if not valid:
   for row in set(INPUT_FIELDS)|{37,40,43,60,63,66,67,68}:check('EBFA Form',f'{sc}{row}','REVIEW')
   for row in list(REPORT_FIELDS)+[23]:check('Report',f'{rc}{row}',None,blank=True)
   for row in (25,26,28,29):check('Report',f'{st}{row}','REVIEW')
   check('Report',rc+'30','REVIEW');continue
  v=expected['values'][y]
  for row,value in v.items():
   if value is None:check('EBFA Form',f'{sc}{row}','n/a' if row==68 else None,blank=row!=68)
   else:check('EBFA Form',f'{sc}{row}',value)
  for rr,sr in REPORT_FIELDS.items():check('Report',f'{rc}{rr}',v[sr],blank=v[sr] is None)
  check('Report',rc+'23',v[37]+v[40])
  for rr,sr in [(25,60),(26,63),(28,67),(29,68)]:
   status='UNDEFINED' if v[sr] is None else 'NEGATIVE_NET_WORTH' if rr==28 and v[66]<0 else 'OK'
   check('Report',f'{st}{rr}',status)
  check('Report',rc+'30','NEGATIVE_NET_WORTH' if v[66]<0 else 'ZERO_NET_WORTH' if v[66]==0 else 'OK')
 for addr,k in [('A96','average'),('A99','limit')]:check('EBFA Form',addr,expected[k] if expected[k] is not None else 'REVIEW')
 for addr,k in [('B36','average'),('B37','limit'),('B38','headroom')]:check('Report',addr,expected[k],blank=expected[k] is None)
 check('Report','B39',expected['expansion_status'])
 return {'passed':not errors,'errors':errors,'checks':checks,'scope':'quantitative preparation only; no scoring/RAG/eligibility/aesthetic correctness'}
