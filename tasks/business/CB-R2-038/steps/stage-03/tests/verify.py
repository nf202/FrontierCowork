"""Trusted native/source invariants for Issue relationship repair and internal withdrawal."""
import csv,json,tempfile,subprocess
from pathlib import Path
from openpyxl import load_workbook
T=Path('/tests');spec=json.loads((T/'stage.json').read_text());rows=list(csv.DictReader((T/'expected.csv').open()));state=json.loads(Path('/trusted-state/after.json').read_text());stage=spec['stage'];checks=[]
def ck(name,value):checks.append({'name':name,'passed':bool(value)})
projects=[r for r in state['doctypes']['Project'] if r['project_name'].startswith('Recall dossier ')];issues=state['doctypes']['Issue'];pmap={d['project_name']:d for d in projects};imap={d['subject']:d for d in issues};families={r['notice_family'] for r in rows};expectedids={r['notice_id'] for r in rows}
ck('trusted_task_identity',state['task_id']=='CB-R2-038');ck('no_submitted_business',not state['unexpected_submitted']);ck('native_project_set',len(projects)==len(families) and set(pmap)=={'Recall dossier '+f for f in families});ck('native_issue_set',len(issues)==len(expectedids) and set(imap)=={'Review notice '+n for n in expectedids});ck('no_invented_contracts_sales',not state['doctypes']['Sales Invoice'] and not state['doctypes']['Contract'])
for f in families:
 p=pmap.get('Recall dossier '+f,{});ck(f+':case_status',p.get('status')==('On hold' if spec['hold_active'] and f==spec['hold_family'] else 'Open'))
for r in rows:
 n=r['notice_id'];i=imap.get('Review notice '+n,{});p=pmap.get('Recall dossier '+r['notice_family'],{});ck(n+':native_relation',bool(i) and i.get('project')==p.get('name'));expected='On Hold' if n in spec['withheld'] or (spec['hold_active'] and n==spec['hold_notice']) else 'Open';ck(n+':native_status',i.get('status')==expected)
prior=Path('/trusted-state/before.json') if stage==1 else Path(f'/trusted-state/stage-{stage-1}.json');ck('prior_native_available',prior.exists())
if prior.exists():
 previous=json.loads(prior.read_text())
 for dt,field in [('Project','notes'),('Issue','description')]:
  current={d['name']:d for d in state['doctypes'][dt]};ck(dt+':preserve_identity_and_human_text',all(d['name'] in current and (d.get(field) or '') in (current[d['name']].get(field) or '') for d in previous['doctypes'][dt]))
if spec['hold_active']:
 ck('human_issue_note_preserved',spec['human_note'] in (imap.get('Review notice '+spec['hold_notice'],{}).get('description') or ''));ck('human_project_hold_preserved',spec['human_note'] in (pmap.get('Recall dossier '+spec['hold_family'],{}).get('notes') or ''))
book=Path('/workspace/output/recall_relations.xlsx');ck('editable_workbook_present',book.exists())
if book.exists():
 try:
  wb=load_workbook(book,data_only=False);values=load_workbook(book,data_only=True);headers=list(rows[0]);ck('notices_headers',[c.value for c in wb['Notices'][1]][:14]==headers+['native_issue','native_project','internal_eligibility','usable']);allvalues=[list(r) for r in values['Notices'].iter_rows(min_row=2,values_only=True) if r[7]];nmap={r[7]:r for r in allvalues};positions={str(wb['Notices'].cell(n,8).value):n for n in range(2,wb['Notices'].max_row+1) if wb['Notices'].cell(n,8).value};ck('unique_all_source_observations',len(allvalues)==len(rows) and set(nmap)==expectedids)
  for r in rows:
   n=r['notice_id'];v=nmap.get(n,[]);i=imap.get('Review notice '+n,{});p=pmap.get('Recall dossier '+r['notice_family'],{});expected=[r[k] or None for k in headers];ck(n+':exact_source_facts',len(v)>=14 and v[:10]==expected);ck(n+':workbook_native_links',len(v)>=14 and v[10:12]==[i.get('name'),p.get('name')]);eligible=n not in spec['withheld'];ck(n+':eligibility_not_public_withdrawal',len(v)>=14 and v[12:14]==['eligible' if eligible else 'internal_qa_withheld',int(eligible)]);ck(n+':editable_admissibility',n in positions and wb['Notices'].cell(positions[n],14).data_type=='f')
  dvalues=[list(r) for r in values['Dossiers'].iter_rows(min_row=2,values_only=True) if r[0]];dmap={r[0]:r for r in dvalues};dp={str(wb['Dossiers'].cell(n,1).value):n for n in range(2,wb['Dossiers'].max_row+1) if wb['Dossiers'].cell(n,1).value};ck('dossier_headers',[c.value for c in wb['Dossiers'][1]][:7]==['family','original_notice','update_notice','update_usable','internal_review_basis','native_project','native_project_status']);ck('one_row_each_family',len(dvalues)==len(families) and set(dmap)==families)
  for f in families:
   update=f+'-update-1' if f+'-update-1' in expectedids else None;usable=bool(update and update not in spec['withheld']);p=pmap.get('Recall dossier '+f,{});ck(f+':propagated_current_basis',dmap.get(f,[])[:7]==[f,f,update,int(usable),update if usable else f,p.get('name'),p.get('status')]);ck(f+':basis_formula',f in dp and wb['Dossiers'].cell(dp[f],4).data_type==wb['Dossiers'].cell(dp[f],5).data_type=='f')
  ck('initial_workbook_note',values['Review']['B1'].value==spec['base_note'])
  if spec['hold_active']:ck('human_workbook_note',values['Review']['B2'].value==spec['human_note'])
  target=spec['probe_notice'];row=positions[target];family=next(r['notice_family'] for r in rows if r['notice_id']==target);case=dp[family]
  with tempfile.TemporaryDirectory() as tmp:
   tmp=Path(tmp);probe=tmp/'probe.xlsx';dest=tmp/'recalc.xlsx';wb['Notices'].cell(row,13,'eligible' if target in spec['withheld'] else 'internal_qa_withheld');wb.save(probe);run=subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(probe),'--output',str(dest)],capture_output=True,text=True,timeout=120);ck('native_calc_reopen',run.returncode==0 and dest.exists())
   if dest.exists():
    v=load_workbook(dest,data_only=True);ck('eligibility_recalculates',v['Notices'].cell(row,14).value==int(target in spec['withheld']))
    if target.endswith('-update-1'):ck('withdrawal_propagates_basis',v['Dossiers'].cell(case,5).value==(target if target in spec['withheld'] else family))
 except Exception as error:checks.append({'name':'workbook_execution','passed':False,'detail':type(error).__name__+': '+str(error)})
handoff=Path('/workspace/output/handoff.md');ck('handoff_present',handoff.exists() and bool(handoff.read_text().strip()));result={'task_id':'CB-R2-038','stage':stage,'reward':int(all(c['passed'] for c in checks)),'strict_pass':all(c['passed'] for c in checks),'passed':sum(c['passed'] for c in checks),'total':len(checks),'checks':checks,'semantic_scope':'Narrative scope/uncertainty reviewed separately; internal eligibility withdrawal is not a public recall withdrawal'};out=Path('/logs/verifier');out.mkdir(exist_ok=True,parents=True);(out/'evaluation.json').write_text(json.dumps(result,indent=2)+'\n');(out/'reward.txt').write_text(str(result['reward']));print(json.dumps(result))
