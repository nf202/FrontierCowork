"""Host-invoked trusted native authorization update; never performs solver transitions."""
import csv,hashlib,json,os,sys
from pathlib import Path
import frappe
from model import evaluate,HOLD_NOTE
stage=int(sys.argv[1]);root=Path('/runtime/regional');data=json.loads((root/'candidates.json').read_text());cfg=json.loads((root/f'phase-{stage}.json').read_text());rows=data['rows'];pub=data['publications'];decisions,_=evaluate(rows,pub,cfg['policy'],cfg['attestations'],cfg['delegations'],cfg['revocations'],cfg['holds'])
os.chdir('/home/frappe/frappe-bench/sites');frappe.init(site='business.real50.localhost',sites_path='/home/frappe/frappe-bench/sites');frappe.connect();frappe.set_user('Administrator')
try:
 changes=[]
 for r in rows:
  key=r['FHRSID'];label='Approval candidate '+key;name=frappe.db.get_value('Supplier',{'supplier_name':label},'name');created=False
  if not name:
   doc=frappe.get_doc({'doctype':'Supplier','supplier_name':label,'supplier_type':'Company','supplier_group':'All Supplier Groups','prevent_pos':1,'warn_pos':1,'prevent_rfqs':1,'warn_rfqs':1,'supplier_details':'Constructed regional approval candidate; public FHRSID '+key+'; no real trading relationship or official safety certification.'}).insert();name=doc.name;created=True
  before=frappe.db.get_value('Supplier',name,['workflow_state','supplier_details'],as_dict=True);update={'custom_review_authorized':decisions[key]['authorized']}
  if not decisions[key]['authorized']:update.update(prevent_rfqs=1,warn_rfqs=1)
  if key in cfg['holds'] and HOLD_NOTE not in (before.supplier_details or ''):update['supplier_details']=(before.supplier_details or '')+'\n'+HOLD_NOTE
  frappe.db.set_value('Supplier',name,update);changes.append({'FHRSID':key,'supplier':name,'created':created,'prior_workflow_state':before.workflow_state,'authorized':decisions[key]['authorized'],'rfq_closed_by_controller':not bool(decisions[key]['authorized'])})
 frappe.db.commit();receipt={'task_id':'CB-R2-045','stage':stage,'origin':'trusted_internal_authorization_controller','policy_id':cfg['policy']['policy_id'],'config_sha256':hashlib.sha256((root/f'phase-{stage}.json').read_bytes()).hexdigest(),'source_sha256':{x['file']:x['sha256'] for x in pub},'changes':changes,'workflow_transitions_performed':False}
 with Path(f'/trusted-state/incoming-stage-{stage}.json').open('x') as f:json.dump(receipt,f,indent=2);f.write('\n')
 print(json.dumps({'stage':stage,'candidates':len(rows),'authorized':sum(d['authorized'] for d in decisions.values()),'workflow_transitions_performed':False}))
except BaseException:frappe.db.rollback();raise
finally:frappe.destroy()
