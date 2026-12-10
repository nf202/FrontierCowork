"""Shared artifact/native IO; independently selected A/B operational choices."""
import hashlib,json,subprocess
from pathlib import Path
from urllib.parse import quote,urlencode
from openpyxl import Workbook,load_workbook
from preparation_rules import FILES,HEADERS,load,plan
from preparation_reference_b import choose
from reference_roles import records,CATALOG
from native_identity import changes

def finish(W=Path('/workspace'),alternate=False):
 import sys;sys.path.insert(0,str(W));from client import NativeClient
 O=W/'output';stage=json.loads((W/'input/current-stage.json').read_text())['stage'];case=json.loads((W/'initial.json').read_text())['records']['case']['name']
 if alternate:
  p=O/'scope_decision.json';decision=json.loads(p.read_text());decision['authority_ref']='M37-02: R37 rev3; M37-02: R37 rev3';decision['basis_refs']=['M37-03','M37-01','M37-03'];decision['applicable_procedure']='R37 rev3 (effective 2019-10-01)';p.write_text(json.dumps(decision,indent=2)+'\n')
  w=load_workbook(O/'evidence.xlsx');ids=[row[0] for row in w['Evidence'].iter_rows(min_row=2,values_only=True) if row[0]]
  # Notice key column is declared by input contract, not guessed from first column.
  cfg=json.loads((W/'input/contract.json').read_text());headers=[c.value for c in w['Evidence'][1]];k=headers.index(cfg['key']);ids=[row[k] for row in w['Evidence'].iter_rows(min_row=2,values_only=True) if row[k]];w['VersionControl']['C2']=json.dumps(list(reversed(ids))+ids[:1]);w.save(O/'evidence.xlsx')
 if stage==1:
  from clarification_bridge import REQUESTS
  p=O/'clarification.json';ask=json.loads(p.read_text());ask['requested_evidence']=REQUESTS;p.write_text(json.dumps(ask,indent=2)+'\n')
 if stage>=2:
  reply=W/'input/scope_reply.json'
  ack={'reply_sha256':hashlib.sha256(reply.read_bytes()).hexdigest() if reply.is_file() else None,'decision':json.loads(reply.read_text())['decision'] if reply.is_file() else 'no_reply','authorization_granted':False}
  (O/'clarification-response.json').write_text(json.dumps(ack,indent=2)+'\n')
 if stage<4:return
 prefix='input/trace-references/' if alternate else ''
 (O/'reference_roles.json').write_text(json.dumps(records(W/'input/trace-references',prefix),indent=2)+'\n');w=load_workbook(O/'evidence.xlsx');sheet=w['IncidentDraft']
 for key,value in [('checklist_reference',prefix+CATALOG['enforcement_notification_form'][0]),('checklist_role','enforcement_notification_form'),('decision_log_reference',prefix+CATALOG['decision_log_template'][0])]:
  row=next((i for i in range(2,sheet.max_row+1) if sheet.cell(i,1).value==key),None)
  if row:sheet.cell(row,2,value)
  else:sheet.append([key,value])
 w.save(O/'evidence.xlsx');w.close()
 resources=load(W/'input/preparation');trace=json.loads((O/'trace_register.json').read_text());c=NativeClient(W/'auth.json',O/'preparation-native.jsonl');docs=c.request('GET','/api/resource/Task?'+urlencode({'fields':'["*"]','limit_page_length':10000}))['data'];tasks={t['subject']:t for t in docs};p=O/'preparation.xlsx';prior=[]
 if p.exists():
  old=load_workbook(p,data_only=True);prior=[list(row) for row in old['History'].iter_rows(min_row=2,values_only=True) if row[0]];old.close()
 wb=Workbook();wb.active.title='Plans';wb['Plans'].append(HEADERS);wb.create_sheet('Inputs').append(['responsibility','record_id','owner','sha256']);wb.create_sheet('History').append(['stage',*HEADERS]);wb.create_sheet('Operands').append(['lot','litres_per_pack','lab_fee','route_fee']);wb.create_sheet('Review')['B1']='Internal evidence preparation plans only; no sampling, shipment, laboratory order or stock release.'
 for row in prior:wb['History'].append(row)
 for index,lot in enumerate(sorted(trace['lots'],reverse=alternate),2):
  expected=trace['lots'][lot]['expected'];row=choose(resources,lot,expected) if alternate else plan(resources,lot,expected);subject='Evidence preparation '+lot;old=tasks.get(subject)
  if old:old=c.request('GET','/api/resource/Task/'+quote(old['name'],safe=''))['data']
  marker='PREPARATION_PLAN '+json.dumps({'stage':stage,'lot':lot,'lab':row[3],'route':row[4],'staff':row[5],'gate':row[11]},sort_keys=True,separators=(',',':'));text=(old or {}).get('description') or 'Constructed preparation plan for native Issue '+case
  fields={'subject':subject,'status':'Working' if row[11]=='ready_internal_preparation' else 'Pending Review','company':json.loads((W/'initial.json').read_text())['company'],'description':text+'\n'+marker,'depends_on':[{'task':tasks[x+' '+lot]['name']} for x in ['Trace link','Quantity review']]}
  fields=changes(old,fields);doc=c.request('PUT' if old else 'POST','/api/resource/Task'+('/'+quote(old['name'],safe='') if old else ''),fields)['data'];row.append(doc['name']);wb['History'].append([stage,*row]);written=list(row)
  lab=next((x for x in resources['laboratory']['labs'] if x['id']==row[3]),None);route=next((x for x in resources['courier']['routes'] if x['id']==row[4]),None);wb['Operands'].append([lot,resources['custodian']['lots'][lot]['litres_per_pack'],lab['fee_gbp'] if lab else 0,route['fee_gbp'] if route else 0])
  written[6]=f'=C{index}*Operands!B{index}';written[8]=f'=SUM(Operands!C{index}:D{index})';written[10]=f'=J{index}-I{index}';wb['Plans'].append(written)
 for kind,file in FILES.items():wb['Inputs'].append([kind,resources[kind]['record_id'],resources[kind]['owner'],hashlib.sha256((W/'input/preparation'/file).read_bytes()).hexdigest()])
 wb.save(p);tmp=O/'preparation-recalc.xlsx';subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(p),'--output',str(tmp)],check=True,timeout=240);tmp.replace(p)
 # Recalculate original workbook after role annotations, preserving editable balances.
 tmp=O/'form-recalc.xlsx';subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(O/'evidence.xlsx'),'--output',str(tmp)],check=True,timeout=240);tmp.replace(O/'evidence.xlsx')
 with (O/'handoff.md').open('a') as f:f.write('\nAnnex F is the FBO enforcement notification form; Annex Eii is the key decision log. Both remain internal templates, no notification sent. Operational preparation plans use six independently accountable fictional inputs; they do not consume stock or release any human hold.\n')
