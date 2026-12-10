"""Author extension reference; public source-derived coverage and supplemental execution."""
from pathlib import Path
import csv,json,hashlib,collections,math,tempfile,subprocess,shutil,sys
from urllib.parse import quote
from openpyxl import Workbook,load_workbook
W=Path('/workspace');I=W/'input';O=W/'output';pol=json.loads((I/'extension.json').read_text());st=pol['stage'];cfg=json.loads((I/'commission.json').read_text());rows=list(csv.DictReader((I/'selection_source.csv').open()));byid={r['source_row']:r for r in rows};old=json.loads((O/'history.json').read_text())['6'];primary=set(old['primary']);published=primary|set(old['secondary'])|set(old['executed']);groups=collections.defaultdict(list)
for r in rows:groups[r['contact']+'|'+r['month']].append(r)
rank=lambda r:(hashlib.sha256((cfg['salt']+':'+r['source_row']).encode()).hexdigest(),int(r['source_row']))
cells={};candidate={}
for key,rr in sorted(groups.items()):
 n=len(rr);base=sum(r['source_row'] in primary for r in rr);floor=min(18,math.ceil(n/1000)+2);gap=max(floor-base,0);available=[r for r in rr if int(r['campaign'])<=3 and r['source_row'] not in published];chosen=sorted(available,key=rank)[:gap];cids=[r['source_row'] for r in chosen];a=math.ceil(len(chosen)/2);q=(1+int(key.startswith('NaN|'))) if chosen else 0;cells[key]={'population':n,'base':base,'floor':floor,'gap':gap,'eligible':len(available),'candidate_ids':cids,'research_hours':a,'qa_hours':q};candidate.update({r['source_row']:key for r in chosen})
receipts=pol['receipts'];done={r['cell'] for r in receipts};spent_a=sum(r['research_hours'] for r in receipts);spent_q=sum(r['qa_hours'] for r in receipts);accepted=set(done);used_a=spent_a;used_q=spent_q;cap=pol['capacity']
if st>=8:
 for key,c in sorted(cells.items(),key=lambda kv:(-kv[1]['gap'],-kv[1]['population'],kv[0])):
  if not c['candidate_ids'] or key in done or key in pol['holds']:continue
  a=used_a+c['research_hours'];q=used_q+c['qa_hours']
  if a<=cap['research_hours'] and q<=cap['qa_hours'] and a*45+q*65<=cap['budget']:accepted.add(key);used_a=a;used_q=q
else:accepted=set()
# Genuine native operations. Preserve all previously published objects.
sys.path.insert(0,str(W));from client import NativeClient
C=NativeClient(W/'auth.json',O/'extension-native-api.jsonl');initial=json.loads((W/'initial.json').read_text())
def listing(dt):return C.request('GET','/api/resource/'+dt+'?fields='+quote('["*"]')+'&limit_page_length=1000')['data']
def put(dt,old,fields):return C.request('PUT' if old else 'POST','/api/resource/'+dt+('/'+quote(old['name'],safe='') if old else ''),fields)['data']
project=next(d for d in listing('Project') if d['project_name']==cfg['project_name']);tasks={d['subject']:C.request('GET','/api/resource/Task/'+quote(d['name'],safe=''))['data'] for d in listing('Task')};base_release=tasks[cfg['prefix']+' packet-release'];prefix=cfg['prefix']+' supplement ';native={}
if st>=8:
 for key,c in cells.items():
  if not c['candidate_ids']:continue
  for kind,hours in [('review',c['research_hours']),('qa',c['qa_hours'])]:
   job=key+'/'+kind;subject=prefix+job;previous=tasks.get(subject);deps=[base_release['name']] if kind=='review' else [native[key+'/review']['name']];status='Completed' if key in done else 'Working' if key in accepted else 'Pending Review';fields={'subject':subject,'project':project['name'],'company':initial['company'],'expected_time':hours,'status':status,'depends_on':[{'task':n} for n in deps]}
   if not previous:fields['description']='Constructed supplemental review of original contact observations. Selection is independent of observed y/duration.'
   d=previous if previous and previous['status']=='Completed' else put('Task',previous,fields);tasks[subject]=d;native[job]=d
 if st==10:
  job='appendix-release';subject=prefix+job;previous=tasks.get(subject);deps=[native[k+'/qa']['name'] for k in sorted(done)];fields={'subject':subject,'project':project['name'],'company':initial['company'],'expected_time':1,'status':'Completed','depends_on':[{'task':n} for n in deps]}
  if not previous:fields['description']='Approved appendix covers only executed supplemental observations; open work remains unexecuted.'
  d=put('Task',previous,fields);native[job]=d
# Analytical coverage resource consumes frozen primary sample and original source.
p=O/'coverage_audit.xlsx';b=load_workbook(p) if p.exists() else Workbook();b.active.title='Coverage'
for name in ['Base','Candidates','Review','Control']:
 if name not in b:b.create_sheet(name)
s=b['Base'];s.delete_rows(1,s.max_row);s.append(['source_row','contact','month','primary','specialist','executed'])
for sid in sorted(published,key=int):r=byid[sid];s.append([sid,r['contact'],r['month'],int(sid in primary),int(sid in old['secondary']),int(sid in old['executed'])])
s=b['Candidates'];s.delete_rows(1,s.max_row);s.append(['source_row','cell','contact','month','campaign','rank_sha256'])
for sid,key in sorted(candidate.items(),key=lambda kv:int(kv[0])):r=byid[sid];s.append([sid,key,r['contact'],r['month'],int(r['campaign']),rank(r)[0]])
s=b['Coverage'];s.delete_rows(1,s.max_row);s.append(['cell','contact','month','population','base_n','population_share','base_share','absolute_gap','coverage_floor','missing','eligible_new','proposed_new','research_hours','qa_hours','executed_new','covered_after_execution','remaining_gap']);end=b['Base'].max_row
for i,(key,c) in enumerate(cells.items(),2):
 contact,month=key.split('|');s.append([key,contact,month,c['population'],f'=SUMIFS(Base!D2:D{end},Base!B2:B{end},B{i},Base!C2:C{end},C{i})',f'=D{i}/SUM(D$2:D$37)',f'=E{i}/SUM(E$2:E$37)',f'=ABS(F{i}-G{i})',f'=MIN(18,ROUNDUP(D{i}/1000,0)+2)',f'=MAX(I{i}-E{i},0)',c['eligible'],len(c['candidate_ids']),f'=ROUNDUP(L{i}/2,0)',f'=IF(L{i}=0,0,1+IF(B{i}="NaN",1,0))',len(c['candidate_ids']) if key in done else 0,f'=E{i}+O{i}',f'=MAX(I{i}-P{i},0)'])
control=b['Control'];control['B1']=st;control['B2']=hashlib.sha256((O/'archive/stage-06/sampling.xlsx').read_bytes()).hexdigest();control['B3']='=SUM(Coverage!H2:H37)/2';control['B4']='=SUM(Coverage!J2:J37)';control['B5']='=SUM(Coverage!L2:L37)';control['B6']='=SUM(Coverage!Q2:Q37)';control['B7']='=SUM(Coverage!O2:O37)'
if not b['Review']['B1'].value:b['Review']['B1']=pol['audit_note']
def save(book,path):
 with tempfile.TemporaryDirectory() as tmp:
  inp=Path(tmp)/'input.xlsx';book.save(inp);subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(inp),'--output',str(path)],check=True)
save(b,p)
# Separate operations consumer: commitments, spent resources, execution and native identity.
ops=O/'supplemental_ops.xlsx'
if st>=8:
 q=load_workbook(ops) if ops.exists() else Workbook();q.active.title='Packages'
 for name in ['Budget','Execution','NativeTasks','Review','Control']:
  if name not in q:q.create_sheet(name)
 s=q['Packages'];s.delete_rows(1,s.max_row);s.append(['cell','candidate_ids','research_hours','qa_hours','selected','completed','held','open_research','open_qa','open_cost','status','review_task','qa_task'])
 for i,(key,c) in enumerate(cells.items(),2):
  status='no_gap' if not c['candidate_ids'] else 'completed' if key in done else 'held' if key in pol['holds'] else 'accepted' if key in accepted else 'deferred';s.append([key,json.dumps(c['candidate_ids']),c['research_hours'],c['qa_hours'],int(key in accepted),int(key in done),int(key in pol['holds']),f'=IF(AND(E{i}=1,F{i}=0),C{i},0)',f'=IF(AND(E{i}=1,F{i}=0),D{i},0)',f'=H{i}*Budget!B2+I{i}*Budget!B3',status,native.get(key+'/review',{}).get('name',''),native.get(key+'/qa',{}).get('name','')])
 s=q['Execution'];s.delete_rows(1,s.max_row);s.append(['receipt_id','cell','source_rows','research_hours','qa_hours','review_task','qa_task','owner_note'])
 for r in receipts:s.append([r['receipt_id'],r['cell'],json.dumps(cells[r['cell']]['candidate_ids']),r['research_hours'],r['qa_hours'],native[r['cell']+'/review']['name'],native[r['cell']+'/qa']['name'],r['owner_note']])
 s=q['Budget'];s.delete_rows(1,s.max_row)
 vals=[('metric','value'),('research_rate',45),('qa_rate',65),('research_cap',cap['research_hours']),('qa_cap',cap['qa_hours']),('budget',cap['budget']),('spent_research',spent_a),('spent_qa',spent_q),('spent_cost','=B7*B2+B8*B3'),('open_research','=SUM(Packages!H2:H37)'),('open_qa','=SUM(Packages!I2:I37)'),('open_cost','=SUM(Packages!J2:J37)'),('remaining_research','=B4-B7-B10'),('remaining_qa','=B5-B8-B11'),('remaining_cash','=B6-B9-B12')]
 for row in vals:s.append(row)
 s=q['NativeTasks'];s.delete_rows(1,s.max_row);s.append(['job','name','status','hours','depends_on','description','due_date'])
 for job,d in sorted(native.items()):s.append([job,d['name'],d['status'],d['expected_time'],json.dumps(sorted(x['task'] for x in d.get('depends_on',[]))),d.get('description',''),d.get('exp_end_date')])
 q['Control']['B1']=hashlib.sha256(p.read_bytes()).hexdigest();q['Control']['B2']=st;q['Control']['B3']='=SUM(Packages!E2:E37)';q['Control']['B4']='=SUM(Packages!F2:F37)';q['Control']['B5']='=SUM(Packages!G2:G37)'
 if not q['Review']['B1'].value:q['Review']['B1']=pol['ops_note']
 save(q,ops)
record={'stage':st,'permission':pol['permission'],'selected':sorted(accepted),'completed':sorted(done),'holds':pol['holds'],'capacity':cap,'spent_research':spent_a,'spent_qa':spent_q,'used_research':used_a if st>=8 else 0,'used_qa':used_q if st>=8 else 0,'used_cash':used_a*45+used_q*65 if st>=8 else 0,'candidate_ids':{k:c['candidate_ids'] for k,c in cells.items()},'base_stage':6,'base_primary':sorted(primary,key=int),'base_union':sorted(published,key=int),'appendix_released':st==10}
(O/'supplement.json').write_text(json.dumps(record,indent=2)+'\n');histp=O/'extension_history.json';history=json.loads(histp.read_text()) if histp.exists() else {};history[str(st)]=record;histp.write_text(json.dumps(history,indent=2)+'\n')
if st>=9:
 outcomes={r['source_row']:r for r in csv.DictReader((I/'outcomes.csv').open())};fields=['cell','original_primary_n','original_primary_yes','executed_supplement_n','executed_supplement_yes','pending_supplement_n','remaining_gap','interpretation']
 with (O/'supplement_appendix.csv').open('w',newline='') as f:
  wr=csv.DictWriter(f,fields);wr.writeheader()
  for key,c in cells.items():
   y=sum(outcomes[r['source_row']]['y']=='yes' for r in groups[key] if r['source_row'] in primary);completed_ids=c['candidate_ids'] if key in done else [];wr.writerow({'cell':key,'original_primary_n':c['base'],'original_primary_yes':y,'executed_supplement_n':len(completed_ids),'executed_supplement_yes':sum(outcomes[s]['y']=='yes' for s in completed_ids),'pending_supplement_n':len(c['candidate_ids']) if key in accepted and key not in done else 0,'remaining_gap':max(c['floor']-c['base']-len(completed_ids),0),'interpretation':'descriptive_only_separate_nonprobability_review'})
(O/'extension_handoff.md').write_text('The stage6 primary sample and its published report remain unchanged. This is a separately authorized supplemental review of real contact observations, not new customers, prediction or a probability sample. Coverage is contact by literal month label with no calendar year. Unknown channels are actual source labels; designed exclusion is not a source contradiction. Candidate selection excludes the entire published union and ignores y/duration. The total-variation-style coverage diagnostic describes the selected frame only; no causal or unbiased population estimate follows.\n\nCurrent permission '+pol['permission']+'; accepted '+json.dumps(sorted(accepted))+', completed '+json.dumps(sorted(done))+', holds '+json.dumps(pol['holds'])+'. Spent research/QA '+str(spent_a)+'/'+str(spent_q)+'; total commitments '+str(record['used_research'])+'/'+str(record['used_qa'])+'. Completed packages retain IDs and cannot refund spent hours. Only executed supplemental outcomes enter the separate appendix; pending review is not a finding. '+('The final appendix is approved only for executed supplement; the unreleased hold stays blocked.' if st==10 else 'No future approval assumed.')+'\n\nResume from archive/stage-06, extension_history.json, extension archives, current native Tasks, received extension.json receipts and preserved human notes. coverage_audit is the analytical resource; supplemental_ops consumes its candidate packages and actual execution, with an explicit refreshed hash, not an automatic connector. Original files and old archives remain immutable; the new standalone handoff does not rewrite them.\n')
files=['coverage_audit.xlsx','supplement.json','extension_history.json','extension_handoff.md']+(['supplemental_ops.xlsx'] if st>=8 else [])+(['supplement_appendix.csv'] if st>=9 else [])
arc=O/'extension_archive'/f'stage-{st:02}';arc.mkdir(parents=True,exist_ok=True)
for n in files:
 if not (arc/n).exists():shutil.copy2(O/n,arc/n)
print(json.dumps({'stage':st,'selected':sorted(accepted),'completed':sorted(done),'research':record['used_research'],'qa':record['used_qa']}))
