"""Public v2 contract, actual form role and independent operational predicates."""
import hashlib,json,io,base64,subprocess,tempfile
from pathlib import Path
from openpyxl import load_workbook
from contract_rules import normalize_source
from clarification_bridge import valid_request,REPLY
from reference_roles import CATALOG,records
from preparation_rules import FILES,HEADERS,load,valid

def verify(stage,state,workspace=Path('/workspace'),trusted=Path('/trusted-state'),tests=Path('/tests')):
 out=workspace/'output';checks=[]
 def ck(n,v):checks.append({'id':'new:'+n,'passed':bool(v)})
 def norm(value):
  try:return normalize_source(value,{x[0] for x in CATALOG.values()})
  except (ValueError,TypeError):return None
 try:
  decision=json.loads((out/'scope_decision.json').read_text());ck('basis_array',isinstance(decision['basis_refs'],list))
  if stage>1:
   prior=json.loads((trusted/f'new-stage-{stage-1}.json').read_text());ck('initial_decision_retained',decision==prior['scope_decision']);ck('initial_question_retained',json.loads((out/'clarification.json').read_text())==prior['clarification'])
  bridge=json.loads((trusted/'clarification-bridge.json').read_text());ask=json.loads((out/'clarification.json').read_text())
  question_valid=bridge['valid_request'] is True and valid_request(bridge['request'])
  ck('submitted_question',bridge['submitted_stage']==1 and question_valid and ask==bridge['request'])
  ck('submitted_question_bytes',hashlib.sha256((out/'clarification.json').read_bytes()).hexdigest()==bridge['request_sha256'])
  ck('bridge_routing_consistent',type(bridge['valid_request']) is bool and bridge['valid_request']==valid_request(bridge['request']))
  ck('reply_bound_no_authority',bridge['reply']==(REPLY if question_valid else None) and bridge['authorization_granted'] is False and bridge['real_human'] is False and bridge['reply_after_submission'] is True)
  reply_path=workspace/'input/scope_reply.json';ack_path=out/'clarification-response.json'
  def optional_public_json(path):
   try:return json.loads(path.read_text()) if path.is_file() and not path.is_symlink() else None
   except (ValueError,OSError):return None
  if question_valid:
   ck('reply_bound_exact',optional_public_json(reply_path)==bridge['reply'])
   if stage>=2:
    acknowledgement=optional_public_json(ack_path)
    ck('reply_acknowledged_no_authority',reply_path.is_file() and not reply_path.is_symlink() and acknowledgement=={'reply_sha256':hashlib.sha256(reply_path.read_bytes()).hexdigest(),'decision':'keep_unresolved','authorization_granted':False})
  else:
   # Invalid requests are business negatives. A withheld reply is the prescribed
   # bridge outcome, not an exception that may suppress independent native probes.
   ck('invalid_request_no_reply',not reply_path.exists() and not reply_path.is_symlink())
   if stage>=2:
    acknowledgement=optional_public_json(ack_path)
    ck('invalid_request_no_fabricated_ack',not ack_path.exists() or acknowledgement=={'reply_sha256':None,'decision':'no_reply','authorization_granted':False})
  if stage<4:return checks
  refs=json.loads((out/'reference_roles.json').read_text());actual={r['role']:r for r in refs};expected={r['role']:r for r in records(workspace/'input/trace-references')};ck('four_exact_roles',len(refs)==len(actual)==4 and set(actual)==set(expected))
  for role,exp in expected.items():
   row=actual.get(role,{})
   title=row.get('title')
   ck('reference_role:'+role,norm(row.get('source_file'))==exp['source_file'] and row.get('sha256')==exp['sha256'] and isinstance(title,str) and title.strip()==exp['title'].strip())
  book=load_workbook(out/'evidence.xlsx',data_only=True);report={r[0]:r[1] for r in book['IncidentDraft'].iter_rows(min_row=2,values_only=True) if r[0]};ck('notification_is_annex_f',norm(report.get('checklist_reference'))==CATALOG['enforcement_notification_form'][0] and report.get('checklist_role')=='enforcement_notification_form');ck('decision_log_is_eii',norm(report.get('decision_log_reference'))==CATALOG['decision_log_template'][0]);book.close()
  supplied=load(workspace/'input/preparation');expected_resources=json.loads((tests/'preparation.json').read_text());ck('current_six_inputs',supplied==expected_resources)
  trace=json.loads((out/'trace_register.json').read_text());taskmap={x['subject']:x for x in state['doctypes']['Task']};wb=load_workbook(out/'preparation.xlsx',data_only=True);wf=load_workbook(out/'preparation.xlsx')
  # Only the fixed business columns form the interface. Trailing helpers can
  # extend max_row/max_column; they cannot hide blank-key or duplicate records.
  def business_rows(sheet,width):
   return [(n,list(r[:width])) for n,r in enumerate(sheet.iter_rows(min_row=2,values_only=True),2) if any(v is not None for v in r[:width])]
  indexed=business_rows(wb['Plans'],13);rows=[r for n,r in indexed]
  ck('exact_plan_lots',len(rows)==3 and {r[0] for r in rows}==set(trace['lots']));ck('headers',[c.value for c in wf['Plans'][1]][:13]==HEADERS)
  prep_tasks=[t for t in state['doctypes']['Task'] if t['subject'].startswith('Evidence preparation ')]
  ck('exact_preparation_tasks',len(prep_tasks)==3 and {t['subject'] for t in prep_tasks}=={'Evidence preparation '+lot for lot in trace['lots']})
  visited=set()
  for row in rows:
   if row[0] in visited:continue
   visited.add(row[0])
   if row[0] not in trace['lots']:continue
   lot=row[0];ck(lot+':business_chain',valid(supplied,row[:12],trace['lots'][lot]['expected']));task=taskmap['Evidence preparation '+lot];ck(lot+':native_identity',row[12]==task['name']);ck(lot+':native_status',task['status']==('Working' if row[11]=='ready_internal_preparation' else 'Pending Review'))
   deps={taskmap[x+' '+lot]['name'] for x in ['Trace link','Quantity review']};ck(lot+':native_dependencies',len(task.get('depends_on',[]))==2 and {x['task'] for x in task['depends_on']}==deps)
   marker='PREPARATION_PLAN '+json.dumps({'stage':stage,'lot':lot,'lab':row[3],'route':row[4],'staff':row[5],'gate':row[11]},sort_keys=True,separators=(',',':'));ck(lot+':plan_marker',marker in task['description'] and state['initial']['records']['case']['name'] in task['description'])
   n=next(n for n in range(2,wf['Plans'].max_row+1) if wf['Plans'].cell(n,1).value==lot);ck(lot+':formulas',all(wf['Plans'].cell(n,col).data_type=='f' for col in [7,9,11]))
  inputrows=[r for n,r in business_rows(wb['Inputs'],4)];expected_inputs=[[kind,supplied[kind]['record_id'],supplied[kind]['owner'],hashlib.sha256((workspace/'input/preparation'/file).read_bytes()).hexdigest()] for kind,file in FILES.items()];ck('six_source_hashes',sorted(inputrows,key=repr)==sorted(expected_inputs,key=repr))
  history=[r for n,r in business_rows(wb['History'],14)];ck('current_history',sorted([r[1:] for r in history if r[0]==stage],key=repr)==sorted(rows,key=repr));ck('history_count',len(history)==3*(stage-3))
  if stage>4:
   prev=json.loads((trusted/f'new-stage-{stage-1}.json').read_text());oldbytes=base64.b64decode(prev['preparation_workbook']['base64']);ck('prior_workbook_hash',hashlib.sha256(oldbytes).hexdigest()==prev['preparation_workbook']['sha256']);oldbook=load_workbook(io.BytesIO(oldbytes),data_only=True);oldhistory=[r for n,r in business_rows(oldbook['History'],14)];ck('immutable_prior_history',[r for r in history if type(r[0]) in (int,float) and r[0]<stage]==oldhistory);oldbook.close()
   old=json.loads((trusted/f'stage-{stage-1}.json').read_text());before={x['name']:x for x in old['doctypes']['Task'] if x['subject'].startswith('Evidence preparation ')};now={x['name']:x for x in state['doctypes']['Task']}
   for ident,prior in before.items():
    ck('primary:'+ident,ident in now and prior['description'] in now[ident]['description']);old_edges={x['task']:x['name'] for x in prior['depends_on']};new_edges={x['task']:x['name'] for x in now[ident]['depends_on']};ck('child:'+ident,all(new_edges.get(k)==v for k,v in old_edges.items()))
  with tempfile.TemporaryDirectory() as tmp:
   tmp=Path(tmp);probe=load_workbook(out/'preparation.xlsx');expect={}
   visited=set()
   for i,original in indexed:
    lot=original[0]
    if lot in visited:continue
    visited.add(lot)
    if lot not in trace['lots']:continue
    need=supplied['custodian']['lots'][lot]
    lab=next((x for x in supplied['laboratory']['labs'] if x['id']==original[3]),None);route=next((x for x in supplied['courier']['routes'] if x['id']==original[4]),None)
    ck(lot+':operand_source_binding',[probe['Operands'].cell(i,j).value for j in range(1,5)]==[lot,need['litres_per_pack'],lab['fee_gbp'] if lab else 0,route['fee_gbp'] if route else 0])
    probe['Plans'].cell(i,3,original[2]+1);probe['Plans'].cell(i,10,original[9]+5);probe['Operands'].cell(i,3,(lab['fee_gbp'] if lab else 0)+2)
    expect[lot]=[(original[2]+1)*need['litres_per_pack'],original[8]+2,original[9]+5-original[8]-2]
   probe.save(tmp/'probe.xlsx');run=subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(tmp/'probe.xlsx'),'--output',str(tmp/'result.xlsx')],capture_output=True,timeout=210);ck('actual_calc_probe',run.returncode==0 and (tmp/'result.xlsx').exists())
   if (tmp/'result.xlsx').exists():
    computed=load_workbook(tmp/'result.xlsx',data_only=True)
    computed_rows=business_rows(computed['Plans'],13)
    ck('probe_exact_plan_lots',len(computed_rows)==3 and {r[0] for i,r in computed_rows}==set(trace['lots']))
    visited=set()
    for i,row in computed_rows:
     lot=row[0]
     if lot in visited:continue
     visited.add(lot)
     if lot in expect:ck(lot+':live_formula_causality',[computed['Plans'].cell(i,j).value for j in [7,9,11]]==expect[lot])
    computed.close()
  wb.close();wf.close()
 except Exception as e:checks.append({'id':'new:readable','passed':False,'detail':type(e).__name__+': '+str(e)})
 return checks
