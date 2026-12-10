"""Independent numeric verifier from raw source facts; native recalculation/editability probe."""
import csv,json,subprocess,tempfile,math,shutil
from pathlib import Path
from decimal import Decimal
from openpyxl import load_workbook
T=Path('/tests');OUT=Path('/workspace/output');LOG=Path('/logs/verifier');LOG.mkdir(parents=True,exist_ok=True)
spec=json.loads((T/'spec.json').read_text());checks=[]
def check(k,ok,detail=None):checks.append({'id':k,'passed':bool(ok),'detail':detail})
def review_flag_matches(value,required):
 # The public contract specifies the review predicate, not an else-label.
 return not (isinstance(value,str) and value.startswith('#')) and ((value=='review')==required)
def numeric(a,b):
 try:return a is not None and math.isfinite(float(a)) and abs(Decimal(str(a))-Decimal(str(b)))<=Decimal('0.000001')
 except (ValueError,TypeError,ArithmeticError):return False
try:
 path=OUT/'cash_control.xlsx';check('editable_workbook_exists',path.is_file())
 if not path.is_file():raise RuntimeError('missing_workbook')
 with tempfile.TemporaryDirectory() as td:
  working=Path(td)/'working.xlsx';shutil.copyfile(path,working)
  dest=Path(td)/'recalculated.xlsx'
  p=subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(working),'--output',str(dest)],capture_output=True,text=True,timeout=120)
  check('native_calc_reopen',p.returncode==0,p.stderr[-500:] if p.returncode else None)
  if p.returncode:raise RuntimeError('native_reopen_failed')
  w=load_workbook(dest,data_only=True);form=load_workbook(dest,data_only=False)
  check('sheets_retained',set(['Daily','Quarter','Policy','Review']).issubset(w.sheetnames))
  for pos,value in spec['protected'].items():
   sheet,cell=pos.split('!');check('protected_'+pos,any(value in row for row in w[sheet].iter_rows(values_only=True)))
  check('handoff_present',(OUT/'handoff.md').is_file() and bool((OUT/'handoff.md').read_text().strip()))
  headers={'Daily':['date','opening_musd','table1_deposits_musd','table1_withdrawals_musd','reported_closing_musd','table2_deposits_musd','table2_withdrawals_musd','component_deposits_musd','component_withdrawals_musd','calculated_closing_musd','reported_bridge_gap_musd','carry_gap_musd','deposit_component_gap_musd','withdrawal_component_gap_musd','reserve_floor_musd','reserve_review','analyst_note'],'Quarter':['month','opening_musd','deposits_musd','withdrawals_musd','closing_musd','bridge_gap_musd','reserve_review_days'],'Policy':['month','reserve_floor_musd'],'Review':['topic','maintained_note']}
  for sh,hs in headers.items():check('headers_'+sh,[w[sh].cell(1,i+1).value for i in range(len(hs))]==hs)
  s=w['Daily'];entries={str(r[0]):list(r) for r in s.iter_rows(min_row=2,max_col=17,values_only=True) if r[0] is not None}
  check('one_row_per_visible_business_day',set(entries)==set(spec['expected']) and len(entries)==len([r for r in s.iter_rows(min_row=2,max_col=1,values_only=True) if r[0] is not None]))
  for date,x in spec['expected'].items():
   actual=entries.get(date,[])
   mismatch=[{'column':s.cell(1,int(i)+1).value,'actual':actual[int(i)] if len(actual)>int(i) else None,'expected':v} for i,v in x['numeric'].items() if len(actual)<=int(i) or not numeric(actual[int(i)],v)]
   check('native_daily_'+date,len(actual)>=16 and not mismatch,mismatch or None)
   check('reserve_rule_'+date,len(actual)>=16 and review_flag_matches(actual[15],x['status']=='review'))
  q={str(r[0]):list(r) for r in w['Quarter'].iter_rows(min_row=2,max_col=7,values_only=True) if r[0] is not None}
  check('month_set',set(q)==set(spec['months']))
  check('first_carry_not_fabricated',entries[min(spec['expected'])][11] in (None,''))
  for month,nums in spec['months'].items():check('monthly_chain_'+month,month in q and all(numeric(q[month][i+1],v) for i,v in enumerate(nums)))
  with (OUT/'exceptions.csv').open() as f:exceptions=list(csv.DictReader(f))
  valid=[]
  for e in exceptions:valid.append((e.get('date'),e.get('kind'),str(Decimal(e.get('delta_million_usd','nan')).normalize())))
  expected=[(e['date'],e['kind'],str(Decimal(str(e['delta_million_usd'])).normalize())) for e in spec['exceptions']]
  check('exceptions_complete_not_fabricated',sorted(valid)==sorted(expected))
  check('exception_evidence_locators',all(e.get('source_ref') and e.get('date') in e.get('source_ref','') and any(f in e['source_ref'] for f in ['balances.csv','flows.csv']) for e in exceptions))
  check('native_chart_retained',len(form['Daily']._charts)>=1)
  # Exercise every visible date and month, not just the first row.
  rows={str(r[0]):n for n,r in enumerate(s.iter_rows(min_row=2,max_col=1,values_only=True),2) if r[0] is not None}
  qrows={str(r[0]):n for n,r in enumerate(w['Quarter'].iter_rows(min_row=2,max_col=1,values_only=True),2) if r[0] is not None}
  shifts={d:17+i*13 for i,d in enumerate(sorted(rows))};monthly={m:sum(v for d,v in shifts.items() if d.startswith(m)) for m in q}
  mutate=Path(td)/'mutations.json';mutate.write_text(json.dumps([{'sheet':'Daily','cell':f'F{rows[d]}','value':entries[d][5]+delta} for d,delta in shifts.items()]))
  def recalc(mut,label):
   target=Path(td)/(label+'.xlsx');run=subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(dest),'--output',str(target),'--mutations',str(mut)],capture_output=True,text=True,timeout=120)
   if run.returncode:raise RuntimeError(run.stderr[-500:])
   return load_workbook(target,data_only=True)
  pw=recalc(mutate,'all-deposits')
  check('all_daily_deposit_dependencies',all(all(numeric(pw['Daily'].cell(rows[d],col+1).value,entries[d][col]+delta) for col in [9,10,12]) for d,delta in shifts.items()))
  check('all_month_deposit_dependencies',all(numeric(pw['Quarter'].cell(qrows[m],3).value,q[m][2]+delta) and numeric(pw['Quarter'].cell(qrows[m],6).value,q[m][5]+delta) for m,delta in monthly.items()))
  prows={str(r[0]):n for n,r in enumerate(w['Policy'].iter_rows(min_row=2,max_col=2,values_only=True),2) if r[0] is not None}
  check('policy_months',set(prows)==set(q))
  for label,above in [('all-review',True),('none-review',False)]:
   floors={m:max(r[4] for d,r in entries.items() if d.startswith(m))+1 if above else 0 for m in q}
   mutate.write_text(json.dumps([{'sheet':'Policy','cell':f'B{prows[m]}','value':v} for m,v in floors.items()]))
   pw=recalc(mutate,label)
   check(label+'_daily_policy',all(numeric(pw['Daily'].cell(rows[d],15).value,floors[d[:7]]) and review_flag_matches(pw['Daily'].cell(rows[d],16).value,above) for d in rows))
   check(label+'_monthly_counts',all(numeric(pw['Quarter'].cell(qrows[m],7).value,sum(d.startswith(m) for d in rows) if above else 0) for m in q))

except Exception as e:check('evaluation_execution',False,type(e).__name__+': '+str(e)[:500])
result={'task_id':'CB-R2-033','stage':spec['stage'],'strict_pass':all(c['passed'] for c in checks),'checks':checks,'semantic_handoff_review':'separate; not inferred from file presence','scope':'numeric business invariants, protected edits, native file and dependency probes'}
(LOG/'evaluation.json').write_text(json.dumps(result,indent=2));(LOG/'reward.txt').write_text(str(int(result['strict_pass'])));print(json.dumps({'strict_pass':result['strict_pass'],'failed':[c['id'] for c in checks if not c['passed']]}))
