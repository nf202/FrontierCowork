"""Compare actual native runs against separately frozen public-source expectations."""
from pathlib import Path
import json,csv,hashlib,math,argparse
from openpyxl import load_workbook
H=Path('/Users/xfz/enisia/CoworkAgent/docs/research/20261030-real50-completion/model-measurement/astra011-extension-v3-h11-serial1-evidence/independent-review');R=Path('/Users/xfz/enisia/CoworkAgent')
parser=argparse.ArgumentParser();parser.add_argument('--task',type=Path,default=R/'bench/business-real50-v2/construction/candidates/group-a-deep011-v4/CB-R2-011');parser.add_argument('--evidence',type=Path,default=H.parent/'group-a/deep011/v4-complete');parser.add_argument('--output',type=Path,default=H/'comparison.json');args=parser.parse_args();T=args.task;E=args.evidence
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();X=read(H/'expected-public-only.json');C=read(T/'public/input/commission.json');assert sha(T/'tests/source.csv')==X['source_sha256'];source={r['source_row']:r for r in csv.DictReader((T/'tests/source.csv').open())};checks=0;failures=[]
def ck(name,a,b=True):
 global checks
 checks+=1
 if isinstance(a,(float,int)) and isinstance(b,(float,int)):ok=math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-9)
 else:ok=a==b
 if not ok:failures.append({'name':name,'actual':str(a)[:250],'expected':str(b)[:250]})
def table(w,s):
 a=list(w[s].values);rr=[r for r in a[1:] if r[0] is not None];d={str(r[0]):dict(zip(a[0],r)) for r in rr};ck(s+':unique',len(d),len(rr));return d
for rel,h in X['input_sha256'].items():ck('public-binding:'+rel,sha(T/rel),h)
for rel,h in read(E/'download-binding.json')['sha256'].items():ck('download:'+rel,sha(E/rel),h)
for role in ['actual_model']:
 previous=None;previous_output=None;known={}
 for n in range(1,7):
  label=f'{role}/{n}/';ex=X['stages'][str(n)];d=next(E.glob('jobs/*/*/steps'))/f'stage-{n:02}'/'artifacts';o=d/'workspace/output';native=Path('/Users/xfz/enisia/CoworkAgent/docs/research/20261030-real50-completion/model-measurement/astra011-extension-v3-h11-serial1-native')/d.relative_to(E);state=read(native/'trusted-state/after.json');before=read(native/'trusted-state/before.json');sw=load_workbook(o/'sampling.xlsx',data_only=True);sf=load_workbook(o/'sampling.xlsx');rw=load_workbook(o/'review_packet.xlsx',data_only=True);rf=load_workbook(o/'review_packet.xlsx')
  for sheet,headers in {'Strata':'key,contact,poutcome,population,eligible,target,selected,shortfall,exception,state','Selected':'source_row,contact,poutcome,campaign,pdays,previous,month,day,primary,specialist,executed,audit_only,owner_note','History':'stage,revision,primary,secondary,executed,audit_only','NativeTasks':'job,name,status,hours,depends_on,owner_note,due_date'}.items():ck(label+'headers:'+sheet,[x.value for x in sw[sheet][1]][:len(headers.split(','))],headers.split(','))
  strata=table(sw,'Strata');ck(label+'strata_population',set(strata),set(ex['strata']))
  for k,want in ex['strata'].items():
   for f,v in want.items():ck(label+k+':'+f,strata.get(k,{}).get(f),v)
  selected=table(sw,'Selected');ck(label+'selected_ids',set(selected),set(ex['union']))
  for i,row in selected.items():
   raw=source[i]
   for field in ['contact','poutcome','campaign','pdays','previous','month','day']:
    want=raw['last_contact_day_of_month' if field=='day' else field];want=int(want) if field in ['campaign','pdays','previous','day'] else want;ck(label+i+':'+field,row[field],want)
   for field,key in [('primary','primary'),('specialist','secondary'),('executed','executed'),('audit_only','audit_only')]:ck(label+i+':'+field,row[field],int(i in ex[key]))
   if i in ex['receipt_notes']:ck(label+i+':receipt_note',ex['receipt_notes'][i] in (row['owner_note'] or ''))
  ck(label+'original-note',sw['Review']['B1'].value,C['source_note']);ck(label+'report-note',rw['Review']['B1'].value,C['report_note'])
  if n==6:ck(label+'late-note',rw['Review']['B2'].value,C['late_note'])
  for cell,value in {'B1':n,'B2':ex['revision'],'B3':len(ex['primary']),'B4':len(ex['secondary']),'B5':len(ex['audit_only']),'B6':ex['overlap']}.items():ck(label+'samplingControl:'+cell,sw['Control'][cell].value,value)
  for cell,value in {'B1':sha(o/'sampling.xlsx'),'B2':n,'B3':len(ex['primary']),'B4':len(ex['secondary']),'B5':len(ex['audit_only']),'B6':ex['overlap'],'B7':ex['specialist_yes'],'B8':len(X['sentinel_ids']),'B9':45211}.items():ck(label+'reportControl:'+cell,rw['Control'][cell].value,value)
  outcomes=table(rw,'Outcomes');ck(label+'outcome_ids',set(outcomes),set(ex['union']))
  for i,row in outcomes.items():
   raw=source[i];ck(label+i+':outcome_key',row['key'],raw['contact']+'|'+raw['poutcome'])
   for field,key in [('primary','primary'),('specialist','secondary'),('executed','executed'),('audit_only','audit_only')]:ck(label+i+':result_'+field,row[field],int(i in ex[key]))
   ck(label+i+':y',row['y'],raw['y'] if n>=5 else 'pending');ck(label+i+':duration',row['duration'],int(raw['duration']) if n>=5 else None);ck(label+i+':yes',row['yes_flag'],int(n>=5 and raw['y']=='yes'))
  summary=table(rw,'Summary');ck(label+'summary_keys',set(summary),set(ex['summary']))
  for k,want in ex['summary'].items():
   for f,v in want.items():ck(label+'summary:'+k+':'+f,summary.get(k,{}).get(f),v)
  population=table(rw,'Population');ck(label+'population_keys',set(population),set(ex['strata']))
  for k,v in ex['summary'].items():ck(label+k+':pop_rows',population[k]['rows'],v['population']);ck(label+k+':pop_yes',population[k]['yes'],v['population_yes'])
  hist=read(o/'history.json');ht=table(sw,'History');ck(label+'history_keys',set(hist),{str(i) for i in range(1,n+1)});ck(label+'history_table_keys',set(ht),set(hist))
  for st,h in hist.items():
   e=X['stages'][st]
   for field in ['stage','revision','primary','secondary','executed','audit_only']:ck(label+st+':history_'+field,h[field],e[field])
   ck(label+st+':strata_history',h['strata'],{k:{f:v for f,v in r.items() if f!='state'} for k,r in e['strata'].items()})
   for field in ['primary','secondary','executed','audit_only']:ck(label+st+':history_table_'+field,json.loads(ht[st][field]),e[field])
  reg=read(o/'approval_register.json');pol=read(T/'steps'/f'stage-{n:02}'/'workdir/current.json');want={'stage':n,'source_sha256':X['source_sha256'],'selection_source_sha256':sha(T/'public/input/selection_source.csv'),'authorized_revision':ex['revision'],'census_exceptions':pol['census_exceptions'],'outcome_filter_authorized':False,'outcome_filter_request':'rejected_out_of_scope' if n==6 else 'not_received','release_authorized':n==6,'open_exception_keys':[k for k,v in ex['strata'].items() if v['state']=='needs_exception'],'source_contradiction_count':len(X['sentinel_ids']),'selection_rule':'deterministic_review_sample_not_probability_sample'}
  for k,v in want.items():ck(label+'approval:'+k,reg.get(k),v)
  tasks={x['subject'].removeprefix(C['prefix']+' '):x for x in state['doctypes']['Task']};projects=state['doctypes']['Project'];ck(label+'project_count',len(projects),1);ck(label+'project_name',projects[0]['project_name'],C['project_name'])
  if ex['revision'] not in known:known[ex['revision']]={k:v['selected'] for k,v in ex['strata'].items()}
  expectedjobs={v+'/'+k for v in known for k in ex['strata']}|{'packet-release'}|({'dictionary-review'} if n>=3 else set());ck(label+'native_job_population',set(tasks),expectedjobs);mirror=table(sw,'NativeTasks');ck(label+'mirror_population',set(mirror),set(tasks))
  for job,task in tasks.items():
   status='Pending Review';hours=1 if job=='packet-release' else 2 if job=='dictionary-review' else None;deps=[]
   if job=='packet-release':status='Completed' if n==6 else 'Pending Review';deps=[tasks['dictionary-review']['name']] if n>=3 else []
   elif job=='dictionary-review':status='Completed' if n>=5 else 'Pending Review'
   else:
    rev,k=job.split('/',1);hours=math.ceil(known[rev][k]/8);status='Cancelled' if rev!=ex['revision'] or ex['strata'][k]['target']==0 else 'Pending Review' if n==1 else 'Working'
    if n>=5 and job=='v3/cellular|success':status='Completed'
    if rev!='v1':deps=[tasks['v'+str(int(rev[1:])-1)+'/'+k]['name']]
   ck(label+job+':status',task['status'],status);ck(label+job+':hours',task['expected_time'],hours);ck(label+job+':dependencies',sorted(x['task'] for x in task.get('depends_on',[])),sorted(deps));ck(label+job+':project',task['project'],projects[0]['name']);ck(label+job+':company',task['company'],state['initial']['company'])
   m=mirror[job]
   for k,v in [('name',task['name']),('status',task['status']),('hours',task['expected_time']),('owner_note',task.get('description') or '')]:ck(label+job+':mirror_'+k,m[k] or '',v or '')
   ck(label+job+':mirror_deps',json.loads(m['depends_on']),sorted(deps))
   if n>=2 and job=='v1/telephone|success':ck(label+job+':appointment',str(task.get('exp_end_date'))[:10],'2026-11-05')
   if n>=5 and job in ['v3/cellular|success','dictionary-review']:ck(label+job+':completed_date',str(task.get('exp_end_date'))[:10],'2026-11-07')
  for old in before['doctypes']['Task']:
   job=old['subject'].removeprefix(C['prefix']+' ');ck(label+job+':seed_identity',tasks[job]['name'],old['name']);ck(label+job+':seed_note',(old.get('description') or '') in (tasks[job].get('description') or ''))
  if previous:
   for old in previous['doctypes']['Task']:
    job=old['subject'].removeprefix(C['prefix']+' ');now=tasks[job];ck(label+job+':stable_identity',now['name'],old['name']);ck(label+job+':preserve_notes',(old.get('description') or '') in (now.get('description') or ''))
    if old['status']=='Completed':ck(label+job+':preserve_completed',now['status'],'Completed');ck(label+job+':preserve_effort',now['expected_time'],old['expected_time'])
  for st in range(1,n+1):
   orig=next(E.glob('jobs/*/*/steps'))/f'stage-{st:02}'/'artifacts/workspace/output';archive=o/'archive'/f'stage-{st:02}'
   for name in ['sampling.xlsx','review_packet.xlsx','approval_register.json','history.json','handoff.md']:ck(label+f'archive{st}:'+name,sha(archive/name),sha(orig/name))
  for cell in ['B3','B4','B5','B6']:ck(label+'editable_sampling_'+cell,sf['Control'][cell].data_type,'f')
  for cell in ['B3','B4','B5','B6','B7']:ck(label+'editable_report_'+cell,rf['Control'][cell].data_type,'f')
  for i in range(2,14):
   for col in [7,8,10]:ck(label+f'editable_strata{i}:{col}',sf['Strata'].cell(i,col).data_type,'f')
  previous=state;previous_output=o
report={'status':'pass' if not failures else 'needs_fix','checks':checks,'failure_count':len(failures),'failures':failures[:100],'expected_sha256':sha(H/'expected-public-only.json'),'download_sha256':sha(E/'download-binding.json'),'scope':'Independent public-source derivation vs first6 actual model workbook/native stages; no author/scorer import.'};args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='failures'},indent=2));print(json.dumps(failures[:10],ensure_ascii=False,indent=2))
