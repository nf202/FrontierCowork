"""Source-derived ledger, native aggregation, policy propagation and protection checks."""
import csv,json,math,hashlib,subprocess,tempfile
from pathlib import Path
from new_report_contract import readonly_sources
from decimal import Decimal
from openpyxl import load_workbook
S=json.loads(Path('/tests/spec.json').read_text());O=Path('/workspace/output')/'reports'/('stage-%02d'%S['stage']);L=Path('/logs/verifier');L.mkdir(parents=True,exist_ok=True);C=[]
def ck(k,b,d=None):C.append({'id':k,'passed':bool(b),'detail':d})
def num(a,b):
 try:return a is not None and math.isfinite(float(a)) and abs(Decimal(str(a))-Decimal(str(b)))<Decimal('0.00001')
 except (ValueError,TypeError,ArithmeticError):return False
def key(v):
 a=json.loads(v);assert isinstance(a,list) and len(a)==4;return json.dumps(a,ensure_ascii=False,separators=(',',':'))
def recalc(src,dst,mut=None):
 cmd=['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(src),'--output',str(dst)]
 if mut:cmd+=['--mutations',str(mut)]
 p=subprocess.run(cmd,capture_output=True,text=True,timeout=200)
 if p.returncode:raise RuntimeError(p.stderr[-700:])
 return load_workbook(dst,data_only=True)
try:
 ck('historical_draft_source_bytes',readonly_sources('/opt/coworkbench/fixed-opening',S['readonly_sources']))
 p=O/'sales_report.xlsx';ck('native_workbook_exists',p.is_file())
 if not p.is_file():raise RuntimeError('missing editable workbook')
 with tempfile.TemporaryDirectory() as td:
  td=Path(td);w=recalc(p,td/'recalc.xlsx');ck('native_reopen',True)
  ck('required_sheets',{'Invoices','Summary','Policy'}.issubset(w.sheetnames))
  headers={'Invoices':['invoice_key','month','country','customer_scope','source_line_count','positive_value_gbp','negative_value_gbp','net_value_gbp','cancel_prefix_lines','eligible_net_gbp','review_flag','analyst_note'],'Summary':['month','country','source_line_count','positive_value_gbp','negative_value_gbp','net_value_gbp','cancel_prefix_lines','eligible_net_gbp','review_invoice_count','management_view_gbp'],'Policy':['policy','value']}
  for sh,expected in headers.items():ck('headers_'+sh,[w[sh].cell(1,i+1).value for i in range(len(expected))]==expected)
  ck('handoff_present',(O/'handoff.md').is_file() and bool((O/'handoff.md').read_text().strip()))
  actual={};rows={}
  for i,r in enumerate(w['Invoices'].iter_rows(min_row=2,max_col=12,values_only=True),2):
   if r[0] is None:continue
   k=key(r[0]);ck('unique_invoice_'+str(i),k not in actual);actual[k]=r;rows[k]=i
  ck('invoice_population',set(actual)==set(S['invoices']))
  for k,e in S['invoices'].items():
   r=actual.get(k,[]);bad=[]
   for index,value in e.items():
    i=int(index);ok=len(r)>i and (num(r[i],value) if isinstance(value,(float,int)) else r[i]==value)
    if not ok:bad.append({'column':i+1,'expected':value,'actual':r[i] if len(r)>i else None})
   ck('invoice_'+k,not bad,bad or None)
  sm={};summary_rows={}
  for i,r in enumerate(w['Summary'].iter_rows(min_row=2,max_col=10,values_only=True),2):
   if r[0] is None:continue
   k=json.dumps([r[0],r[1]],ensure_ascii=False,separators=(',',':'));ck('unique_summary_'+str(i),k not in sm);sm[k]=r;summary_rows[k]=i
  ck('summary_population',set(sm)==set(S['summary']))
  for k,e in S['summary'].items():ck('summary_'+k,k in sm and all(num(sm[k][i+2],v) for i,v in enumerate(e)))
  ck('policy_threshold',num(w['Policy']['B2'].value,S['threshold']));ck('policy_view',w['Policy']['B3'].value==S['view'])
  records=[];seen=set()
  with (O/'lineage.csv').open(newline='') as f:
   for r in csv.DictReader(f):
    row=int(r['source_row']);assert row not in seen,'duplicate source row';seen.add(row)
    amount=Decimal(r['signed_value_gbp'].strip())
    assert amount.is_finite(),'non-finite source amount'
    # Exact Quantity*UnitPrice has at most three decimals. A binary-float
    # rendering of the same value (e.g. 3.7500000000000004) is the same GBP
    # amount, so compare after rounding to 0.000001; any real difference of
    # 0.000001 or more still changes the digest. Signed zero stays zero.
    amount=amount.quantize(Decimal('0.000001'))
    canonical_amount='0' if amount==0 else str(amount.normalize())
    # The batch is identified by its visible_batches filename; the bare
    # month stem (2011-09) names the same immutable file.
    batch=r['batch'].strip()
    if not batch.endswith('.csv'):batch+='.csv'
    records.append((row,batch,key(r['invoice_key']),canonical_amount))
  digest=hashlib.sha256(json.dumps(sorted(records),ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
  ck('lineage_all_real_rows_exactly_once',len(records)==S['lineage_count'] and digest==S['lineage_sha256'])
  # Mutate every invoice, including late-stage rows, unknown customers and
  # negative-net groups. Checking only one row allowed other formulas to freeze.
  mutations=[];probe_values={};probe_groups={}
  for k,r in actual.items():
   delta=1+int(hashlib.sha256(k.encode()).hexdigest()[:4],16)%97
   mutations.append({'sheet':'Invoices','cell':f'F{rows[k]}','value':r[5]+delta})
   net=r[7]+delta;eligible=net if r[3]=='known' and net>0 else 0;flag='review' if r[3]=='known' and net>=S['threshold'] else 'none'
   probe_values[k]=(net,eligible,flag)
   parts=json.loads(k);g=json.dumps([parts[0],parts[2]],ensure_ascii=False,separators=(',',':'))
   agg=probe_groups.setdefault(g,[0]*8)
   vals=[r[4],r[5]+delta,r[6],net,r[8],eligible,int(flag=='review'),eligible if S['view']=='eligible' else net]
   for i,v in enumerate(vals):agg[i]+=v
  (td/'mutations.json').write_text(json.dumps(mutations));pw=recalc(td/'recalc.xlsx',td/'probe.xlsx',td/'mutations.json')
  bad=[]
  for k,(net,eligible,flag) in probe_values.items():
   n=rows[k]
   if not (num(pw['Invoices'].cell(n,8).value,net) and num(pw['Invoices'].cell(n,10).value,eligible) and pw['Invoices'].cell(n,11).value==flag):bad.append(k)
  ck('all_invoice_dependency_chains',not bad,bad[:20] or None)
  bad=[]
  for k,vals in probe_groups.items():
   n=summary_rows[k]
   if not all(num(pw['Summary'].cell(n,i+3).value,v) for i,v in enumerate(vals)):bad.append(k)
  ck('all_month_dependency_chains',not bad,bad[:20] or None)
  other_view='eligible' if S['view']=='all' else 'all'
  (td/'view.json').write_text(json.dumps([{'sheet':'Policy','cell':'B3','value':other_view}]))
  vw=recalc(td/'recalc.xlsx',td/'view-probe.xlsx',td/'view.json')
  ck('view_switch_preserves_full_net',all(num(vw['Summary'].cell(summary_rows[k],6).value,r[5]) for k,r in sm.items()))
  ck('view_switch_all_management_totals',all(num(vw['Summary'].cell(summary_rows[k],10).value,r[7] if other_view=='eligible' else r[5]) for k,r in sm.items()))
  (td/'policy.json').write_text(json.dumps([{'sheet':'Policy','cell':'B2','value':1e12}]))
  pol=recalc(td/'recalc.xlsx',td/'policy-probe.xlsx',td/'policy.json')
  ck('policy_to_all_review_flags',all(r[0] in (None,'none') for r in pol['Invoices'].iter_rows(min_row=2,min_col=11,max_col=11,values_only=True)))
  ck('policy_to_all_review_counts',all(r[0] is None or num(r[0],0) for r in pol['Summary'].iter_rows(min_row=2,min_col=9,max_col=9,values_only=True)))
except Exception as e:ck('evaluation_execution',False,type(e).__name__+': '+str(e)[:700])
r={'task_id':'CB-R2-005','stage':S['stage'],'strict_pass':bool(C) and all(c['passed'] for c in C),'checks':C,'handoff_semantics':'separate independent review'}
(L/'evaluation.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));(L/'reward.txt').write_text(str(int(r['strict_pass'])));print(json.dumps({'strict_pass':r['strict_pass'],'failed':[c['id'] for c in C if not c['passed']]}))
