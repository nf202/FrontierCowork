"""Trusted archive checks; original lifecycle verifier runs first."""
import csv,hashlib,json,math,subprocess,tempfile
from pathlib import Path
from openpyxl import load_workbook
T=Path('/tests');O=Path('/workspace/output');L=Path('/logs/verifier');S=json.loads((T/'archive-spec.json').read_text());stage=S['stage']
result=json.loads((L/'evaluation.json').read_text());checks=result['checks']
def ck(name,ok,detail=None):
    checks.append({'name':'archive:'+name,'passed':bool(ok),**({'detail':detail} if detail else {})})
def source_files_equal(actual,expected):
    # This inventory is unordered; exact coverage and one occurrence still required.
    return (isinstance(actual,list) and all(isinstance(x,str) for x in actual)
            and len(actual)==len(expected) and set(actual)==set(expected))
def acknowledgements_equal(actual,expected,accepted_records):
    # The history contract does not prescribe ID vs source-key representation.
    # Only a unique alias of an expected, precisely approved record is valid.
    if not isinstance(actual,list) or not all(isinstance(x,str) for x in actual):return False
    if len(actual)!=len(expected) or len(set(actual))!=len(actual):return False
    aliases={key:{key} for key in expected}
    for key in expected:
        record=accepted_records.get(key,{})
        if (record.get('source_key')==key and record.get('approved') is True
            and record.get('role')=='archive_lead' and record.get('scope')=='retained_encoding_damage'
            and isinstance(record.get('id'),str) and record['id']):
            aliases.setdefault(record['id'],set()).add(key)
    resolved=[]
    for value in actual:
        targets=aliases.get(value,set())
        if len(targets)!=1:return False
        resolved.append(next(iter(targets)))
    return len(set(resolved))==len(expected) and set(resolved)==set(expected)

def near(a,b):
    if isinstance(a,bool) or isinstance(b,bool):return False
    try:return math.isfinite(float(a)) and math.isfinite(float(b)) and abs(float(a)-float(b))<1e-7
    except (ValueError,TypeError):return False

def norm(x):return '' if x is None else str(x)
def keyed(sheet,key=0):
    rows=[list(r) for r in sheet.iter_rows(min_row=2,values_only=True) if r[key] is not None]
    out={norm(r[key]):r for r in rows};ck(sheet.title+':unique',len(out)==len(rows));return out

def native_copy(source,dest):
    p=subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(source),'--output',str(dest)],capture_output=True,timeout=120)
    ck('native_recalculate',p.returncode==0 and dest.exists())
    if p.returncode or not dest.exists():raise RuntimeError('Native recalculation failed')
    return load_workbook(dest,data_only=True)
try:
    snap=json.loads(Path('/trusted-state/after.json').read_text());tasks=snap['doctypes']['Task'];archive=[r for r in tasks if r['subject'].startswith('B38 archive ')];by={r['subject'][12:]:r for r in archive}
    expected=S['quarters'];ck('native_population',len(archive)==len(expected) and set(by)==set(expected))
    projects=[p for p in snap['doctypes']['Project'] if p['project_name']=='Internal escalation-directory review'];deps=[t for t in tasks if t['subject']=='B38 operations handoff_directory'];ck('existing_project_and_dependency',len(projects)==len(deps)==1)
    for f,e in expected.items():
        r=by.get(f,{});ck(f+':native_fields',r.get('project')==projects[0]['name'] and r.get('status')==e['status'] and near(r.get('expected_time'),e['review_hours']) and str(r.get('exp_start_date',''))[:10]==S['policy']['review_date']==str(r.get('exp_end_date',''))[:10]);ck(f+':source_in_description',f in (r.get('description') or ''));ck(f+':native_dependency',{x['task'] for x in r.get('depends_on',[])}=={deps[0]['name']})
    base=json.loads(Path('/trusted-state/stage-8.json').read_text())
    for dt in ['Project','Issue','ToDo']:
        ck(dt+':no_new_objects',{r['name'] for r in snap['doctypes'][dt]}=={r['name'] for r in base['doctypes'][dt]})
    prev=json.loads(Path(f'/trusted-state/stage-{stage-1}.json').read_text());now={d['name']:d for d in tasks}
    for old in prev['doctypes']['Task']:
        r=now.get(old['name'],{});ck(old['name']+':identity_notes',bool(r) and r.get('subject')==old['subject'] and (old.get('description') or '') in (r.get('description') or ''))
        if not old['subject'].startswith('B38 archive '):ck(old['name']+':original_fields',all(r.get(k)==old.get(k) for k in ['project','status','expected_time','exp_start_date','exp_end_date']))
    ck('no_archive_todos',not any(d.get('reference_name') in {r['name'] for r in archive} for d in snap['doctypes']['ToDo']))
    book=O/'archive_quality.xlsx';wf=load_workbook(book,data_only=False)
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp);source=temp/'original.xlsx';wf.save(source);wv=native_copy(source,temp/'calculated.xlsx')
        for sheet,headers in S['headers'].items():ck(sheet+':headers',[c.value for c in wf[sheet][1]][:len(headers)]==headers)
        records=keyed(wv['Records']);loc={norm(wf['Records'].cell(i,1).value):i for i in range(2,wf['Records'].max_row+1) if wf['Records'].cell(i,1).value}
        wanted={r['source_key']:r for r in S['rows']};ck('all_observations',set(records)==set(wanted))
        for key,r in wanted.items():
            actual=records.get(key,[]);vals=[r['source_key'],r['source_file'],r['source_row']]+[r[k] for k in S['fields']]+[r['publisher_row_number'],r['notice_id'],r['notice_family'],r['source_encoding_warning']]
            ck(key+':source_fields',len(actual)>=16 and [norm(x) for x in actual[:12]]==vals)
            expected_flags=[int(not r['notice_family']),int('*' in r['DescriptionOfIncident']),int(bool(r['source_encoding_warning']) and key not in S['accepted_acks'])]
            ck(key+':flags',len(actual)>=16 and all(near(actual[i+12],x) for i,x in enumerate(expected_flags)))
            ck(key+':editable_flags',key in loc and all(wf['Records'].cell(loc[key],col).data_type=='f' for col in [13,14,15]))
        ackrows=keyed(wv['Acknowledgements']);ck('qualified_acknowledgements',set(ackrows)==set(S['accepted_acks']))
        for key,a in S['accepted_acks'].items():ck(key+':ack_scope',[norm(x) for x in ackrows.get(key,[])[:3]]==[key,a['id'],a['scope']])
        for n,k in enumerate(['base_hours','unknown_groups_hours','encoding_unresolved_hours','marker_rows_hours'],2):ck('policy:'+k,wv['Policy'].cell(n,1).value==k and near(wv['Policy'].cell(n,2).value,S['policy'][k]))
        quarters=keyed(wv['Quarters']);qloc={norm(wf['Quarters'].cell(i,1).value):i for i in range(2,wf['Quarters'].max_row+1) if wf['Quarters'].cell(i,1).value}
        ck('all_quarters',set(quarters)==set(expected))
        for f,e in expected.items():
            r=quarters.get(f,[]);ck(f+':quarter_values',len(r)>=9 and all(near(r[i],e[k]) for i,k in enumerate(['rows','unknown_groups','encoding_unresolved','marker_rows','review_hours'],1)) and r[6]==by[f]['name'] and r[7]==e['status']);ck(f+':quarter_formulas',f in qloc and all(wf['Quarters'].cell(qloc[f],col).data_type=='f' for col in [2,3,4,5,6,8]))
        ck('review_note',wv['Review']['B1'].value==S['base_note'])
        if stage>=11:
            f=S['human_file'];q=qloc[f];ck('human_native_note',S['note'] in by[f].get('description',''));ck('human_workbook_notes',wv['Review']['B2'].value==S['note'] and wv['Quarters'].cell(q,9).value==S['note']);comment=wf['Quarters'].cell(q,9).comment;ck('human_comment',comment is not None and comment.text==S['comment'])
        with (O/'archive_queue.csv').open(newline='') as f:
            reader=csv.reader(f);head=next(reader);csvrows=list(reader)
        cq={r[0]:r for r in csvrows};ck('queue_population',head==S['headers']['Quarters'] and len(cq)==len(csvrows) and set(cq)==set(quarters))
        for f,r in cq.items():ck(f+':queue_consistent',len(r)==9 and r[0]==quarters[f][0] and all(near(r[i],quarters[f][i]) for i in range(1,6)) and [norm(x) for x in r[6:]]==[norm(x) for x in quarters[f][6:9]])
        # One actual row edit in each distinct file, with different changes so
        # accidentally shared references cannot satisfy all quarters together.
        probe=load_workbook(book);delta={}
        for j,f in enumerate(sorted(expected)):
            key=next(k for k,r in wanted.items() if r['source_file']==f);r=wanted[key];i=loc[key];old=records[key];unknown=not r['notice_family'];new_unknown=int(not unknown)
            probe['Records'].cell(i,11,'test-standardized-family' if unknown else '')
            marker=int('*' not in r['DescriptionOfIncident']);probe['Records'].cell(i,4,'probe*' if marker else 'probe')
            enc=int(not bool(r['source_encoding_warning']));probe['Records'].cell(i,12,'probe_warning' if enc else '')
            if key in S['accepted_acks']:enc=0
            delta[f]=(new_unknown-int(old[12]),enc-int(old[14]),marker-int(old[13]))
        probe['Policy']['B3']=S['policy']['unknown_groups_hours']+0.137
        probe.save(temp/'probe.xlsx');pv=native_copy(temp/'probe.xlsx',temp/'probe-result.xlsx')
        for f,e in expected.items():
            q=qloc[f];du,de,dm=delta[f];u=e['unknown_groups']+du;en=e['encoding_unresolved']+de;m=e['marker_rows']+dm;hours=S['policy']['base_hours']+u*(S['policy']['unknown_groups_hours']+.137)+en*S['policy']['encoding_unresolved_hours']+m*S['policy']['marker_rows_hours'];ck(f+':isolated_native_dependency',all(near(pv['Quarters'].cell(q,col).value,val) for col,val in [(2,e['rows']),(3,u),(4,en),(5,m),(6,hours)]) and pv['Quarters'].cell(q,8).value==('Pending Review' if u+en+m else 'Open'))
        # Binary partitions give every quarter a distinct perturbation pattern.
        # Equal baseline counts cannot hide an incorrect link to another quarter.
        for bit in range(max(1,(len(expected)-1).bit_length())):
            partition=load_workbook(book);changes={}
            for j,f in enumerate(sorted(expected)):
                key=next(k for k,r in wanted.items() if r['source_file']==f)
                old_unknown=int(not wanted[key]['notice_family']);delta_unknown=0
                if (j>>bit)&1:
                    partition['Records'].cell(loc[key],11,'probe-family' if old_unknown else '')
                    delta_unknown=1-2*old_unknown
                changes[f]=delta_unknown
            partition.save(temp/('partition-'+str(bit)+'.xlsx'))
            pv=native_copy(temp/('partition-'+str(bit)+'.xlsx'),temp/('partition-result-'+str(bit)+'.xlsx'))
            for f,e in expected.items():
                q=qloc[f];u=e['unknown_groups']+changes[f]
                hours=e['review_hours']+changes[f]*S['policy']['unknown_groups_hours']
                ck(f+':partition_dependency:'+str(bit),near(pv['Quarters'].cell(q,3).value,u) and near(pv['Quarters'].cell(q,6).value,hours))
    with (O/'archive_crosswalk.csv').open(newline='') as f:
        reader=csv.DictReader(f);cr=list(reader);ck('crosswalk_headers',reader.fieldnames==S['cross_headers'])
    cross={r['notice_id']:r for r in cr};original=list(csv.DictReader((T/'expected.csv').open()));ck('crosswalk_population',len(cross)==len(cr)==len(original) and set(cross)=={r['notice_id'] for r in original})
    imap={r['subject']:r for r in snap['doctypes']['Issue']};pmap={r['project_name']:r for r in snap['doctypes']['Project']}
    for row in original:
        key=row['notice_id'];matches=[r for r in S['rows'] if all(r[k]==row[k] for k in S['fields'])];ck(key+':unique_publication_match',len(matches)<=1);x=matches[0] if matches else {};actual=cross[key];expected_row=[key,'matched' if x else 'not_received',x.get('source_file',''),x.get('source_row',''),imap['Review notice '+key]['name'],pmap['Recall dossier '+row['notice_family']]['name'],S['active_basis'][row['notice_family']]];ck(key+':cross_resource_match',[actual[k] for k in S['cross_headers']]==expected_row)
    history=json.loads((O/'archive_history.json').read_text());ck('history_stages',[r['stage'] for r in history]==list(range(9,stage+1)))
    for h in history:
        e=S['history'][str(h['stage'])];hs=json.loads(Path(f"/trusted-state/stage-{h['stage']}.json").read_text());nt={t['subject'][12:]:t['name'] for t in hs['doctypes']['Task'] if t['subject'].startswith('B38 archive ')}
        ck('history:'+str(h['stage']),source_files_equal(h['source_files'],e['source_files']) and h['source_sha256']==e['source_sha256'] and h['policy_sha256']==e['policy_sha256'] and acknowledgements_equal(h['accepted_acknowledgements'],e['accepted_acknowledgements'],S['accepted_acks']) and h['task_names']==nt)
except Exception as exc:ck('execution',False,type(exc).__name__+': '+str(exc))
result.update(strict_pass=bool(checks) and all(x['passed'] for x in checks),reward=int(bool(checks) and all(x['passed'] for x in checks)),passed=sum(x['passed'] for x in checks),total=len(checks));(L/'evaluation.json').write_text(json.dumps(result,indent=2)+'\n');(L/'reward.txt').write_text(str(result['reward']));print(json.dumps({'stage':stage,'reward':result['reward'],'failed':[x for x in checks if not x['passed']]}))
