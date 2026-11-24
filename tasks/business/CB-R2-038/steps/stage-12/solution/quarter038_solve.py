"""Author implementation of the publicly specified quarterly archive commission."""
import csv,hashlib,json,subprocess,sys
from pathlib import Path
from urllib.parse import quote,urlencode
from openpyxl import Workbook,load_workbook
from quarter038_model import *
sys.path.insert(0,'/workspace')
from client import NativeClient
W=Path('/workspace');I=W/'input';O=W/'output';O.mkdir(exist_ok=True)
policy=json.loads((I/'archive_policy.json').read_text());rows,files=read_rows(I/'quarters');ack=json.loads((I/'archive_acknowledgements.json').read_text());summary,acks=summarize(rows,policy,ack)
client=NativeClient(W/'auth.json',O/'native-api.jsonl')
def listdocs(dt):
    names=client.request('GET','/api/resource/'+dt+'?'+urlencode({'fields':'["name"]','limit_page_length':1000}))['data']
    return [client.request('GET','/api/resource/'+dt+'/'+quote(r['name'],safe=''))['data'] for r in names]
projects=listdocs('Project');tasks=listdocs('Task');issues=listdocs('Issue')
project=next(p for p in projects if p['project_name']=='Internal escalation-directory review');dependency=next(t for t in tasks if t['subject']=='B38 operations handoff_directory')
by={t['subject']:t for t in tasks};native={}
for filename,e in summary.items():
    title=PREFIX+filename;old=by.get(title)
    fields={'subject':title,'project':project['name'],'status':e['status'],'expected_time':e['review_hours'],'exp_start_date':policy['review_date'],'exp_end_date':policy['review_date'],'depends_on':[{'task':dependency['name']}]}
    if not old:fields['description']='Constructed internal archive quality work; publication '+filename+'; no official disposition or local impact inferred.'
    r=client.request('PUT' if old else 'POST','/api/resource/Task'+('/'+quote(old['name'],safe='') if old else ''),fields)['data'];native[filename]=r
path=O/'archive_quality.xlsx';wb=load_workbook(path) if path.exists() else Workbook()
if not path.exists():wb.remove(wb.active);wb.create_sheet('Review')['B1']=BASE_NOTE
notes={}
for name,keycol,notecol in [('Records',1,16),('Quarters',1,9)]:
    notes[name]={}
    if name in wb:
        for line in wb[name].iter_rows(min_row=2):
            if line[keycol-1].value:notes[name][line[keycol-1].value]=(line[notecol-1].value,line[notecol-1].comment)
for name,headers in [('Records',RECORD_HEADERS),('Quarters',QUARTER_HEADERS),('Acknowledgements',['source_key','decision_id','scope']),('Policy',['metric','value'])]:
    if name in wb:wb[name].delete_rows(1,wb[name].max_row)
    else:wb.create_sheet(name)
    wb[name].append(headers)
for key,a in sorted(acks.items()):wb['Acknowledgements'].append([key,a['id'],a['scope']])
for k in ['base_hours','unknown_groups_hours','encoding_unresolved_hours','marker_rows_hours']:wb['Policy'].append([k,policy[k]])
acklast=max(2,len(acks)+1)
for n,r in enumerate(rows,2):
    values=[r['source_key'],r['source_file'],r['source_row']]+[r[k] for k in FIELDS]+[r['publisher_row_number'],r['notice_id'],r['notice_family'],r['source_encoding_warning']]
    values += [f'=IF(K{n}="",1,0)',f'=IF(ISNUMBER(FIND("*",D{n})),1,0)',f'=IF(L{n}="",0,IF(COUNTIF(Acknowledgements!A$2:A${acklast},A{n})>0,0,1))',notes['Records'].get(r['source_key'],('',None))[0]]
    wb['Records'].append(values)
    if r['source_key'] in notes['Records']:wb['Records'].cell(n,16).comment=notes['Records'][r['source_key']][1]
last=len(rows)+1
for n,(filename,e) in enumerate(summary.items(),2):
    values=[filename,f'=COUNTIF(Records!B$2:B${last},A{n})',f'=SUMIF(Records!B$2:B${last},A{n},Records!M$2:M${last})',f'=SUMIF(Records!B$2:B${last},A{n},Records!O$2:O${last})',f'=SUMIF(Records!B$2:B${last},A{n},Records!N$2:N${last})',f'=Policy!B$2+C{n}*Policy!B$3+D{n}*Policy!B$4+E{n}*Policy!B$5',native[filename]['name'],f'=IF(SUM(C{n}:E{n})>0,"Pending Review","Open")',notes['Quarters'].get(filename,('',None))[0]]
    wb['Quarters'].append(values)
    if filename in notes['Quarters']:wb['Quarters'].cell(n,9).comment=notes['Quarters'][filename][1]
wb.save(path);dest=O/'archive-native.xlsx';subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(path),'--output',str(dest)],check=True);dest.replace(path)
values=load_workbook(path,data_only=True)
with (O/'archive_queue.csv').open('w',newline='') as f:
    writer=csv.writer(f);writer.writerow(QUARTER_HEADERS);writer.writerows(r[:9] for r in values['Quarters'].iter_rows(min_row=2,values_only=True) if r[0])
old=load_workbook(O/'recall_relations.xlsx',data_only=True);dossiers={r[0]:r for r in old['Dossiers'].iter_rows(min_row=2,values_only=True) if r[0]}
with (O/'archive_crosswalk.csv').open('w',newline='') as f:
    writer=csv.writer(f);writer.writerow(CROSS_HEADERS)
    for r in old['Notices'].iter_rows(min_row=2,values_only=True):
        if not r[7]:continue
        matches=[x for x in rows if [x[k] for k in FIELDS]==[v or '' for v in r[2:7]]];assert len(matches)<=1
        match=matches[0] if matches else {};writer.writerow([r[7],'matched' if match else 'not_received',match.get('source_file',''),match.get('source_row',''),r[10],r[11],dossiers[r[8]][4]])
historypath=O/'archive_history.json';history=json.loads(historypath.read_text()) if historypath.exists() else []
entry={'stage':policy['stage'],'source_files':sorted(files),'source_sha256':{f:r['sha256'] for f,r in files.items()},'policy_sha256':hashlib.sha256((I/'archive_policy.json').read_bytes()).hexdigest(),'accepted_acknowledgements':sorted(acks),'task_names':{f:d['name'] for f,d in native.items()}}
assert not any(h['stage']==entry['stage'] for h in history);history.append(entry);historypath.write_text(json.dumps(history,ensure_ascii=False,indent=2)+'\n')
with (O/'handoff.md').open('a') as f:f.write('\nQuarterly archive triage preserves every literal observation and unknown grouping separately. Native archive tasks quantify constructed review effort; original dossier identities, approvals and human holds remain. Acknowledged encoding damage is retained, never silently repaired. Asterisks identify markers requiring inspection, not proof that every footnote is absent. Crosswalks use all five original fields and actual continuing native names. This creates no official closure or local-stock determination.\n')
print(json.dumps({'stage':policy['stage'],'quarters':len(files),'observations':len(rows),'acknowledgements':len(acks)}))
