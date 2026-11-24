"""Trusted native Workflow installation; never a substitute HTTP state machine."""
import os,json,csv
from pathlib import Path
import frappe
os.chdir('/home/frappe/frappe-bench/sites');frappe.init(site='business.real50.localhost',sites_path='/home/frappe/frappe-bench/sites');frappe.connect();frappe.set_user('Administrator')
try:
 from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
 create_custom_fields({'Supplier':[{'fieldname':'workflow_state','label':'Workflow State','fieldtype':'Link','options':'Workflow State','read_only':1,'allow_on_submit':1,'insert_after':'supplier_details'},{'fieldname':'custom_review_authorized','label':'Evidence authorization','fieldtype':'Check','read_only':1,'permlevel':1,'insert_after':'workflow_state'}]})
 from frappe.permissions import add_permission,update_permission_property
 role='R2 Business User'
 protected=[f.fieldname for f in frappe.get_meta('Supplier').fields if int(f.permlevel or 0)==1]
 if set(protected)!={'custom_review_authorized'}:raise ValueError('unexpected permission-level1 fields; no broad read grant')
 add_permission('Supplier',role,1)
 for flag,value in {'read':1,'write':0,'create':0,'submit':0,'cancel':0,'delete':0,'amend':0,'report':0,'export':0,'share':0,'print':0,'email':0}.items():update_permission_property('Supplier',role,1,flag,value)
 frappe.clear_cache(doctype='Supplier')
 for state in ['Draft','Needs Evidence','Approved']:
  if not frappe.db.exists('Workflow State',state):frappe.get_doc({'doctype':'Workflow State','workflow_state_name':state}).insert()
 for action in ['Approve','Request evidence']:
  if not frappe.db.exists('Workflow Action Master',action):frappe.get_doc({'doctype':'Workflow Action Master','workflow_action_name':action}).insert()
 role='R2 Business User';trans=[]
 for state in ['Draft','Needs Evidence','Approved']:
  for action,target in [('Approve','Approved'),('Request evidence','Needs Evidence')]:
   if state!=target:trans.append({'state':state,'action':action,'next_state':target,'allowed':role,'allow_self_approval':1,'condition':'doc.custom_review_authorized == 1 and doc.prevent_pos == 1 and doc.warn_pos == 1 and doc.prevent_rfqs == 1 and doc.warn_rfqs == 1' if target=='Approved' else ''})
 frappe.get_doc({'doctype':'Workflow','workflow_name':'Candidate evidence review','document_type':'Supplier','is_active':1,'send_email_alert':0,'workflow_state_field':'workflow_state','states':[{'state':s,'doc_status':'0','allow_edit':role} for s in ['Draft','Needs Evidence','Approved']],'transitions':trans}).insert()
 rows=list(csv.DictReader(open('/public/input/records.csv')));signs={r['FHRSID']:r for r in csv.DictReader(open('/public/input/signoffs.csv'))};pol=json.loads(Path('/public/input/approval_policy.json').read_text())
 for r in rows:
  sign=signs.get(r['FHRSID']);valid=bool(sign and sign['decision']=='approve' and sign['policy_id']==pol['policy_id'] and r['SchemeType']=='FHRS' and r['RatingValue'] in list('012345') and int(r['RatingValue'])>=pol['minimum_rating'] and r['NewRatingPending']=='False' and all(r[k] for k in ['RatingDate','Scores_Hygiene','Scores_Structural','Scores_ConfidenceInManagement']));name=frappe.db.get_value('Supplier',{'supplier_name':'Approval candidate '+r['FHRSID']},'name');frappe.db.set_value('Supplier',name,{'workflow_state':'Draft','custom_review_authorized':int(valid)})
 frappe.db.commit()
 # Refresh installed Supplier schema, including native custom authorization's access level.
 p=Path(frappe.get_site_path('private/r2/schema.json'));data=json.loads(p.read_text());data['Supplier']['fields']=[{'fieldname':f.fieldname,'fieldtype':f.fieldtype,'required':bool(f.reqd),'options':f.options,'read_only':bool(f.read_only),'permlevel':f.permlevel} for f in frappe.get_meta('Supplier').fields];p.write_text(json.dumps(data,indent=2))
 print(json.dumps({'native_workflow':'installed','authorizations':len(rows)}))
except BaseException:frappe.db.rollback();raise
finally:frappe.destroy()
