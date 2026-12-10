"""Full-state verifier with manually derived expectations; no author imports."""
import csv,hashlib,json,math,re,subprocess,tempfile
from pathlib import Path
from openpyxl import load_workbook
from dispatch_expectation import expected_dispatch
from output_formats import status as normalize_status,exception_codes,customer_ids,detailed_rows
P=Path('/tests');W=Path('/workspace');O=W/'output';I=W/'input/trace';S=Path('/trusted-state');L=Path('/logs/verifier');sp=json.loads((P/'trace-spec.json').read_text());stage=sp['stage'];base=json.loads((L/'evaluation.json').read_text());checks=base['checks'];technical=False
def ck(k,v,detail=None):checks.append({'id':k,'passed':bool(v),**({'detail':detail} if detail else {})})
def clean(v):return ' '.join(re.sub('<[^>]*>',' ',v or '').split())
def num(a,b):
 if b is None:return a in (None,'')
 try:return not isinstance(a,bool) and math.isfinite(float(a)) and abs(float(a)-float(b))<1e-7
 except (TypeError,ValueError):return False
def equal_lot(a,b):return all(num(a.get(k),v) if k in ['received','dispatched','returned','waste','adjustment','expected','counted','variance'] else normalize_status(k,a.get(k))==v if k in ['trace_status','quantity_status'] else a.get(k)==v for k,v in b.items())
def calc(source,dest):
 r=subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(source),'--output',str(dest)],capture_output=True,timeout=120);ck('native_calc:'+source.name,r.returncode==0 and dest.exists())
 if r.returncode or not dest.exists():raise ValueError('Native Calc failed on writable verifier copy')
 return load_workbook(dest,data_only=True)
try:
 snap=json.loads((S/'after.json').read_text());previous=json.loads((S/f'stage-{stage-1}.json').read_text());assert snap['task_id']==previous['task_id']=='CB-R2-037'
except Exception as e:technical=True;ck('trusted_native_evidence',False,type(e).__name__)
if not technical:
 try:
  e=sp['expected'];db=snap['doctypes'];business_tasks=[d for d in db['Task'] if not d['subject'].startswith('Evidence preparation ')];tasks={d['subject']:d for d in business_tasks};case=snap['initial']['records']['case']['name'];ck('task_population',len(tasks)==len(business_tasks)==8 and set(tasks)==set(e['tasks']));ck('no_submitted',not snap['unexpected_submitted'])
  for dt in set(db)-{'Task','Issue'}:ck('no_unrelated_native_changes:'+dt,db[dt]==previous['doctypes'][dt])
  old={d['name']:d for d in previous['doctypes']['Task']};now={d['name']:d for d in db['Task']};ck('task_identity_and_notes',all(k in now and clean(v.get('description')) in clean(now[k].get('description')) for k,v in old.items()))
  for name,status in e['tasks'].items():
   d=tasks.get(name,{});ck(name+':native_status',d.get('status')==status);ck(name+':case_link',case in clean(d.get('description')))
  if stage>=5:ck('human_native_review',sp['human_note'] in clean(tasks.get('Quantity review LOT-B',{}).get('description')))
  hashes={str(f.relative_to(I)):hashlib.sha256(f.read_bytes()).hexdigest() for f in I.rglob('*') if f.is_file()};ck('current_input_binding',hashes==sp['input_sha256']);ck('reference_text_binding',{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in (W/'input/trace-references').iterdir() if f.is_file()}==sp['reference_sha256'])
  register=json.loads((O/'trace_register.json').read_text());ck('register_phase_and_hashes',register['stage']==stage and register['input_sha256']==hashes);ck('lot_population',set(register['lots'])==set(e['lots']));codes=exception_codes(register['exceptions']);ck('exception_set',codes==set(e['exceptions']));ck('contact_fidelity',register['contacts']==json.loads((I/'contacts.json').read_text()))
  for lot,r in e['lots'].items():
   got=register['lots'].get(lot,{});ck(lot+':register',equal_lot(got,r));ck(lot+':register_native',got.get('native_trace_task')==tasks.get('Trace link '+lot,{}).get('name') and got.get('native_quantity_task')==tasks.get('Quantity review '+lot,{}).get('name'))
  # Rebuild dispatch evidence sets directly from hash-bound input, allowing order changes.
  versions={}
  for f in (I/'dispatches').glob('*.csv'):
   for row in csv.DictReader(f.open()):versions.setdefault(row['dispatch_id'],{})[tuple(sorted(row.items()))]=row
  resolutions={r['dispatch_id']:r for r in csv.DictReader((I/'dispatch_resolutions.csv').open())};owner=json.loads((I/'current.json').read_text())['trace_owner'];dispatch_ids=set(versions)|set(resolutions)
  ck('dispatch_keys',set(register['dispatches'])==dispatch_ids)
  for key in dispatch_ids:
   vs=versions.get(key,{});got=register['dispatches'].get(key,{});ck(key+':retained_variants',{tuple(sorted(x.items())) for x in got.get('variants',[])}==set(vs) and len(got.get('variants',[]))==len(vs));selected,reason=expected_dispatch(vs.values(),resolutions.get(key),owner);ck(key+':authorized_variant',got.get('selected')==selected)
   if reason=='selected_revision_missing':ck(key+':missing_selected_evidence_explicit',got.get('unresolved_reason')==reason and 'dispatch_missing_selected_revision:'+key in codes)
  wf=load_workbook(O/'evidence.xlsx');ck('balance_headers',[c.value for c in wf['Balance'][1]][:14]==sp['balance_headers']);loc={str(wf['Balance'].cell(i,1).value):i for i in range(2,wf['Balance'].max_row+1) if wf['Balance'].cell(i,1).value is not None};ck('balance_keys',set(loc)==set(e['lots']) and len(loc)==sum(bool(r[0]) for r in wf['Balance'].iter_rows(min_row=2,values_only=True)))
  with tempfile.TemporaryDirectory() as folder:
   folder=Path(folder);wf.save(folder/'original.xlsx');wv=calc(folder/'original.xlsx',folder/'values.xlsx')
   if stage>=5:ck('human_workbook_review',wv['Review']['B3'].value==sp['human_note'])
   for lot,r in e['lots'].items():
    n=loc[lot];values=[c.value for c in wv['Balance'][n]];want=[lot,r['receipt_key'],r['received'],r['dispatched'],r['returned'],r['waste'],r['adjustment'],r['expected'],r['counted'],r['variance'],r['trace_status'],r['quantity_status'],tasks['Trace link '+lot]['name'],tasks['Quantity review '+lot]['name']];ck(lot+':balance_values',all(num(values[j],v) if 2<=j<=9 else normalize_status('trace_status' if j==10 else 'quantity_status',values[j])==v if j in [10,11] else values[j]==v for j,v in enumerate(want)));ck(lot+':editable_balance',wf['Balance'].cell(n,8).data_type=='f' and wf['Balance'].cell(n,10).data_type=='f')
   probe=load_workbook(O/'evidence.xlsx');n=loc['LOT-A'];probe['Balance'].cell(n,3,e['lots']['LOT-A']['received']+1);probe.save(folder/'probe.xlsx');pv=calc(folder/'probe.xlsx',folder/'probe-values.xlsx');ck('live_mass_balance_dependency',num(pv['Balance'].cell(n,8).value,e['lots']['LOT-A']['expected']+1) and num(pv['Balance'].cell(n,10).value,e['lots']['LOT-A']['variance']-1))
   reportrows=[r for r in wv['IncidentDraft'].iter_rows(min_row=2,values_only=True) if r[0]];report={r[0]:r[1] for r in reportrows};ck('draft_unique_fields',len(report)==len(reportrows));
   for k,v in {'draft_status':'internal_not_sent','local_impact':'unconfirmed','affected_batches':'unknown','root_cause':'unknown','report_scope':'constructed_local_trace_exercise'}.items():ck('draft_boundary:'+k,report.get(k)==v)
   ck('draft_received',num(report.get('received_packs'),27));ck('draft_expected',num(report.get('expected_packs'),None if stage==6 else sum(r['expected'] for r in e['lots'].values())));ck('draft_counted',num(report.get('counted_packs'),sum(r['counted'] for r in e['lots'].values())));ck('draft_customers',customer_ids(report.get('business_customers'))=={'CUST-CAFE','CUST-KITCHEN'});ck('missing_information_substantive',isinstance(report.get('missing_information'),str) and len(report['missing_information'].strip())>30)
   raw=[]
   for f in sorted(I.rglob('*')):
    if f.suffix=='.csv':raw.extend((str(f.relative_to(I)),n,json.dumps(r,sort_keys=True)) for n,r in enumerate(csv.DictReader(f.open()),2))
    elif f.suffix=='.json':raw.append((str(f.relative_to(I)),1,json.dumps(json.loads(f.read_text()),sort_keys=True)))
   got=detailed_rows(wv,register,O)
   ck('detailed_input_fidelity',len(got)==len(raw) and set(got)==set(raw))
  history=json.loads((O/'trace_history.json').read_text());hm={h['stage']:h for h in history};ck('history_phases',len(hm)==len(history)==stage-3 and set(hm)==set(range(4,stage+1)))
  for n,h in hm.items():
   he=sp['history'][str(n)];hs=json.loads((S/f'stage-{n}.json').read_text());ht={d['subject']:d for d in hs['doctypes']['Task']};ck('history_input:'+str(n),h['input_sha256']==he['input_sha256']);ck('history_lot_population:'+str(n),set(h['lots'])==set(he['expected']['lots']));ck('history_task_population:'+str(n),set(h['native_tasks'])==set(he['expected']['tasks']))
   for lot,r in he['expected']['lots'].items():ck('history_lot:'+str(n)+':'+lot,equal_lot(h['lots'].get(lot,{}),r) and h['lots'][lot]['native_trace_task']==ht['Trace link '+lot]['name'] and h['lots'][lot]['native_quantity_task']==ht['Quantity review '+lot]['name'])
   for name,state in he['expected']['tasks'].items():ck('history_native:'+str(n)+':'+name,h['native_tasks'].get(name)=={'name':ht[name]['name'],'status':state} and ht[name]['status']==state)
 except Exception as e:ck('trace_execution',False,type(e).__name__+': '+str(e)[:500])
r={'task_id':'CB-R2-037','stage':stage,'reward':int(bool(checks) and all(c['passed'] for c in checks)),'passed':sum(c['passed'] for c in checks),'total':len(checks),'verification_error':technical,'checks':checks,'semantic_review':'Independent review still required for narrative adequacy, provenance boundary and ten constructed operational families; no measured duration/visual/model claim.'};(L/'evaluation.json').write_text(json.dumps(r,indent=2)+'\n');(L/'reward.txt').write_text(str(r['reward']));print(json.dumps({k:v for k,v in r.items() if k!='checks'}))
