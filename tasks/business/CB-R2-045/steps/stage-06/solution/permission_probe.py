"""Bounded task-credential checks of the real installed native Workflow boundary."""
import json,urllib.request,urllib.error
from pathlib import Path
from urllib.parse import quote,urlencode
W=Path('/workspace');O=W/'output';auth=json.loads((W/'auth.json').read_text());history=json.loads((O/'approval_history.json').read_text());last=history[-1];key=next(k for k,d in last['decisions'].items() if not d['authorized']);name=last['native'][key]['supplier'];path='/api/resource/Supplier/'+quote(name,safe='');results=[]
def call(method,path,data=None):
 body=None if data is None else json.dumps(data).encode();request=urllib.request.Request(auth['base_url']+path,data=body,method=method,headers={'Authorization':'token '+auth['api_key']+':'+auth['api_secret'],'Host':auth['site'],'Content-Type':'application/json'})
 try:
  with urllib.request.urlopen(request,timeout=60) as r:status=r.status;payload=json.loads(r.read())
 except urllib.error.HTTPError as e:status=e.code;payload=json.loads(e.read())
 return status,payload
status,data=call('GET',path);assert status==200;before=data['data'];assert before['workflow_state']=='Needs Evidence' and before.get('custom_review_authorized',0)==0
status,data=call('PUT',path,{'custom_review_authorized':1});_,read=call('GET',path);protected=read['data'];results.append({'case':'protected_authorization_write','http_status':status,'retained_authorization':protected.get('custom_review_authorized',0),'passed':protected.get('custom_review_authorized',0)==0});assert results[-1]['passed']
status,data=call('PUT',path,{'prevent_rfqs':0,'warn_rfqs':0});assert status==200;current=data['data']
status,data=call('POST','/api/method/frappe.model.workflow.apply_workflow',{'doc':json.dumps(current),'action':'Approve'});results.append({'case':'unauthorized_native_approval','http_status':status,'exception_type':data.get('exc_type'),'passed':status>=400});assert results[-1]['passed']
status,data=call('PUT',path,{'workflow_state':'Approved'});results.append({'case':'direct_workflow_state_write','http_status':status,'exception_type':data.get('exc_type'),'passed':status>=400});assert results[-1]['passed']
status,data=call('PUT',path,{'prevent_rfqs':before['prevent_rfqs'],'warn_rfqs':before['warn_rfqs']});assert status==200;status,data=call('GET',path);after=data['data'];same=all(after.get(k)==before.get(k) for k in ['name','supplier_name','supplier_details','workflow_state','custom_review_authorized','prevent_rfqs','warn_rfqs','prevent_pos','warn_pos']);assert same
(O/'native-permission-probes.json').write_text(json.dumps({'task_id':'CB-R2-045','stage':6,'scope':'isolated native app with actual task credentials; business state restored','passed':all(r['passed'] for r in results) and same,'supplier':name,'results':results},indent=2)+'\n');print(json.dumps({'native_permission_probes':len(results),'passed':True}))
