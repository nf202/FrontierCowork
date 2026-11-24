"""Independent native ERP snapshot checks, executed inside separate verifier."""
import collections,json
from decimal import Decimal
from pathlib import Path

def check_native(S,ck,w):
 after=json.loads(Path('/trusted-state/after.json').read_text());before=json.loads(Path('/trusted-state/before.json').read_text());initial=after['initial'];docs=after['doctypes']['Journal Entry'];groups=S['native_groups'];matched={}
 ck('no_submitted_documents',not after['unexpected_submitted']);ck('native_exact_group_count',len(docs)==len(groups))
 def marker(d):
  first=(d.get('user_remark') or '').split('\n')[0]
  if not first.startswith('C_GROUP '):return None
  if S['kind']=='supplier':return first[len('C_GROUP '):]
  try:
   value=json.loads(first[len('C_GROUP '):])
   return json.dumps(value,ensure_ascii=False,separators=(',',':')) if isinstance(value,list) else None
  except Exception:return None
 def D(x):return Decimal(str(x or 0)).quantize(Decimal('.01'))
 for k,rows in groups.items():
  matches=[d for d in docs if marker(d)==k];ck('native_unique_'+k,len(matches)==1)
  if len(matches)!=1:continue
  d=matches[0];matched[k]=d['name'];ck('native_draft_date_'+k,d['docstatus']==0 and d['company']==initial['company'] and str(d['posting_date'])=='2026-07-31')
  expected=collections.Counter((r['key'],initial['cost_centres'][r['cost_centre']],max(D(r['amount']),D(0)),max(-D(r['amount']),D(0))) for r in rows)
  actual=collections.Counter((r.get('user_remark'),r.get('cost_center'),D(r.get('debit_in_account_currency')),D(r.get('credit_in_account_currency'))) for r in d['accounts'] if r['account']==initial['accounts']['expense']);ck('native_every_allocation_'+k,actual==expected)
  clearing=[r for r in d['accounts'] if r['account']==initial['accounts']['clearing']];net=sum(D(r['amount']) for r in rows);ck('native_balance_'+k,len(clearing)==1 and D(clearing[0].get('debit_in_account_currency'))==max(-net,D(0)) and D(clearing[0].get('credit_in_account_currency'))==max(net,D(0)) and len(d['accounts'])==len(rows)+1)
 for d in before['doctypes']['Journal Entry']:
  now=next((x for x in docs if x['name']==d['name']),None);ck('preserve_native_identity_'+d['name'],now is not None);ck('preserve_native_note_'+d['name'],now is not None and 'Reviewer: signed draft identity must be preserved.' in (now.get('user_remark') or ''))
 for stage in range(1,S['stage']):
  p=Path(f'/trusted-state/stage-{stage}.json');ck('prior_snapshot_'+str(stage),p.exists())
  if p.exists():ck('prior_native_identity_'+str(stage),set(d['name'] for d in json.loads(p.read_text())['doctypes']['Journal Entry']).issubset({d['name'] for d in docs}))
 for stage in range(S['stage']):
  path=Path('/trusted-state/before.json') if stage==0 else Path(f'/trusted-state/stage-{stage}.json')
  if path.exists():
   for old in json.loads(path.read_text())['doctypes']['Journal Entry']:
    ck('source_group_identity_'+str(stage)+'_'+old['name'],marker(old) in matched and matched[marker(old)]==old['name'])
 for row in w['Lines'].iter_rows(min_row=2,values_only=True):
  if row[0] is not None:ck('native_link_'+str(row[0]),row[11]==matched.get(row[10]) or row[10] not in matched and row[11] in ('',None))
 if S['kind']=='negative':
  for row in w['Exceptions'].iter_rows(min_row=2,values_only=True):
   if row[0] is not None:ck('exception_native_link_'+str(row[0]),row[0] in matched and row[6]==matched[row[0]])
 if S['kind']=='supplier':
  suppliers=after['doctypes']['Supplier'];ck('native_supplier_population',{d['supplier_name'] for d in suppliers}==set(groups) and len(suppliers)==len(groups));by={d['supplier_name']:d['name'] for d in suppliers}
  for previous_stage in range(S['stage']):
   old_path=Path('/trusted-state/before.json') if previous_stage==0 else Path(f'/trusted-state/stage-{previous_stage}.json')
   if old_path.exists():
    for old_supplier in json.loads(old_path.read_text())['doctypes'].get('Supplier',[]):
     ck('preserve_supplier_identity_'+str(previous_stage)+'_'+old_supplier['name'],by.get(old_supplier['supplier_name'])==old_supplier['name'])
  for row in w['Suppliers'].iter_rows(min_row=2,values_only=True):
   if row[0]:ck('native_supplier_link_'+row[0],row[7]==by.get(row[0]));ck('native_supplier_journal_'+row[0],row[6]==matched.get(row[0]))
