"""New native/evidence predicates. Original grader remains additive and intact."""
import io,json,hashlib,math,datetime
from decimal import Decimal
from pathlib import Path
from openpyxl import load_workbook
from resource_rules import decisions

def digest(b):return hashlib.sha256(b).hexdigest()
def unpack(files,name,cached=True):return load_workbook(io.BytesIO(files[name]),data_only=cached,read_only=False)
def validate_new(spec,native,prior,files,trusted,resources):
 checks=[];extra=set()
 def ck(name,value):checks.append({'name':'candidate:'+name,'passed':bool(value)})
 tasks={t['subject']:t for t in native['doctypes']['Task']};projects={p['name']:p for p in native['doctypes']['Project']}
 known={r['release_id'] for r in spec['rows']};expected=decisions(resources,known)
 w=unpack(files,'procurement.xlsx');wf=unpack(files,'procurement.xlsx',False)
 try:
  table={r[0]:list(r) for r in w['Responsibilities'].iter_rows(min_row=2,values_only=True) if r[0]}
  ck('responsibility_unique_rows',len(table)==len(expected)==sum(bool(r[0]) for r in w['Responsibilities'].iter_rows(min_row=2,values_only=True)))
  for row in expected:
   name=row['subject'];extra.add(name);task=tasks.get(name,{});deps=[tasks.get('B23 batch gate '+r,{}).get('name') for r in row['release_ids']]
   # Owner readiness AND all upstream native gates are causal; base source held
   # tasks remain held even where an operational work order is ready.
   blocked=row['status']!='Working' or any(tasks.get('B23 batch gate '+r,{}).get('status')!='Working' for r in row['release_ids'])
   wanted='Pending Review' if blocked else 'Working'
   ck(name+':native_dependencies',None not in deps and sorted(x['task'] for x in task.get('depends_on',[]))==sorted(deps))
   ck(name+':native_business_fields',task.get('status')==wanted and task.get('priority')==row['priority'] and str(task.get('exp_end_date'))[:10]==row['due'] and task.get('expected_time')==row['expected_time'] and task.get('company')==native['initial']['company'])
   ck(name+':project',task.get('project')==tasks.get('B23 batch gate '+row['release_ids'][0],{}).get('project'))
   key=row['resource_id']+':'+row['record_id'];got=table.get(key,[])
   want=[key,row['owner'],','.join(row['release_ids']),task.get('name'),wanted,row['reason'],row['priority'],row['due'],int(blocked),int(not blocked)]
   ck(key+':workbook_native_record',got==want)
  ck('responsibility_formulas',all(wf['Responsibilities'].cell(i,10).data_type=='f' for i in range(2,len(expected)+2)))
 except (KeyError,ValueError,TypeError,IndexError) as e:ck('responsibility_table_'+type(e).__name__,False)
 if spec['stage']==3:
  event=spec['candidate_event'];subject=event['new_task_subject'];extra.add(subject);known=trusted.get('known')
  ck('known_historical_chain',known is not None and known['event']==spec['candidate_event'] and known['authorization']==spec['candidate_answer'])
  if known:
   answer=known['authorization']
   keys=event['object_keys'];rows={r['ocid']+'|'+r['section']+'|'+r['object_id']:r for r in spec['rows']}
   a,b=[rows[k] for k in keys];amounts=[Decimal(json.loads(r['value.amount'])) for r in [a,b]]
   task=tasks.get(subject,{});deps=[tasks.get('B23 evidence contracts/'+r['object_id'],{}).get('name') for r in [a,b]]
   ck('joint_task_exact_two_contract_dependencies',len(task.get('depends_on',[]))==2 and set(x['task'] for x in task.get('depends_on',[]))==set(deps) and None not in deps)
   ck('joint_task_scope_status',task.get('status')=='Working' and task.get('company')==native['initial']['company'] and task.get('expected_time')==1 and task.get('project')==tasks.get('B23 batch gate '+b['release_id'],{}).get('project'))
   try:
    comparison=list(w['Comparison'].iter_rows(min_row=2,values_only=True));ck('one_comparison',len(comparison)==1);v=comparison[0]
    ck('comparison_identity',[v[0],v[1],v[2]]==[event['event_id'],*keys] and v[5]==json.loads(a['value.currency'])==json.loads(b['value.currency']))
    ck('comparison_exact_source_amounts',Decimal(str(v[3]))==amounts[0] and Decimal(str(v[4]))==amounts[1])
    ck('comparison_delta_ratio',abs(Decimal(str(v[6]))-(amounts[1]-amounts[0]))<Decimal('0.000001') and abs(Decimal(str(v[7]))-amounts[1]/amounts[0])<Decimal('0.00000001'))
    ck('comparison_authority_binding',v[8]==answer['comparison_basis'] and v[9]==answer['permission_scope'] and v[10]==task.get('name') and v[11]==trusted['scenario_sha256'])
    ck('comparison_editable_links_and_calculation',all(wf['Comparison'].cell(2,col).data_type=='f' for col in [4,5,7,8]))
   except (KeyError,TypeError,ValueError,IndexError,ArithmeticError) as e:ck('comparison_'+type(e).__name__,False)
 else:
  ck('no_future_comparison_before_event','Comparison' not in w and not any(t.startswith('B23 paired amount') for t in tasks))
 w.close();wf.close()
 return checks,extra

def from_paths(spec,state,prior,workspace=Path('/workspace'),trusted_root=Path('/trusted-state/clarification')):
 observed={key:json.loads((workspace/'input/responsibilities'/name).read_text()) for key,name in __import__('resource_rules').RESOURCE_FILES.items()}
 resources=spec['responsibility_inputs']
 files={name:(workspace/'output'/name).read_bytes() for name in ['procurement.xlsx','review_queue.xlsx','review_queue.csv','native_links.csv']}
 from known_scenario import load,SCENARIO_SHA256,archive
 known=load(workspace/'input/known-scenario.json');archive(workspace/'input/checkpoints')
 trusted={'known':known,'scenario_sha256':SCENARIO_SHA256}
 checks,extra=validate_new(spec,state,prior,files,trusted,resources)
 checks.append({'name':'candidate:independent_owner_inputs_unchanged','passed':observed==resources})
 return checks,extra
