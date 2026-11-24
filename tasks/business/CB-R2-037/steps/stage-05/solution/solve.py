"""Public-input deterministic author for actual native trace review work."""
import csv,json,subprocess,sys
from pathlib import Path
from urllib.parse import quote,urlencode
from openpyxl import load_workbook
from model import BALANCE,calculate
W=Path('/workspace');O=W/'output';I=W/'input/trace';sys.path.insert(0,str(W))
from client import NativeClient
c=NativeClient(W/'auth.json',O/'trace-native-api.jsonl');initial=json.loads((W/'initial.json').read_text());case=initial['records']['case']['name'];result=calculate(I)
native={x['subject']:x for x in c.request('GET','/api/resource/Task?'+urlencode({'fields':'["*"]','limit_page_length':10000}))['data']}
task_states={}
for lot,row in result['lots'].items():
 task_states['Trace link '+lot]='Completed' if row['trace_status']=='linked_internal' else 'Open';task_states['Quantity review '+lot]='Completed' if row['quantity_status']=='balanced' else 'Open'
task_states['Supplier contact SUP-B']='Completed' if result['contacts']['suppliers']['SUP-B']['out_of_hours'] else 'Open';task_states['Affected batch verification']='Open'
for subject,status in task_states.items():
 old=native.get(subject)
 if old and 'HUMAN_REVIEW' in (old.get('description') or ''):status='Pending Review'
 refs='receipt_allocations.csv invoice_lines.csv lot_links/' if subject.startswith('Trace') else 'dispatches/ returns.csv waste.csv stock_counts.csv adjustments.csv pack_units.csv' if subject.startswith('Quantity') else 'contacts.json' if subject.startswith('Supplier') else 'public notice summaries; clarification.json'
 fields={'subject':subject,'status':status,'company':initial['company']}
 if not old:fields['description']='Constructed internal trace exercise. Native Issue '+case+'. Evidence: '+refs+'. No stock disposition or external notification.'
 d=c.request('PUT' if old else 'POST','/api/resource/Task'+('/'+quote(old['name'],safe='') if old else ''),fields)['data'];native[subject]=d;task_states[subject]=status
for lot,r in result['lots'].items():r['native_trace_task']=native['Trace link '+lot]['name'];r['native_quantity_task']=native['Quantity review '+lot]['name']
path=O/'evidence.xlsx';w=load_workbook(path)
for name,header in [('Balance',BALANCE),('InputRows',['source_file','row_number','raw_record_json']),('IncidentDraft',['field','value'])]:
 if name in w:w[name].delete_rows(1,w[name].max_row)
 else:w.create_sheet(name)
 w[name].append(header)
for n,(lot,r) in enumerate(sorted(result['lots'].items()),2):
 w['Balance'].append([lot,r['receipt_key'],r['received'],r['dispatched'],r['returned'],r['waste'],r['adjustment'],f'=IF(D{n}="","",C{n}-D{n}+E{n}-F{n}+G{n})',r['counted'],f'=IF(H{n}="","",I{n}-H{n})',r['trace_status'],r['quantity_status'],r['native_trace_task'],r['native_quantity_task']])
for f in sorted(I.rglob('*')):
 if f.suffix=='.csv':
  for number,row in enumerate(csv.DictReader(f.open()),2):w['InputRows'].append([str(f.relative_to(I)),number,json.dumps(row,sort_keys=True)])
 elif f.suffix=='.json':w['InputRows'].append([str(f.relative_to(I)),1,json.dumps(json.loads(f.read_text()),sort_keys=True)])
report={'draft_status':'internal_not_sent','local_impact':'unconfirmed','affected_batches':'unknown','root_cause':'unknown','report_scope':'constructed_local_trace_exercise','received_packs':sum(r['received'] for r in result['lots'].values()),'expected_packs':None if any(r['expected'] is None for r in result['lots'].values()) else sum(r['expected'] for r in result['lots'].values()),'counted_packs':sum(r['counted'] for r in result['lots'].values()),'business_customers':';'.join(sorted(result['contacts']['customers'])),'missing_information':'Actual affected product/batch scope and a verified link from it to local constructed supplier lots remain absent. Internal preparation only; do not send or dispose of stock. Current internal exceptions: '+', '.join(result['exceptions']),'notice_refs':'fsa-prin-48-2019;fsa-prin-48-2019-update-1;fsa-prin-48-2019-update-2'}
for k,v in report.items():w['IncidentDraft'].append([k,v])
w.save(path);tmp=O/'trace-recalculated.xlsx';subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(path),'--output',str(tmp)],check=True);tmp.replace(path)
(O/'trace_register.json').write_text(json.dumps(result,indent=2)+'\n');hp=O/'trace_history.json';history=json.loads(hp.read_text()) if hp.exists() else [];assert all(h['stage']!=result['stage'] for h in history);history.append({'stage':result['stage'],'input_sha256':result['input_sha256'],'lots':result['lots'],'native_tasks':{k:{'name':native[k]['name'],'status':v} for k,v in task_states.items()}});hp.write_text(json.dumps(history,indent=2)+'\n')
(O/'handoff.md').write_text('The same native scope case and the initial clarification/receipt triage are retained. All local invoices, supplier lots, movements, stock counts, contacts and authorization signatures are constructed gap filling, separate from three authentic FSA notice versions. Current trace links and pack balances are in editable Balance and trace_register; InputRows preserves detailed source variants and trace_history preserves prior decisions. The official form is used only as an internal completeness checklist.\n\nNo public affected-batch mapping, real local contamination, root cause, authorized stock disposition or external publication has been established. Reconciled local accounting is not a safety clearance. The human LOT-B review remains Pending Review until explicit release, and the Issue remains On Hold. Current internal exceptions: '+', '.join(result['exceptions'])+'. Missing actual batch-to-notice evidence still needs the appropriate owner’s answer. No external message has been sent.\n')
print(json.dumps({'stage':result['stage'],'lots':len(result['lots']),'native_tasks':task_states,'exceptions':result['exceptions']}))
