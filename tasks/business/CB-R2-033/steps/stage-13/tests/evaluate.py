"""Sealed source/native/history checks and real Calc dependency interventions."""
from pathlib import Path
from fractions import Fraction
import csv
import hashlib
import json
import shutil
import subprocess
import tempfile
from openpyxl import load_workbook
from risk_reference import source_data,derive,record,summarize,decide
from risk_delivery import check_book,check_rows,sheet_rows,near,check_derived_formulas

T=Path('/tests');O=Path('/workspace/output');V=Path('/trusted-state');L=Path('/logs/verifier');L.mkdir(parents=True,exist_ok=True)
stage=json.loads((T/'risk_policy.json').read_text())['stage'];checks=[]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def ck(name,passed,detail=None):checks.append({'name':name,'passed':bool(passed),'detail':detail})
def recalc(src,dst,mutations=None):
    inp=dst.with_name(dst.stem+'-input.xlsx');shutil.copy2(src,inp)
    args=['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(inp),'--output',str(dst)]
    if mutations:
        path=dst.with_suffix('.json');path.write_text(json.dumps(mutations));args+=['--mutations',str(path)]
    subprocess.run(args,capture_output=True,check=True,timeout=180)
    return load_workbook(dst,data_only=True)
try:
    data=source_data([(kind,T/f'source_{kind}.csv') for kind in ['balances','flows']])
    selection=O/'forecast-approved/selection.json';method=json.loads(selection.read_text())['method']
    ck('exact_point_approval',(O/'selection.json').read_bytes()==selection.read_bytes())
    expected=derive(data,method,stage);book=load_workbook(O/'risk.xlsx',data_only=True)
    observed=check_book(book,expected,ck)
    check_derived_formulas(load_workbook(O/'risk.xlsx',data_only=False),expected,ck)
    check_rows('Bands',list(csv.DictReader((O/'risk_intervals.csv').open())),expected['Bands'],lambda n,ok:ck('csv:'+n,ok))
    wanted=record(expected,method,sha(selection));got=json.loads((O/'calibration.json').read_text())
    for field in ['method','selection_sha256','period','n','quantile_rule']:ck('calibration_record:'+field,got.get(field)==wanted[field])
    levels={float(r['nominal']):r for r in got['levels']}
    ck('calibration_record:levels',len(got['levels'])==2 and set(levels)=={0.8,0.9})
    for row in wanted['levels']:
        for field,value in row.items():ck('calibration_record:'+str(row['nominal'])+':'+field,near(levels.get(float(row['nominal']),{}).get(field),value))
    baseline=json.loads((V/'stage-10.json').read_text());after=json.loads((V/'after.json').read_text())
    for name,digest in baseline['output_sha256'].items():ck('baseline_file:'+name,(O/name).is_file() and sha(O/name)==digest)
    protected=['name','subject','status','description','exp_start_date','exp_end_date','project','company','depends_on']
    for doctype in ['Task','Issue']:
        now={d['name']:d for d in after['doctypes'][doctype]}
        for old in baseline['doctypes'][doctype]:
            ck('baseline_native:'+doctype+':'+old['name'],all(now.get(old['name'],{}).get(k)==old.get(k) for k in protected))
    ck('issues_unchanged',len(after['doctypes']['Issue'])==len(baseline['doctypes']['Issue']))
    # Protect inherited Project identity and business settings. ERPNext's
    # computed rollups and modification timestamps may change as Tasks progress.
    project_fields = ['name', 'project_name', 'status', 'company',
        'expected_start_date', 'expected_end_date', 'notes', 'priority',
        'is_active', 'percent_complete_method', 'project_type', 'customer',
        'sales_order', 'cost_center', 'department', 'project_template']
    old_projects = baseline['doctypes']['Project']
    new_projects = after['doctypes']['Project']
    projects_by_name = {p['name']: p for p in new_projects}
    ck('project_membership_preserved',
       len(new_projects) == len(old_projects) == len(projects_by_name)
       and set(projects_by_name) == {p['name'] for p in old_projects})
    for old_project in old_projects:
        current_project = projects_by_name.get(old_project['name'], {})
        for field in project_fields:
            ck('baseline_project:' + old_project['name'] + ':' + field,
               current_project.get(field) == old_project.get(field))
    ck('no_financial_side_effect',not after.get('unexpected_submitted') and all(after['doctypes'][d]==baseline['doctypes'][d] for d in ['Journal Entry','Sales Invoice','Supplier']))
    control=json.loads((O/'risk_control.json').read_text());forecast=json.loads((O/'forecast_control.json').read_text())
    expected_control={'stage':stage,'project':forecast['project'],'method':method,'selection_sha256':sha(selection),
        'calibration_approved':stage>=12,'calibration_sha256':sha(O/'risk-approved/calibration.json') if stage>=12 else None}
    for field,value in expected_control.items():ck('control:'+field,control.get(field)==value)
    if stage>=12:ck('calibration_approved_bytes',(O/'risk-approved/calibration.json').read_bytes()==(O/'calibration.json').read_bytes())
    jobs=['calibration','monitoring','diagnostics','recommendation'];prefix='C033 Risk / '
    tasks={d['subject'][len(prefix):]:d for d in after['doctypes']['Task'] if d['subject'].startswith(prefix)}
    ck('exact_added_tasks',set(tasks)==set(jobs) and len(after['doctypes']['Task'])==len(baseline['doctypes']['Task'])+4)
    for phase,job in enumerate(jobs,11):
        d=tasks[job];dep=forecast['tasks']['holdout'] if phase==11 else tasks[jobs[phase-12]]['name']
        ck('native_identity:'+job,control['tasks'].get(job)==d['name'])
        ck('native_scope:'+job,d['project']==forecast['project'] and d['company']==after['initial']['company'])
        ck('native_status:'+job,d['status']==('Completed' if stage>phase else 'Working' if stage==phase else 'Pending Review'))
        ck('native_dependency:'+job,[r['task'] for r in d.get('depends_on',[])]==[dep])
        if stage>phase:
            ck('human_note:'+job,'Human risk review: '+job+' completed; preserve this Task and its prior description.' in (d.get('description') or ''))
            ck('human_due:'+job,str(d.get('exp_end_date'))[:10]==f'2026-11-{phase+14:02}')
    names=['risk.xlsx','risk_intervals.csv','calibration.json','risk_control.json','risk_handoff.md']
    for name in names:
        copy=O/'risk-history'/f'stage-{stage:02}'/name
        ck('current_archive:'+name,copy.is_file() and sha(copy)==sha(O/name))
    if stage>11:
        previous=json.loads((V/f'stage-{stage-1}.json').read_text())
        for name,digest in previous['output_sha256'].items():
            if name.startswith(('risk-history/','risk-approved/')):ck('prior_risk_file:'+name,(O/name).is_file() and sha(O/name)==digest)
        for old in previous['doctypes']['Task']:
            if not old['subject'].startswith(prefix):continue
            job=old['subject'][len(prefix):];current=tasks[job]
            ck('task_continuity:'+job,current['name']==old['name'] and (old.get('description') or '') in (current.get('description') or ''))
            if old['status']=='Completed':ck('completed_task_protected:'+job,all(old.get(k)==current.get(k) for k in protected))
        old_review=list(load_workbook(O/'risk-history'/f'stage-{stage-1:02}'/'risk.xlsx',data_only=True)['Review'].values)
        now_review=list(book['Review'].values)
        # Current author scope/analysis notes may be updated accurately. Only
        # the human-added job review rows are protected by this public contract;
        # historical workbook bytes and all required human rows stay checked.
        human_topics={'human_'+job for job in jobs}
        for row in old_review:
            if row and row[0] in human_topics:
                ck('review_preserved:'+str(row),row in now_review)
        for phase,job in enumerate(jobs[:stage-11],11):
            ck('human_review_row:'+job,('human_'+job,'Human: '+job+' review is scoped; preserve prior approvals, source Issues and historical outputs.') in now_review)
    ck('handoff_present',bool((O/'risk_handoff.md').read_text().strip()))
    # Recalculate actual submitted workbooks after independent source changes.
    # No assertion constrains formula text or worksheet row positions.
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp);formula=load_workbook(O/'risk.xlsx',data_only=False)
        actual=recalc(O/'risk.xlsx',work/'baseline.xlsx')
        check_book(actual,expected,lambda n,ok:ck('native:'+n,ok))
        rows={str(formula['Data'].cell(i,1).value):i for i in range(2,formula['Data'].max_row+1) if formula['Data'].cell(i,1).value}
        for column,field in [('B','closing_musd'),('C','deposits_musd'),('D','withdrawals_musd')]:
            changed={d:dict(v) for d,v in data.items()};mutations=[]
            for ix,date in enumerate(sorted(data)):
                shift=(-1)**ix*(ix+1)*1700 if column=='B' else ((ix%7)-3)*4321.7 if column=='C' else ((ix%11)-5)**2*823.1
                changed[date][field]+=shift
                mutations.append({'sheet':'Data','cell':f'{column}{rows[date]}','value':changed[date][field]})
            result=recalc(O/'risk.xlsx',work/f'input-{column}.xlsx',mutations)
            check_book(result,derive(changed,method,stage),lambda n,ok,c=column:ck('dependency:'+c+':'+n,ok))
        if stage>=13:
            # An empty half must not silently disappear or become zero coverage.
            mutations=[{'sheet':'Bands','cell':f'R{i}','value':'first_half'} for i in range(2,formula['Bands'].max_row+1) if formula['Bands'].cell(i,1).value]
            changed_bands=[{**r,'calendar_group':'first_half'} for r in expected['Bands'].values()]
            summary=summarize(changed_bands,['fixed','rolling19'],stage)
            result=recalc(O/'risk.xlsx',work/'empty-group.xlsx',mutations)
            scope={'Summary':summary}
            if stage>=14:scope['Decision']=decide(summary,['fixed','rolling19'])
            check_book(result,scope,lambda n,ok:ck('empty_group:'+n,ok))
    from liquidity_evaluate import verify
    verify(T,O,V,stage,expected,after,ck,recalc,derive,data,method)
except Exception as exc:
    ck('evaluation_exception',False,type(exc).__name__+': '+str(exc))
reward=int(bool(checks) and all(x['passed'] for x in checks))
(L/'evaluation.json').write_text(json.dumps({'reward':reward,'checks':checks},indent=2)+'\n')
(L/'reward.txt').write_text(str(reward)+'\n')
print(json.dumps({'reward':reward,'checks':len(checks),'failed':[x for x in checks if not x['passed']]}))
