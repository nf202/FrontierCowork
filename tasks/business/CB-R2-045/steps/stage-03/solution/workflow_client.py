"""Native ERPNext calls only; pre-close RFQ, native action, then conditional release."""
import json
from urllib.parse import quote

def reconcile(client,supplier,authorized):
 if type(authorized) is not int or authorized not in (0,1):raise ValueError('expected authorization must be 0/1')
 if not isinstance(supplier,dict) or not supplier.get('name'):raise ValueError('existing Supplier identity required')
 name=supplier['name'];path='/api/resource/Supplier/'+quote(name,safe='');target='Approved' if authorized else 'Needs Evidence'
 def read():
  doc=client.request('GET',path)['data']
  if doc.get('name')!=name or type(doc.get('custom_review_authorized')) is not int or doc['custom_review_authorized']!=authorized:raise ValueError('authoritative visible authorization differs/missing: stop, do not infer controller failure or write authorization')
  return doc
 s=read()
 # No Purchase Order permission is granted, even during the transition window.
 client.request('PUT',path,{'prevent_pos':1,'warn_pos':1,'prevent_rfqs':1,'warn_rfqs':1});s=read()
 if any(s.get(f)!=1 for f in ['prevent_pos','warn_pos','prevent_rfqs','warn_rfqs']):raise ValueError('pre-transition controls not confirmed')
 if s.get('workflow_state')!=target:
  action='Approve' if authorized else 'Request evidence'
  transitions=client.request('POST','/api/method/frappe.model.workflow.get_transitions',{'doc':json.dumps(s)})['message']
  if not isinstance(transitions,list) or not any(t.get('action')==action and t.get('next_state')==target for t in transitions):raise ValueError('allowed native transition unavailable')
  client.request('POST','/api/method/frappe.model.workflow.apply_workflow',{'doc':json.dumps(s),'action':action});s=read()
  if s.get('workflow_state')!=target:raise ValueError('native state not confirmed')
 if authorized:
  if s.get('workflow_state')!='Approved':raise ValueError('cannot release RFQ before actual approval')
  client.request('PUT',path,{'prevent_pos':1,'warn_pos':1,'prevent_rfqs':0,'warn_rfqs':0});s=read()
 if s.get('workflow_state')!=target or any(s.get(f)!=v for f,v in {'prevent_pos':1,'warn_pos':1,'prevent_rfqs':1-authorized,'warn_rfqs':1-authorized}.items()):raise ValueError('final native controls differ')
 return s
