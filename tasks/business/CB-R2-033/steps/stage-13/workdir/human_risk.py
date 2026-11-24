"""Disclosed source-checked review transitions, preserving failed deliveries."""
from pathlib import Path
import csv
import hashlib
import json
import shutil
import sys
from urllib.parse import quote
from openpyxl import load_workbook
from risk_reference import source_data,derive,record
from risk_delivery import check_book,check_rows,near

W=Path('/workspace');O=W/'output';I=W/'input'
stage=json.loads((I/'risk_policy.json').read_text())['stage']
jobs=['calibration','monitoring','diagnostics','recommendation']
event={'stage':stage,'origin':'constructed_source_checked_risk_review','applied':False,'reasons':[]}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sys.path.insert(0,str(W));from client import NativeClient
c=NativeClient(W/'auth.json',O/'risk-human-api.jsonl')
def require(ok,reason):
    if not ok:event['reasons'].append(reason)
if stage>11:
    job=jobs[stage-12];event['job']=job
    try:
        selection=O/'forecast-approved/selection.json';method=json.loads(selection.read_text())['method']
        require((O/'selection.json').read_bytes()==selection.read_bytes(),'point_selection_changed')
        data=source_data([(kind,O/f'evidence/{area}/{kind}.csv') for area in ['initial','march'] for kind in ['balances','flows']])
        expected=derive(data,method,stage-1)
        check_book(load_workbook(O/'risk.xlsx',data_only=True),expected,lambda name,ok:require(ok,name))
        check_rows('Bands',list(csv.DictReader((O/'risk_intervals.csv').open())),expected['Bands'],lambda name,ok:require(ok,'csv:'+name))
        wanted=record(expected,method,sha(selection));got=json.loads((O/'calibration.json').read_text())
        for key in ['method','selection_sha256','period','n','quantile_rule']:require(got.get(key)==wanted[key],'calibration.'+key)
        levels={float(r['nominal']):r for r in got['levels']};require(len(got['levels'])==2 and set(levels)=={0.8,0.9},'calibration.levels')
        for row in wanted['levels']:
            for k,v in row.items():require(near(levels.get(float(row['nominal']),{}).get(k),v),'calibration.'+str(row['nominal'])+'.'+k)
        if stage>12:require((O/'risk-approved/calibration.json').read_bytes()==(O/'calibration.json').read_bytes(),'approved_calibration_changed')
        control=json.loads((O/'risk_control.json').read_text());forecast=json.loads((O/'forecast_control.json').read_text())
        require(control.get('stage')==stage-1,'control.stage')
        require(control.get('project')==forecast['project'] and control.get('method')==method,'control.identity')
        require(control.get('selection_sha256')==sha(selection),'control.selection_sha256')
        require(control.get('calibration_approved')==(stage>12),'control.calibration_approved')
        require(control.get('calibration_sha256')==(sha(O/'risk-approved/calibration.json') if stage>12 else None),'control.calibration_sha256')
        require(bool((O/'risk_handoff.md').read_text().strip()),'handoff.empty')
        records=c.request('GET','/api/resource/Task?fields='+quote('["name","subject"]')+'&limit_page_length=1000')['data']
        initial=json.loads((W/'initial.json').read_text())
        risk_records=[d for d in records if d['subject'].startswith('C033 Risk / ')]
        require(len(risk_records)==4 and {d['subject'].removeprefix('C033 Risk / ') for d in risk_records}==set(jobs),'native_job_population')
        matches=[d for d in records if d['subject']=='C033 Risk / '+job]
        require(len(matches)==1,'native_task_unique')
        if len(matches)==1:
            doc=c.request('GET','/api/resource/Task/'+quote(matches[0]['name'],safe=''))['data']
            require(doc['name']==control['tasks'][job] and doc['project']==forecast['project'] and doc['status']=='Working','native_task_state')
            require(doc['company']==initial['company'],'native_task_company')
            dependency=forecast['tasks']['holdout'] if job=='calibration' else control['tasks'][jobs[jobs.index(job)-1]]
            require([r['task'] for r in doc.get('depends_on',[])]==[dependency],'native_task_dependency')
            prior=c.request('GET','/api/resource/Task/'+quote(dependency,safe=''))['data']
            require(prior['status']=='Completed' and prior['project']==forecast['project'] and prior['company']==initial['company'],'native_prior_completion')
    except Exception as exc:event['reasons'].append(type(exc).__name__+': '+str(exc))
    if not event['reasons']:
        note='Human risk review: '+job+' completed; preserve this Task and its prior description.'
        c.request('PUT','/api/resource/Task/'+quote(doc['name'],safe=''),{'status':'Completed',
            'exp_end_date':f'2026-11-{stage+13:02}','description':(doc.get('description') or '')+'\n'+note})
        event.update(applied=True,native_task=doc['name'],note=note)
        if stage==12:
            target=O/'risk-approved/calibration.json';target.parent.mkdir(exist_ok=True)
            assert not target.exists();shutil.copy2(O/'calibration.json',target);event['calibration_sha256']=sha(target)
        book=load_workbook(O/'risk.xlsx')
        book['Review'].append(['human_'+job,'Human: '+job+' review is scoped; preserve prior approvals, source Issues and historical outputs.'])
        book.save(O/'risk.xlsx')
    else:
        event['status']='blocked'
        with (W/'instruction.md').open('a') as stream:stream.write('\nHuman risk review is BLOCKED. Read input/risk_approval.json for field-level reasons. No Task completion or approval was granted.\n')
(I/'risk_approval.json').write_text(json.dumps(event,indent=2)+'\n')
