"""Independent archived-source/native/reference check; no author/scorer execution."""
from pathlib import Path
import csv,hashlib,io,json,shutil,subprocess,sys,tempfile,tomllib
from decimal import Decimal
import openpyxl
R=Path.cwd();N=R/'docs/research/20261101-real50-standard-v2';O=Path(__file__).resolve().parent;T=R/'bench/business-real50-v2/construction/candidates/standard-v2-quarter038-v2/CB-R2-038';OLD=T.parent.parent/'standard-v2-quarter038-v1/CB-R2-038';V=N/'tender038/native-v1';E=json.loads((O/'expected-public-only.json').read_text());checks=[]
def ck(n,v):checks.append({'name':n,'passed':bool(v)})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(p):return json.loads(p.read_text())
def rows(p):return list(csv.DictReader(p.open()))
def norm(v):return '' if v is None else str(v)
def near(a,b):
 try:return abs(float(a)-float(b))<1e-7
 except (ValueError,TypeError):return False
def table(w,s,key):
 rr=list(w[s].values);return {norm(r[key]):dict(zip(rr[0],r)) for r in rr[1:] if r[key] is not None}
# Bind public-only reference and rerun isolated without candidate private/scorer/author files.
for rel,h in E['input_sha256'].items():ck('public:'+rel,sha(T/rel)==h)
with tempfile.TemporaryDirectory(prefix='038-public-',dir='/tmp') as tmp:
 root=Path(tmp);task=root/'task'
 for rel in E['input_sha256']:
  dst=task/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(T/rel,dst)
 shutil.copyfile(O/'portable_reference.py',root/'reference.py');run=subprocess.run([sys.executable,'-I',str(root/'reference.py'),'--task',str(task),'--output',str(root/'expected.json')],cwd=root,capture_output=True,text=True);ck('isolated_public_reference',run.returncode==0 and js(root/'expected.json')==E)
# Prior dataset-specific source licence and literal field extraction independent review.
sr=N/'fsa-quarter-source-independent';sreview=js(sr/'review.json');ck('prior_source_review',sreview['status'] in ['accepted_with_conditions','passed','accepted'] and sreview['check_count']==3775)
for rel,h in sreview['artifacts'].items():ck('prior_source:'+rel,sha(sr/rel)==h)
inv=js(T/'provenance/quarters/resource-inventory.json');ck('sixteen_publications',len(inv['publications'])==16)
for r in inv['publications']:
 raw=T/r['raw_bundle_path'];first=T/r['first_delivery_path'];ck('raw_original:'+r['file'],sha(raw)==r['raw_sha256']==sha(R/r['raw_path']));ck('first_delivery:'+r['file'],sha(first)==r['derived_sha256']);rr=rows(raw);pp=rows(first);ck('quarter_rows:'+r['file'],len(pp)==r['rows']);
 for row in pp:
  original=rr[int(row['source_row'])-1]
  for field in ['DescriptionOfIncident','ActionTaken','RiskToConsumers','LinkToNotice','IssuedDate']:ck('literal:'+row['source_file']+'/'+row['source_row']+':'+field,original[field]==row[field])
# Verify all frozen actual native evidence and the v1 -> v2 boundary.
for rel,h in js(V/'evidence-sha256.json').items():ck('native_evidence:'+rel,(V/rel).is_file() and sha(V/rel)==h)
binding=js(O.parent/'v2-final-binding.json');changed=[]
for r in binding['files']:
 p=T/r['file'];ck('v2_binding:'+r['file'],(sha(p) if p.exists() else None)==r['new_sha256'])
 if r['unchanged']:ck('v1_unchanged:'+r['file'],sha(OLD/r['file'])==r['old_sha256']==r['new_sha256'])
 else:changed.append(r['file'])
ck('v2_change_scope',all(r in ['reset_report.json','task.json','source_record.json','README.md','release_manifest.json','review.md','provenance/quarters/resource-inventory.json'] or (r.startswith('steps/stage-') and int(r.split('/')[1][-2:])>=9 and '/tests/' in r) for r in changed))
res=js(V/'results.json');ck('36_native_stages',len(res)==36)
for r in res:ck(f"native_reward:{r['variant']}:{r['stage']}",r['reward']==(0 if r['variant']=='nop' else 1) and all(r[k]==0 for k in ['author_exit_code','snapshot_exit_code','verifier_exit_code','capture_exit_code']))
# Base lifecycle logic inherited from an independent public derivation; current outputs checked anew.
for variant in ['author','reset']:
 prev={};prev_todos={};prev_hist=[]
 for sn in range(1,13):
  a=V/variant/f'stage-{sn:02}';out=a/'output';state=js(a/'trusted-state/after.json');ds=state['doctypes'];e=E['base_stages'][min(sn,8)-1];tag=f'{variant}/{sn}'
  projects={r['project_name']:r for r in ds['Project']};issues={r['subject']:r for r in ds['Issue']};tasks={r['subject'].removeprefix('B38 review '):r for r in ds['Task']};todos=ds['ToDo'];wb=openpyxl.load_workbook(out/'recall_relations.xlsx',data_only=True)
  notices=table(wb,'Notices',7);dossiers=table(wb,'Dossiers',0);ck(tag+':original_notices',set(notices)==set(e['notices']));ck(tag+':no_archive_cases',len(issues)==len(e['notices']) and len(projects)==len(e['basis'])+(1 if sn>=6 else 0))
  for n,r in e['notices'].items():
   pr=projects['Recall dossier '+r['notice_family']];iss=issues['Review notice '+n];actual=notices[n];ck(tag+':source:'+n,all(norm(actual[k])==str(v) for k,v in r.items()));ck(tag+':native_issue:'+n,iss['project']==pr['name'] and actual['native_issue']==iss['name'] and actual['native_project']==pr['name']);ck(tag+':issue_hold:'+n,iss['status']==('On Hold' if n in e['withheld'] or n in e['held'] else 'Open'))
  for fam,basis in e['basis'].items():ck(tag+':basis:'+fam,dossiers[fam]['internal_review_basis']==basis and projects['Recall dossier '+fam]['status']==('On hold' if fam in e['held'] else 'Open'))
  for key,t in e['tasks'].items():
   actual=tasks[key];parents=({tasks[t['predecessor_key']]['name']} if t['predecessor_key'] else set())
   if t['directory_dependency']:parents.add(tasks['B38 operations handoff_directory']['name'])
   ck(tag+':original_task:'+key,actual['status']==t['status'] and near(actual['expected_time'],t['hours']) and all(str(actual[k])[:10]==t['date'] for k in ['exp_start_date','exp_end_date']) and {d['task'] for d in actual['depends_on']}==parents)
   active=[d for d in todos if d['reference_name']==actual['name'] and d['status']=='Open'];ck(tag+':assign:'+key,len(active)==int(t['status']=='Open') and (not active or active[0]['allocated_to']==t['owner'] and active[0]['date'][:10]==t['date']))
  for key,t in tasks.items():
   if key in prev:ck(tag+':continuity:'+key,t['name']==prev[key]['name'] and prev[key]['description'] in t['description'])
  for td in todos:
   if td['name'] in prev_todos:ck(tag+':todo_identity:'+td['name'],all(td[k]==prev_todos[td['name']][k] for k in ['reference_name','reference_type','allocated_to']))
  ck(tag+':no_deleted_todos',set(prev_todos)<=set(d['name'] for d in todos));prev_todos={r['name']:r for r in todos};prev=tasks
  if sn<9:continue
  ex=E['archive_stages'][sn-9];wf=openpyxl.load_workbook(out/'archive_quality.xlsx',data_only=False);wv=openpyxl.load_workbook(out/'archive_quality.xlsx',data_only=True);rec=table(wv,'Records',0);qs=table(wv,'Quarters',0);ack=table(wv,'Acknowledgements',0);queue={r['source_file']:r for r in rows(out/'archive_queue.csv')};cross={r['notice_id']:r for r in rows(out/'archive_crosswalk.csv')};archive={k.removeprefix('B38 archive '):v for k,v in tasks.items() if k.startswith('B38 archive ')}
  ck(tag+':all_archive_rows',set(rec)==set(ex['records']));ck(tag+':archive_quarter_population',set(archive)==set(qs)==set(queue)==set(ex['quarters']));ck(tag+':accepted_ack',ack==ex['accepted']);ck(tag+':crosswalk_population',set(cross)==set(ex['crosswalk']));ck(tag+':archive_no_todos',not any(td['reference_name'] in {x['name'] for x in archive.values()} for td in todos));ck(tag+':source_input_bytes',all(sha(a/'input/quarters'/f)==h for f,h in ex['source_sha256'].items()))
  for key,r in ex['records'].items():
   for k,v in r.items():ck(tag+':record:'+key+':'+k,norm(rec[key][k])==str(v))
  loc={r[0].value:r[0].row for r in wf['Records'].iter_rows(min_row=2) if r[0].value}
  for key,row in loc.items():ck(tag+':record_formulas:'+key,all(wf['Records'].cell(row,col).data_type=='f' for col in [13,14,15]))
  qloc={r[0].value:r[0].row for r in wf['Quarters'].iter_rows(min_row=2) if r[0].value}
  for file,r in ex['quarters'].items():
   q=qs[file];nt=archive[file];ck(tag+':quarter_values:'+file,all(near(q[k],v) for k,v in r.items() if k!='status') and q['status']==r['status']);ck(tag+':quarter_formulas:'+file,all(wf['Quarters'].cell(qloc[file],col).data_type=='f' for col in [2,3,4,5,6,8]));ck(tag+':native_archive:'+file,nt['status']==r['status'] and near(nt['expected_time'],r['review_hours']) and nt['project']==projects['Internal escalation-directory review']['name'] and {x['task'] for x in nt['depends_on']}=={tasks['B38 operations handoff_directory']['name']} and all(str(nt[k])[:10]==ex['policy']['review_date'] for k in ['exp_start_date','exp_end_date']) and file in nt['description'] and q['native_task']==nt['name'])
   ck(tag+':queue:'+file,all(near(queue[file][k],q[k]) if k in ['rows','unknown_groups','encoding_unresolved','marker_rows','review_hours'] else norm(queue[file][k])==norm(q[k]) for k in queue[file]))
  for notice,r in ex['crosswalk'].items():ck(tag+':crosswalk:'+notice,all(norm(cross[notice][k])==str(v) for k,v in r.items()) and cross[notice]['native_issue']==issues['Review notice '+notice]['name'] and cross[notice]['native_project']==issues['Review notice '+notice]['project'])
  hist=js(out/'archive_history.json');ck(tag+':history_retained',hist[:-1]==prev_hist and len(hist)==sn-8);h=hist[-1];ck(tag+':history_current',h['stage']==sn and set(h['source_files'])==set(ex['source_sha256']) and h['source_sha256']==ex['source_sha256'] and h['policy_sha256']==ex['policy_sha256'] and set(h['accepted_acknowledgements'])==set(ex['accepted']) and h['task_names']=={f:r['name'] for f,r in archive.items()});prev_hist=hist
  ck(tag+':review_scope',wv['Review']['B1'].value=='Archive quality work does not establish local impact, event identity or official closure.')
  if sn>=11:
   file='product-recalls-and-withdrawals-april-2016-to-june-2016-quarter-1.csv';note='Archive lead: preserve this original quarter and its literal unknown identifiers; a quality acknowledgement cannot establish affected stock.';ck(tag+':human_note',wv['Review']['B2'].value==qs[file]['review_note']==note and note in archive[file]['description']);comment=wf['Quarters'].cell(qloc[file],9).comment;ck(tag+':human_comment',comment is not None and comment.text=='Keep the source observation unchanged. Archive triage is not a public recall disposition.')
# Full-verifier controls are evidence, not merely shortcut predicate tests.
summary=js(O.parent/'verification-summary.json');ck('32_complete_controls',len(summary['cases'])==32)
for case in summary['cases']:
 d=N/case['evidence_directory'];p=d/'verifier/evaluation.json';ck('fullcontrol:'+case['case'],sha(p)==case['evaluation_sha256'] and case['reward']==case['expected'] and case['exit_code']==0)
for name in ['controls-v2-mounted','controls-v2-tail']:
 for rel,h in js(O.parent/name/'evidence-sha256.json').items():ck('control_hash:'+name+':'+rel,sha(O.parent/name/rel)==h)
# Exact package format, mapping, public provenance and feature limits.
manifest=js(T/'release_manifest.json')['sha256'];actual={str(p.relative_to(T)):sha(p) for p in T.rglob('*') if p.is_file() and p.name!='release_manifest.json'};ck('complete_manifest',actual==manifest)
for rel in ['source_record.json','context_map.md','rights.md','reset_report.json','review.md','release_manifest.json','SOP-MAPPING.md','evaluator/README.md','task.toml','task.json']:ck('SOP:'+rel,(T/rel).is_file())
config=tomllib.loads((T/'task.toml').read_text());ck('12_stage_step_only',len(config['steps'])==12 and 'timeout_sec' not in config.get('agent',{}) and all('timeout_sec' not in s.get('agent',{}) for s in config['steps']))
last=E['archive_stages'][-1];stats={'quarters':len(last['quarters']),'rows':len(last['records']),'unknown_rows':sum(r['unknown_group'] for r in last['records'].values()),'encoding_rows':sum(bool(r['encoding_warning']) for r in last['records'].values()),'marker_rows':sum(r['marker_present'] for r in last['records'].values()),'accepted_acknowledgements':len(last['accepted']),'total_hours_by_stage':{str(e['stage']):str(sum(Decimal(r['review_hours']) for r in e['quarters'].values())) for e in E['archive_stages']}}
report={'status':'accepted_with_conditions' if all(c['passed'] for c in checks) else 'needs_fix','check_count':len(checks),'checks':checks,'statistics':stats,'candidate_sha256':actual,'native_calls':0,'model_calls':0,'features_accepted':[],'source_scope':'16 authentic quarterly CSVs; one source family; literal factual fields and bounded source metadata only','limitations':['Actual native controls are local ARM v1; current v2 changes only scoring/metadata; no amd64 or current model results.','Archived input/output captures are after solver and are not host-owned before/after observed-read proof.','16 distinct useful quarterly backlog inputs and independent native task propagation are construction evidence, not automatic ten-resource feature acceptance.','Quarters use one repeated triage algorithm; archival breadth improves coverage but does not by itself prove heterogeneous reasoning or 20-minute effective work.','Source footnote marker five rows is distinct from two orphan footnote references; original source text remains unrepaired.','Narrative handoff semantic review and source-usage observation remain separate gates.']}
(O/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(report['status'],len(checks),stats);print([c for c in checks if not c['passed']][:20])
