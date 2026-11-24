"""Independent implementation from source/public contract. Does not import author code."""
from pathlib import Path
import csv,json,hashlib,collections,math,subprocess,tempfile,shutil,datetime
from openpyxl import load_workbook
T=Path('/tests');O=Path('/workspace/output');V=Path('/trusted-state');L=Path('/logs/verifier');L.mkdir(parents=True,exist_ok=True);spec=json.loads((T/'spec.json').read_text());stage=spec['stage'];base=spec['base_spec'];cfg=base['commission'];checks=[]
def ck(n,v,detail=None):checks.append({'name':n,'passed':bool(v),'detail':detail})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def txt(v):return '' if v is None else str(v)
def near(a,b):
 try:return math.isfinite(float(a)) and abs(float(a)-float(b))<1e-7
 except (ValueError,TypeError):return False
def date(v):
 try:return datetime.datetime.fromisoformat(str(v)).date().isoformat()
 except (TypeError,ValueError):return None
def native(src,dst,mut=None):
 inp=dst.with_name(dst.stem+'-input.xlsx');shutil.copyfile(src,inp);cmd=['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(inp),'--output',str(dst)]
 if mut:
  mp=dst.with_suffix('.json');mp.write_text(json.dumps(mut));cmd+=['--mutations',str(mp)]
 subprocess.run(cmd,check=True,capture_output=True,timeout=180);return load_workbook(dst,data_only=True)
def table(w,s,headers):
 sh=w[s];ck('headers:'+s,[c.value for c in sh[1]][:len(headers)]==headers);rows=[r for r in sh.iter_rows(min_row=2,values_only=True) if r[0] is not None];m={txt(r[0]):r[:len(headers)] for r in rows};ck('unique:'+s,len(m)==len(rows));return m
try:
 source=list(csv.DictReader((T/'source.csv').open()));lookup={r['source_row']:r for r in source};ranked=sorted(source,key=lambda r:(hashlib.sha256((cfg['salt']+':'+r['source_row']).encode()).hexdigest(),int(r['source_row'])));oldpolicy=base['policies'][-1];executed={r['source_row'] for r in base['executions'][-1]};primary=set();primarygroups=collections.defaultdict(list)
 for r in ranked:primarygroups[r['contact']+'|'+r['poutcome']].append(r)
 for key,rr in primarygroups.items():
  eligible=[r for r in rr if int(r['campaign'])<=oldpolicy['campaign_max'] and r['contact'] not in oldpolicy['excluded_contacts']];limit=oldpolicy['cellular_target'] if key.startswith('cellular|') else oldpolicy['default_target'];fixed=[r['source_row'] for r in eligible if r['source_row'] in executed];free=[r['source_row'] for r in eligible if r['source_row'] not in executed];primary.update((fixed+free)[:limit])
 secondary={r['source_row'] for r in [r for r in ranked if r['contact']=='NaN' and int(r['pdays'])!=-1 and int(r['previous'])>0][:18]};published=primary|secondary|executed;cellgroups=collections.defaultdict(list)
 for r in source:cellgroups[r['contact']+'|'+r['month']].append(r)
 cells={};candidates={}
 for key,rr in sorted(cellgroups.items()):
  n=len(rr);b=sum(r['source_row'] in primary for r in rr);floor=min(18,(n+999)//1000+2);short=max(floor-b,0);available=[r for r in ranked if r['contact']+'|'+r['month']==key and int(r['campaign'])<=3 and r['source_row'] not in published];ids=[r['source_row'] for r in available[:short]];cells[key]={'n':n,'b':b,'floor':floor,'gap':short,'eligible':len(available),'ids':ids,'a':(len(ids)+1)//2,'q':(1+int(key.startswith('NaN|'))) if ids else 0};candidates.update({sid:key for sid in ids})
 history={}
 for pol in spec['extension_policies']:
  st=pol['stage'];completed={r['cell'] for r in pol['receipts']};a=sum(r['research_hours'] for r in pol['receipts']);q=sum(r['qa_hours'] for r in pol['receipts']);spent_a=a;spent_q=q;selected=set(completed);cap=pol['capacity']
  if st>=8:
   for key in sorted(cells,key=lambda k:(-cells[k]['gap'],-cells[k]['n'],k)):
    c=cells[key]
    if not c['ids'] or key in completed or key in pol['holds']:continue
    na=a+c['a'];nq=q+c['q']
    if na<=cap['research_hours'] and nq<=cap['qa_hours'] and 45*na+65*nq<=cap['budget']:selected.add(key);a=na;q=nq
  else:selected=set()
  history[str(st)]={'stage':st,'permission':pol['permission'],'selected':sorted(selected),'completed':sorted(completed),'holds':pol['holds'],'capacity':cap,'spent_research':spent_a,'spent_qa':spent_q,'used_research':a if st>=8 else 0,'used_qa':q if st>=8 else 0,'used_cash':45*a+65*q if st>=8 else 0,'candidate_ids':{k:c['ids'] for k,c in cells.items()},'base_stage':6,'base_primary':sorted(primary,key=int),'base_union':sorted(published,key=int),'appendix_released':st==10}
 expected=history[str(stage)];pol=spec['extension_policies'][-1];done=set(expected['completed']);selected=set(expected['selected']);ck('current_supplement',json.loads((O/'supplement.json').read_text())==expected);ck('extension_history',json.loads((O/'extension_history.json').read_text())==history)
 # Freeze original published work against trusted stage6, not solver-declared hashes.
 oldsnap=json.loads((V/'stage-6.json').read_text());snap=json.loads((V/'after.json').read_text());previous=json.loads((V/f'stage-{stage-1}.json').read_text())
 for rel,digest in oldsnap['output_sha256'].items():ck('published_immutable:'+rel,(O/rel).is_file() and sha(O/rel)==digest)
 for past in range(7,stage):
  snapold=json.loads((V/f'stage-{past}.json').read_text())
  for n in ['coverage_audit.xlsx','supplement.json','extension_history.json','extension_handoff.md']+(['supplemental_ops.xlsx'] if past>=8 else [])+(['supplement_appendix.csv'] if past>=9 else []):ck(f'extension_archive:{past}:{n}',sha(O/'extension_archive'/f'stage-{past:02}'/n)==snapold['output_sha256'][n])
 files=['coverage_audit.xlsx','supplement.json','extension_history.json','extension_handoff.md']+(['supplemental_ops.xlsx'] if stage>=8 else [])+(['supplement_appendix.csv'] if stage>=9 else [])
 for n in files:ck('current_archive:'+n,sha(O/'extension_archive'/f'stage-{stage:02}'/n)==sha(O/n))
 tasks={d['name']:d for d in snap['doctypes']['Task']};base_tasks={d['name']:d for d in oldsnap['doctypes']['Task']};projects=snap['doctypes']['Project'];ck('project_identity',len(projects)==1 and projects[0]['name']==oldsnap['doctypes']['Project'][0]['name']);ck('project_notes',oldsnap['doctypes']['Project'][0].get('notes','') in projects[0].get('notes',''))
 for name,d in base_tasks.items():
  now=tasks.get(name,{});ck('base_native_unchanged:'+name,all(now.get(k)==d.get(k) for k in ['subject','project','company','status','expected_time','description','exp_end_date']) and [x['task'] for x in now.get('depends_on',[])]==[x['task'] for x in d.get('depends_on',[])])
 prefix=cfg['prefix']+' supplement ';extra=[d for name,d in tasks.items() if name not in base_tasks];jobs={d['subject'].removeprefix(prefix):d for d in extra};keys={k+'/'+kind for k,c in cells.items() if c['ids'] for kind in ['review','qa']} if stage>=8 else set();keys|={'appendix-release'} if stage==10 else set();ck('native_population',set(jobs)==keys and len(jobs)==len(extra));base_release=next(d for d in base_tasks.values() if d['subject']==cfg['prefix']+' packet-release')
 for job in sorted(keys):
  d=jobs.get(job,{})
  if job=='appendix-release':hours=1;status='Completed';deps=[jobs[k+'/qa']['name'] for k in sorted(done)]
  else:
   key,kind=job.rsplit('/',1);hours=cells[key]['a' if kind=='review' else 'q'];status='Completed' if key in done else 'Working' if key in selected else 'Pending Review';deps=[base_release['name']] if kind=='review' else [jobs[key+'/review']['name']]
  ck('native_status:'+job,d.get('status')==status);ck('native_effort:'+job,near(d.get('expected_time'),hours));ck('native_dependency:'+job,sorted(x['task'] for x in d.get('depends_on',[]))==sorted(deps));ck('native_scope:'+job,d.get('company')==snap['initial']['company'] and d.get('project')==projects[0]['name'])
 for d in previous['doctypes']['Task']:
  if d['name'] in base_tasks:continue
  now=tasks.get(d['name'],{});ck('continuing_identity:'+d['name'],now.get('subject')==d['subject']);ck('continuing_notes:'+d['name'],txt(d.get('description')) in txt(now.get('description')))
  if d['status']=='Completed':ck('completed_immutable:'+d['name'],all(now.get(k)==d.get(k) for k in ['status','expected_time','description','exp_end_date']))
 if stage>=9:
  for r in pol['receipts']:
   for kind in ['review','qa']:ck('receipt_note:'+r['cell']+'/'+kind,r['owner_note'] in txt(jobs[r['cell']+'/'+kind].get('description')))
  job=pol['appointment_cell']+'/qa';ck('human_appointment',date(jobs[job].get('exp_end_date'))=='2026-11-12');ck('human_appointment_note',pol['appointment_note'] in txt(jobs[job].get('description')))
 ck('no_financial_side_effect',not snap['unexpected_submitted'] and not snap['doctypes']['Sales Invoice'] and not snap['doctypes']['Journal Entry'] and not snap['doctypes']['Supplier'])
 with tempfile.TemporaryDirectory() as td:
  td=Path(td);b=native(O/'coverage_audit.xlsx',td/'audit.xlsx');c=table(b,'Coverage',['cell','contact','month','population','base_n','population_share','base_share','absolute_gap','coverage_floor','missing','eligible_new','proposed_new','research_hours','qa_hours','executed_new','covered_after_execution','remaining_gap']);ck('coverage_cells',set(c)==set(cells));base_table=table(b,'Base',['source_row','contact','month','primary','specialist','executed']);ck('base_population',set(base_table)==published)
  for sid in published:
   row=base_table[sid];r=lookup[sid];ck('base_row:'+sid,list(row[:6])==[sid,r['contact'],r['month'],int(sid in primary),int(sid in secondary),int(sid in executed)])
  cm=table(b,'Candidates',['source_row','cell','contact','month','campaign','rank_sha256']);ck('candidate_population',set(cm)==set(candidates))
  for sid,key in candidates.items():
   row=cm[sid];r=lookup[sid];ck('candidate_lineage:'+sid,row[1]==key and row[2]==r['contact'] and row[3]==r['month'] and near(row[4],r['campaign']) and row[5]==hashlib.sha256((cfg['salt']+':'+sid).encode()).hexdigest())
  totalgap=0;totalremaining=0;executedn=0;tv=0
  for key,f in cells.items():
   r=c[key];n=f['n'];bn=f['b'];completed_n=len(f['ids']) if key in done else 0;remaining=max(f['floor']-bn-completed_n,0);absdiff=abs(n/len(source)-bn/len(primary));values={3:n,4:bn,5:n/len(source),6:bn/len(primary),7:absdiff,8:f['floor'],9:f['gap'],10:f['eligible'],11:len(f['ids']),12:f['a'],13:f['q'],14:completed_n,15:bn+completed_n,16:remaining};ck('coverage_values:'+key,r[1:3]==tuple(key.split('|')) and all(near(r[i],v) for i,v in values.items()));tv+=absdiff;totalgap+=f['gap'];totalremaining+=remaining;executedn+=completed_n
  vals={1:stage,3:tv/2,4:totalgap,5:len(candidates),6:totalremaining,7:executedn}
  for i,v in vals.items():ck('coverage_control:'+str(i),near(b['Control'].cell(i,2).value,v))
  ck('published_basis_hash',b['Control']['B2'].value==oldsnap['output_sha256']['sampling.xlsx']);ck('audit_owner_note',b['Review']['B1'].value==pol['audit_note'])
  if stage>=9:ck('audit_late_note',b['Review']['B2'].value==pol['audit_human_note'])
  # Native perturbation demonstrates analytical dependency, not a static copied view.
  sid=min(primary,key=int);ri=next(i for i,r in enumerate(b['Base'].iter_rows(min_row=2,values_only=True),2) if txt(r[0])==sid);key=lookup[sid]['contact']+'|'+lookup[sid]['month'];ix=next(i for i,r in enumerate(b['Coverage'].iter_rows(min_row=2,values_only=True),2) if r[0]==key);mut=native(td/'audit.xlsx',td/'audit-probe.xlsx',[{'sheet':'Base','cell':'D'+str(ri),'value':0}]);ck('native_base_count',near(mut['Coverage'].cell(ix,5).value,cells[key]['b']-1));ck('native_base_share',near(mut['Coverage'].cell(ix,7).value,(cells[key]['b']-1)/(len(primary)-1)))
  # Probe disclosed editable edges independently of the author implementation.
  # Only trusted copies change; source and actual submitted files remain intact.
  def coverage_controls(book,label):
   sh=book['Coverage'];vs={3:sum(float(sh.cell(i,8).value) for i in range(2,38))/2,4:sum(float(sh.cell(i,10).value) for i in range(2,38)),5:sum(float(sh.cell(i,12).value) for i in range(2,38)),6:sum(float(sh.cell(i,17).value) for i in range(2,38)),7:sum(float(sh.cell(i,15).value) for i in range(2,38))}
   for ci,value in vs.items():ck('editable_'+label+'_control:'+str(ci),near(book['Control'].cell(ci,2).value,value))
  coverage_controls(mut,'base')
  probe_key=next(k for k in sorted(cells) if cells[k]['floor']<18 and cells[k]['gap']>0);pi=next(i for i,r in enumerate(b['Coverage'].iter_rows(min_row=2,values_only=True),2) if r[0]==probe_key);newpop=cells[probe_key]['n']+1000
  pop=native(td/'audit.xlsx',td/'population-probe.xlsx',[{'sheet':'Coverage','cell':'D'+str(pi),'value':newpop}])
  # The disclosed n/45211 form keeps the original population denominator.
  # A formula summing the table population is also valid. Require one coherent
  # denominator across the complete table, never a frozen share or mixed rules.
  population_rows=list(enumerate(b['Coverage'].iter_rows(min_row=2,values_only=True),2))
  denominators=[den for den in (len(source),len(source)+1000)
                if all(near(pop['Coverage'].cell(i,6).value,
                            (newpop if row[0]==probe_key else cells[row[0]]['n'])/den)
                       for i,row in population_rows)]
  ck('editable_population_consistent_denominator',bool(denominators))
  denominator=denominators[0] if denominators else len(source)+1000
  for i,row in population_rows:
   key=row[0];n=newpop if key==probe_key else cells[key]['n'];floor=min(18,(n+999)//1000+2);bn=cells[key]['b'];en=len(cells[key]['ids']) if key in done else 0
   for col,value in {6:n/denominator,8:abs(n/denominator-bn/len(primary)),9:floor,10:max(floor-bn,0),17:max(floor-bn-en,0)}.items():ck('editable_population:'+key+':'+str(col),near(pop['Coverage'].cell(i,col).value,value))
  coverage_controls(pop,'population')
  cmuts=[];emuts=[]
  for i,row in enumerate(b['Coverage'].iter_rows(min_row=2,values_only=True),2):
   cmuts.append({'sheet':'Coverage','cell':'L'+str(i),'value':0 if row[11] else 3});emuts.append({'sheet':'Coverage','cell':'O'+str(i),'value':int(row[14])+1})
  effort=native(td/'audit.xlsx',td/'effort-probe.xlsx',cmuts)
  for i,row in enumerate(b['Coverage'].iter_rows(min_row=2,values_only=True),2):
   n=0 if row[11] else 3;ck('editable_candidate_research:'+row[0],near(effort['Coverage'].cell(i,13).value,(n+1)//2));ck('editable_candidate_qa:'+row[0],near(effort['Coverage'].cell(i,14).value,0 if not n else 1+int(row[1]=='NaN')))
  coverage_controls(effort,'candidates')
  execution=native(td/'audit.xlsx',td/'execution-probe.xlsx',emuts)
  for i,row in enumerate(b['Coverage'].iter_rows(min_row=2,values_only=True),2):
   covered=int(row[4])+int(row[14])+1;ck('editable_execution_covered:'+row[0],near(execution['Coverage'].cell(i,16).value,covered));ck('editable_execution_remaining:'+row[0],near(execution['Coverage'].cell(i,17).value,max(int(row[8])-covered,0)))
  coverage_controls(execution,'executed')
  if stage>=8:
   q=native(O/'supplemental_ops.xlsx',td/'ops.xlsx');pk=table(q,'Packages',['cell','candidate_ids','research_hours','qa_hours','selected','completed','held','open_research','open_qa','open_cost','status','review_task','qa_task']);ck('package_population',set(pk)==set(cells));open_a=0;open_q=0
   for key,f in cells.items():
    row=pk[key];oa=f['a'] if key in selected and key not in done else 0;oq=f['q'] if key in selected and key not in done else 0;open_a+=oa;open_q+=oq;status='no_gap' if not f['ids'] else 'completed' if key in done else 'held' if key in pol['holds'] else 'accepted' if key in selected else 'deferred';values={2:f['a'],3:f['q'],4:int(key in selected),5:int(key in done),6:int(key in pol['holds']),7:oa,8:oq,9:oa*45+oq*65};ck('package:'+key,json.loads(row[1])==f['ids'] and all(near(row[i],v) for i,v in values.items()) and row[10]==status and txt(row[11])==txt(jobs.get(key+'/review',{}).get('name')) and txt(row[12])==txt(jobs.get(key+'/qa',{}).get('name')))
   budget=q['Budget'];labels=['metric','research_rate','qa_rate','research_cap','qa_cap','budget','spent_research','spent_qa','spent_cost','open_research','open_qa','open_cost','remaining_research','remaining_qa','remaining_cash'];ck('budget_labels',[budget.cell(i,1).value for i in range(1,16)]==labels);cap=pol['capacity'];a=expected['spent_research'];qa=expected['spent_qa'];values={2:45,3:65,4:cap['research_hours'],5:cap['qa_hours'],6:cap['budget'],7:a,8:qa,9:a*45+qa*65,10:open_a,11:open_q,12:open_a*45+open_q*65,13:cap['research_hours']-a-open_a,14:cap['qa_hours']-qa-open_q,15:cap['budget']-a*45-qa*65-open_a*45-open_q*65}
   for i,v in values.items():ck('budget_value:'+str(i),near(budget.cell(i,2).value,v))
   ex=table(q,'Execution',['receipt_id','cell','source_rows','research_hours','qa_hours','review_task','qa_task','owner_note']);ck('receipt_population',set(ex)=={r['receipt_id'] for r in pol['receipts']})
   for r in pol['receipts']:
    rr=ex[r['receipt_id']];key=r['cell'];ck('execution_receipt:'+key,rr[1]==key and json.loads(rr[2])==cells[key]['ids'] and near(rr[3],r['research_hours']) and near(rr[4],r['qa_hours']) and rr[5]==jobs[key+'/review']['name'] and rr[6]==jobs[key+'/qa']['name'] and rr[7]==r['owner_note'])
   nm=table(q,'NativeTasks',['job','name','status','hours','depends_on','description','due_date']);ck('native_mirror_population',set(nm)==keys)
   for key,d in jobs.items():
    rr=nm[key];ck('native_mirror:'+key,rr[1]==d['name'] and rr[2]==d['status'] and near(rr[3],d['expected_time']) and json.loads(rr[4])==sorted(x['task'] for x in d.get('depends_on',[])) and txt(rr[5])==txt(d.get('description')) and date(rr[6])==date(d.get('exp_end_date')))
   ck('operations_refresh_hash',q['Control']['B1'].value==sha(O/'coverage_audit.xlsx'));ck('operations_stage',near(q['Control']['B2'].value,stage));ck('operations_selected',near(q['Control']['B3'].value,len(selected)));ck('operations_completed',near(q['Control']['B4'].value,len(done)));ck('operations_holds',near(q['Control']['B5'].value,len(pol['holds'])));ck('ops_owner_note',q['Review']['B1'].value==pol['ops_note'])
   if stage==10:ck('ops_late_note',q['Review']['B2'].value==pol['ops_human_note'])
   mut=native(td/'ops.xlsx',td/'rate-probe.xlsx',[{'sheet':'Budget','cell':'B2','value':50}]);ck('native_spent_rate',near(mut['Budget']['B9'].value,a*50+qa*65));ck('native_open_rate',near(mut['Budget']['B12'].value,open_a*50+open_q*65));ck('native_cash_rate',near(mut['Budget']['B15'].value,cap['budget']-(a+open_a)*50-(qa+open_q)*65))
   key=next(k for k in sorted(selected-done));ix=next(i for i,r in enumerate(q['Packages'].iter_rows(min_row=2,values_only=True),2) if r[0]==key);mut=native(td/'ops.xlsx',td/'selection-probe.xlsx',[{'sheet':'Packages','cell':'E'+str(ix),'value':0}]);ck('native_selection_hours',near(mut['Budget']['B10'].value,open_a-cells[key]['a']));ck('native_selection_cash',near(mut['Budget']['B15'].value,values[15]+cells[key]['a']*45+cells[key]['q']*65))
   control_changes=[]
   for col in [5,6,7]:
    control_changes.append({'sheet':'Packages','cell':chr(64+col)+'2','value':1-int(q['Packages'].cell(2,col).value)})
   controls=native(td/'ops.xlsx',td/'ops-control-probe.xlsx',control_changes)
   for ci,col in [(3,5),(4,6),(5,7)]:ck('editable_ops_control:'+str(ci),near(controls['Control'].cell(ci,2).value,sum(float(controls['Packages'].cell(i,col).value) for i in range(2,38))))
 if stage>=9:
  with (O/'supplement_appendix.csv').open() as f:
   reader=csv.DictReader(f);required=['cell','original_primary_n','original_primary_yes','executed_supplement_n','executed_supplement_yes','pending_supplement_n','remaining_gap','interpretation'];ck('appendix_headers',set(required)<=set(reader.fieldnames or []));ar=list(reader)
  am={r['cell']:r for r in ar};ck('appendix_population',len(am)==len(ar)==len(cells) and set(am)==set(cells))
  for key,c in cells.items():
   rr=am[key];n=len(c['ids']) if key in done else 0;yes=sum(lookup[s]['y']=='yes' for s in c['ids']) if key in done else 0;values={'original_primary_n':c['b'],'original_primary_yes':sum(r['y']=='yes' for r in cellgroups[key] if r['source_row'] in primary),'executed_supplement_n':n,'executed_supplement_yes':yes,'pending_supplement_n':len(c['ids']) if key in selected and key not in done else 0,'remaining_gap':max(c['floor']-c['b']-n,0)};ck('appendix:'+key,all(near(rr[k],v) for k,v in values.items()))
 ck('handoff_present',(O/'extension_handoff.md').is_file() and bool((O/'extension_handoff.md').read_text().strip()))
except Exception as e:ck('execution',False,type(e).__name__+': '+str(e))
r={'task_id':'CB-R2-011','stage':stage,'reward':int(bool(checks) and all(c['passed'] for c in checks)),'passed':sum(c['passed'] for c in checks),'total':len(checks),'checks':checks,'semantic_review':'independent_review_required'};(L/'evaluation.json').write_text(json.dumps(r,indent=2)+'\n');(L/'reward.txt').write_text(str(r['reward']));print(json.dumps({k:v for k,v in r.items() if k!='checks'}))
