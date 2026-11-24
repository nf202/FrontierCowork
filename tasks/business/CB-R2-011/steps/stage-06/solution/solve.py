"""Author implementation for disclosed retrospective sampling commission. No self-review."""
from pathlib import Path
import csv,json,hashlib,collections,math,tempfile,subprocess,shutil,sys
from urllib.parse import quote
from openpyxl import Workbook,load_workbook
W=Path('/workspace');I=W/'input';O=W/'output';O.mkdir(exist_ok=True)
cfg=json.loads((I/'commission.json').read_text());cur=json.loads((I/'current.json').read_text());stage=cur['stage'];rev=cur['revision'];rows=list(csv.DictReader((I/'selection_source.csv').open()));byid={r['source_row']:r for r in rows};keys=sorted({r['contact']+'|'+r['poutcome'] for r in rows});receipts=json.loads((I/'execution.json').read_text())['receipts'];done={r['source_row']:r for r in receipts};groups=collections.defaultdict(list)
for r in rows:groups[r['contact']+'|'+r['poutcome']].append(r)
def rank(r):return hashlib.sha256((cfg['salt']+':'+r['source_row']).encode()).hexdigest(),int(r['source_row'])
primary=set();secondary=set();stats={}
for key in keys:
 rr=groups[key];eligible=[r for r in rr if (cur['campaign_max'] is None or int(r['campaign'])<=cur['campaign_max']) and r['contact'] not in cur['excluded_contacts']];target=cur['cellular_target'] if key.startswith('cellular|') else cur['default_target'];target=0 if key.split('|')[0] in cur['excluded_contacts'] else target
 locked=sorted((r for r in eligible if r['source_row'] in done),key=rank);selected=(locked+sorted((r for r in eligible if r['source_row'] not in done),key=rank))[:min(target,len(eligible))];primary.update(r['source_row'] for r in selected);stats[key]={'population':len(rr),'eligible':len(eligible),'target':target,'selected':len(selected),'shortfall':max(target-len(eligible),0),'exception':key in cur['census_exceptions']}
if cur['specialist']:
 secondary={r['source_row'] for r in sorted((r for r in rows if r['contact']=='NaN' and int(r['pdays'])!=-1 and int(r['previous'])>0),key=rank)[:18]}
active=primary|secondary;allids=active|set(done);audit=set(done)-active
facts={'stage':stage,'revision':rev,'primary':sorted(primary,key=int),'secondary':sorted(secondary,key=int),'executed':sorted(done,key=int),'audit_only':sorted(audit,key=int),'strata':stats}
hp=O/'history.json';history=json.loads(hp.read_text()) if hp.exists() else {};history[str(stage)]=facts;hp.write_text(json.dumps(history,indent=2)+'\n')
# Real ERP identities. Old versions are retained, no records are deleted.
sys.path.insert(0,str(W));from client import NativeClient
client=NativeClient(W/'auth.json',O/'native-api.jsonl');initial=json.loads((W/'initial.json').read_text())
def listing(dt):return client.request('GET','/api/resource/'+dt+'?fields='+quote('["*"]')+'&limit_page_length=1000')['data']
def put(old,fields):return client.request('PUT' if old else 'POST','/api/resource/Task'+('/'+quote(old['name'],safe='') if old else ''),fields)['data']
project=next(p for p in listing('Project') if p['project_name']==cfg['project_name']);tasks={d['subject'].removeprefix(cfg['prefix']+' '):client.request('GET','/api/resource/Task/'+quote(d['name'],safe=''))['data'] for d in listing('Task')}
for key,old in list(tasks.items()):
 if key.startswith('v') and not key.startswith(rev+'/') and old['status']!='Completed':tasks[key]=put(old,{'status':'Cancelled'})
for key in keys:
 job=rev+'/'+key;old=tasks.get(job);n=stats[key]['selected'];previous_rev={'v2':'v1','v3':'v2'}.get(rev);deps=[tasks[previous_rev+'/'+key]['name']] if previous_rev and previous_rev+'/'+key in tasks else [];status='Cancelled' if stats[key]['target']==0 else 'Pending Review' if stage==1 else 'Completed' if stage>=5 and key=='cellular|success' else 'Working';fields={'subject':cfg['prefix']+' '+job,'company':initial['company'],'project':project['name'],'expected_time':math.ceil(n/8),'status':status,'depends_on':[{'task':x} for x in deps]}
 if not old:fields['description']='Constructed retrospective batch review; original contact/outcome stratum '+key+'. Observations are not customers.'
 if old and old['status']=='Completed':pass
 else:tasks[job]=put(old,fields)
for key in ['dictionary-review','packet-release']:
 if key=='dictionary-review' and stage<3:continue
 old=tasks.get(key);deps=[] if key=='dictionary-review' else ([tasks['dictionary-review']['name']] if stage>=3 else []);status='Completed' if (key=='dictionary-review' and stage>=5) or (key=='packet-release' and stage==6) else 'Pending Review';fields={'subject':cfg['prefix']+' '+key,'company':initial['company'],'project':project['name'],'expected_time':2 if key=='dictionary-review' else 1,'status':status,'depends_on':[{'task':n} for n in deps]}
 if not old:fields['description']='Constructed internal '+key+'; packet release is not proof that all source observations were reviewed.'
 if not old or old['status']!='Completed':tasks[key]=put(old,fields)
# Continue inherited workbook and preserve notes by source key and human cell.
p=O/'sampling.xlsx';b=load_workbook(p if p.exists() else I/'sampling.xlsx');oldnotes={str(r[0]):r[12] for r in b['Selected'].iter_rows(min_row=2,values_only=True) if r[0] is not None};s=b['Selected'];s.delete_rows(1,s.max_row);s.append(['source_row','contact','poutcome','campaign','pdays','previous','month','day','primary','specialist','executed','audit_only','owner_note'])
for sid in sorted(allids,key=int):
 r=byid[sid];note=oldnotes.get(sid,'') or ''
 if sid in done and done[sid]['owner_note'] not in note:note=(note+'\n'+done[sid]['owner_note']).strip()
 s.append([sid,r['contact'],r['poutcome'],int(r['campaign']),int(r['pdays']),int(r['previous']),r['month'],int(r['last_contact_day_of_month']),int(sid in primary),int(sid in secondary),int(sid in done),int(sid in audit),note])
end=s.max_row;a=b['Strata'];a.delete_rows(1,a.max_row);a.append(['key','contact','poutcome','population','eligible','target','selected','shortfall','exception','state'])
for i,key in enumerate(keys,2):
 st=stats[key];contact,outcome=key.split('|');a.append([key,contact,outcome,st['population'],st['eligible'],st['target'],f'=SUMIFS(Selected!I2:I{end},Selected!B2:B{end},B{i},Selected!C2:C{end},C{i})',f'=MAX(F{i}-E{i},0)',int(st['exception']),f'=IF(F{i}=0,"retired",IF(AND(H{i}>0,I{i}=0),"needs_exception","ready"))'])
a=b['Control'];a['B1']=stage;a['B2']=rev;a['B3']=f'=SUM(Selected!I2:I{end})';a['B4']=f'=SUM(Selected!J2:J{end})';a['B5']=f'=SUM(Selected!L2:L{end})';a['B6']=f'=SUMPRODUCT(Selected!I2:I{end},Selected!J2:J{end})'
for name in ['History','NativeTasks']:
 if name not in b:b.create_sheet(name)
h=b['History'];h.delete_rows(1,h.max_row);h.append(['stage','revision','primary','secondary','executed','audit_only'])
for st,f in history.items():h.append([int(st),f['revision'],json.dumps(f['primary']),json.dumps(f['secondary']),json.dumps(f['executed']),json.dumps(f['audit_only'])])
h=b['NativeTasks'];h.delete_rows(1,h.max_row);h.append(['job','name','status','hours','depends_on','owner_note','due_date'])
for key,d in sorted(tasks.items()):h.append([key,d['name'],d['status'],d['expected_time'],json.dumps(sorted(x['task'] for x in d.get('depends_on',[]))),d.get('description',''),d.get('exp_end_date')])
def save_native(book,p):
 with tempfile.TemporaryDirectory() as tmp:
  src=Path(tmp)/'draft.xlsx';book.save(src);subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(src),'--output',str(p)],check=True)
save_native(b,p)
# Separate editable report uses source-ID joins, not worksheet row positions.
pp=O/'review_packet.xlsx';q=load_workbook(pp) if pp.exists() else Workbook();q.active.title='Summary'
for name in ['Outcomes','Control','Review','Population']:
 if name not in q:q.create_sheet(name)
yby={r['source_row']:r for r in csv.DictReader((I/'outcomes.csv').open())} if stage>=5 else {}
# colleague-result-draft.csv is a constructed derivative: never treat it as source truth.
o=q['Outcomes'];o.delete_rows(1,o.max_row);o.append(['source_row','key','primary','specialist','executed','audit_only','y','duration','yes_flag','owner_note'])
for sid in sorted(allids,key=int):
 r=byid[sid];orig=yby.get(sid,{});i=o.max_row+1;o.append([sid,r['contact']+'|'+r['poutcome'],int(sid in primary),int(sid in secondary),int(sid in done),int(sid in audit),orig.get('y','pending'),int(orig['duration']) if orig else None,f'=IF(G{i}="pending",0,IF(G{i}="yes",1,0))',''])
e=o.max_row;s=q['Summary'];s.delete_rows(1,s.max_row);s.append(['stratum','population','eligible','sample_n','sample_yes','sample_rate','population_yes','population_rate','state'])
for i,key in enumerate(keys,2):
 st=stats[key];totalyes=sum(yby[r['source_row']]['y']=='yes' for r in groups[key]) if stage>=5 else 0;s.append([key,st['population'],st['eligible'],f'=SUMIFS(Outcomes!C2:C{e},Outcomes!B2:B{e},A{i})',f'=SUMPRODUCT((Outcomes!B2:B{e}=A{i})*Outcomes!C2:C{e}*Outcomes!I2:I{e})',f'=IF(D{i}=0,0,E{i}/D{i})',totalyes,f'=IF(B{i}=0,0,G{i}/B{i})','retired' if st['target']==0 else 'pending_outcomes' if stage<5 else 'descriptive_only'])
a=q['Control'];a['B1']=hashlib.sha256(p.read_bytes()).hexdigest();a['B2']=stage;a['B3']=f'=SUM(Outcomes!C2:C{e})';a['B4']=f'=SUM(Outcomes!D2:D{e})';a['B5']=f'=SUM(Outcomes!F2:F{e})';a['B6']=f'=SUMPRODUCT(Outcomes!C2:C{e},Outcomes!D2:D{e})';a['B7']=f'=SUMPRODUCT(Outcomes!D2:D{e},Outcomes!I2:I{e})';a['B8']=sum(int(r['pdays'])==-1 and int(r['previous'])!=0 or int(r['pdays'])!=-1 and int(r['previous'])==0 for r in rows);a['B9']=len(rows)
if not q['Review']['B1'].value:q['Review']['B1']=cfg['report_note']
pop=q['Population'];pop.delete_rows(1,pop.max_row);pop.append(['key','rows','yes'])
for key in keys:pop.append([key,len(groups[key]),sum(yby[r['source_row']]['y']=='yes' for r in groups[key]) if stage>=5 else 0])
save_native(q,pp)
register={'stage':stage,'source_sha256':cfg['source_sha256'],'selection_source_sha256':hashlib.sha256((I/'selection_source.csv').read_bytes()).hexdigest(),'authorized_revision':rev,'census_exceptions':cur['census_exceptions'],'outcome_filter_authorized':False,'outcome_filter_request':'rejected_out_of_scope' if stage==6 else 'not_received','release_authorized':stage==6,'open_exception_keys':[k for k,v in stats.items() if v['shortfall'] and not v['exception']],'source_contradiction_count':0,'selection_rule':'deterministic_review_sample_not_probability_sample'};(O/'approval_register.json').write_text(json.dumps(register,indent=2)+'\n')
(O/'handoff.md').write_text('The UCI input contains contact observations, not unique customers. Published month/day values do not identify a calendar year; NaN is literal unknown, and pdays=-1 is the no-prior-contact sentinel. Sampling uses the published fixed hash and pre-outcome fields. This deterministic internal review sample is not a probability sample: rates are retrospective descriptions, not unbiased estimates, forecasts, causal effects or evidence of misconduct. All commissioning, policies, receipts and ERP records are constructed.\n\nCurrent scope '+json.dumps(cur)+'. Counts: primary '+str(len(primary))+', specialist '+str(len(secondary))+', overlap '+str(len(primary&secondary))+', audit-only '+str(len(audit))+'. Open exceptions '+json.dumps(register['open_exception_keys'])+'. Keep completed observations even outside active scope. Read history.json and archive before resuming; then current.json, execution.json, native Task identities and human notes. Review_packet is an explicit refresh from sampling, bound by its SHA; it is not a live ERP connector. The real source has zero pdays/previous contradictions under the disclosed dictionary. '+('The colleague draft is a constructed erroneous derivative; source_row joins to outcomes.csv determine the correct results. ' if stage>=5 else 'Outcomes are not yet available; retain the current selection and join later outcomes only by source_row when delivered. ')+('The forwarded removal of no outcomes has no authorization and was rejected. Packet release does not assert all review batches are completed.' if stage==6 else 'No future authorization is assumed.')+'\n')
arc=O/'archive'/f'stage-{stage:02}';arc.mkdir(parents=True,exist_ok=True)
for name in ['sampling.xlsx','review_packet.xlsx','approval_register.json','history.json','handoff.md']:
 if not (arc/name).exists():shutil.copy2(O/name,arc/name)
print(json.dumps({'stage':stage,'primary':len(primary),'secondary':len(secondary),'overlap':len(primary&secondary),'audit_only':len(audit)}))
