"""Non-author source derivation for the supplemental review; imports no solver/scorer."""
from pathlib import Path
from collections import defaultdict
import argparse
import csv
import hashlib
import json
import math
from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
parser=argparse.ArgumentParser()
parser.add_argument('--task-dir',type=Path)
parser.add_argument('--raw-source',type=Path)
parser.add_argument('--candidate',default='group-a-011-extension-v1')
parser.add_argument('--evidence',type=Path,default=HERE/'v1-author')
parser.add_argument('--report',type=Path,default=HERE/'independent-source-v1.json')
args=parser.parse_args()
TASK=args.task_dir.resolve() if args.task_dir else ROOT/'bench/business-real50-v2/construction/candidates'/args.candidate/'CB-R2-011'
checks=0;failures=[]
def check(name,condition):
    global checks
    checks+=1
    if not condition:failures.append(name)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def close(x,y):
    try:return math.isfinite(float(x)) and abs(float(x)-float(y))<1e-7
    except (TypeError,ValueError):return False
def table(book,name):
    rows=list(book[name].values);keys=[str(r[0]) for r in rows[1:] if r[0] is not None]
    check('unique:'+name,len(keys)==len(set(keys)))
    return {str(row[0]):dict(zip(rows[0],row)) for row in rows[1:] if row[0] is not None}

evidence_manifest=read(args.evidence/'download-binding.json')
for rel,digest in evidence_manifest['sha256'].items():
    check('evidence-binding:'+rel,sha(args.evidence/rel)==digest)
source_record=read(TASK/'source_record.json')
source_file=args.raw_source.resolve() if args.raw_source else ROOT/source_record['original_source']['sources'][0]['path']
check('raw-source-hash',sha(source_file)==source_record['original_source']['sources'][0]['sha256'])
raw=list(csv.DictReader(source_file.open()))
projected=list(csv.DictReader((TASK/'public/input/selection_source.csv').open()))
check('genuine-population',len(raw)==len(projected)==45211)
original={str(i+2):r for i,r in enumerate(raw)}
for i,row in enumerate(projected,2):
    check('source-id:'+str(i),row['source_row']==str(i))
    for field,value in row.items():
        if field=='source_row':continue
        rawfield='day_of_week' if field=='last_contact_day_of_month' else field
        check('genuine-field:'+str(i)+':'+field,value==original[str(i)][rawfield])
cfg=read(TASK/'public/input/commission.json')
policy=read(TASK/'steps/stage-06/workdir/current.json')
executed={r['source_row'] for r in read(TASK/'steps/stage-06/workdir/execution.json')['receipts']}
rank=lambda sid:(hashlib.sha256((cfg['salt']+':'+sid).encode()).hexdigest(),int(sid))
strata=defaultdict(list)
groups=defaultdict(list)
for sid,row in original.items():
    strata[row['contact']+'|'+row['poutcome']].append(sid)
    groups[row['contact']+'|'+row['month']].append(sid)
primary=set()
for key,ids in strata.items():
    eligible={sid for sid in ids if int(original[sid]['campaign'])<=policy['campaign_max'] and original[sid]['contact'] not in policy['excluded_contacts']}
    quota=policy['cellular_target'] if key.startswith('cellular|') else policy['default_target']
    primary.update((sorted(eligible&executed,key=rank)+sorted(eligible-executed,key=rank))[:quota])
specialist=set(sorted([sid for sid,r in original.items() if r['contact']=='NaN' and int(r['pdays'])!=-1 and int(r['previous'])>0],key=rank)[:18])
published=primary|specialist|executed
check('base-primary-212',len(primary)==212);check('base-published-221',len(published)==221)
check('coverage-36-cells',len(groups)==36)
cells={}
for key,ids in sorted(groups.items()):
    n=len(ids);base=len(set(ids)&primary);floor=min(18,math.ceil(n/1000)+2)
    eligible={sid for sid in ids if sid not in published and int(original[sid]['campaign'])<=3}
    candidate=sorted(eligible,key=rank)[:max(floor-base,0)]
    cells[key]={'population':n,'base_n':base,'coverage_floor':floor,'missing':max(floor-base,0),
                'eligible_new':len(eligible),'ids':candidate,'research_hours':math.ceil(len(candidate)/2),
                'qa_hours':(1+int(key.startswith('NaN|'))) if candidate else 0}
base_art=next(args.evidence.glob('jobs/*/*/steps'))/'stage-06/artifacts'
NATIVE=Path('/Users/xfz/enisia/CoworkAgent/docs/research/20261030-real50-completion/model-measurement/astra011-extension-v3-h11-serial1-native');base_native=read(NATIVE/base_art.relative_to(args.evidence)/'trusted-state/after.json')
base_tasks={r['name']:r for r in base_native['doctypes']['Task']}
packet=next(r for r in base_tasks.values() if r['subject']==cfg['prefix']+' packet-release')
previous_native=base_native;plan_history={};summaries=[]
for stage in range(7,11):
    pol=read(TASK/f'steps/stage-{stage:02}/workdir/extension.json')
    art=next(args.evidence.glob('jobs/*/*/steps'))/f'stage-{stage:02}/artifacts';out=art/'workspace/output'
    native=read(NATIVE/art.relative_to(args.evidence)/'trusted-state/after.json')
    state=read(out/'supplement.json');done={r['cell'] for r in pol['receipts']}
    spent_r=sum(r['research_hours'] for r in pol['receipts']);spent_q=sum(r['qa_hours'] for r in pol['receipts'])
    used_r=spent_r;used_q=spent_q;chosen=set(done);cap=pol['capacity']
    if stage>7:
        for key in sorted(cells,key=lambda k:(-cells[k]['missing'],-cells[k]['population'],k)):
            cell=cells[key]
            if not cell['ids'] or key in done or key in pol['holds']:continue
            nr=used_r+cell['research_hours'];nq=used_q+cell['qa_hours']
            if nr<=cap['research_hours'] and nq<=cap['qa_hours'] and 45*nr+65*nq<=cap['budget']:
                chosen.add(key);used_r=nr;used_q=nq
    expected={'stage':stage,'permission':pol['permission'],'selected':sorted(chosen),'completed':sorted(done),
              'holds':pol['holds'],'capacity':cap,'spent_research':spent_r,'spent_qa':spent_q,
              'used_research':used_r,'used_qa':used_q,'used_cash':45*used_r+65*used_q,
              'candidate_ids':{key:c['ids'] for key,c in cells.items()},'base_stage':6,
              'base_primary':sorted(primary,key=int),'base_union':sorted(published,key=int),
              'appendix_released':stage==10}
    check('independent-plan:'+str(stage),state==expected)
    plan_history[str(stage)]=expected
    check('plan-history:'+str(stage),read(out/'extension_history.json')==plan_history)
    for rel,digest in base_native['output_sha256'].items():
        check('base-file:'+str(stage)+':'+rel,(out/rel).is_file() and sha(out/rel)==digest)
    current={r['name']:r for r in native['doctypes']['Task']}
    stable=['subject','project','company','status','expected_time','description','exp_end_date']
    for name,old in base_tasks.items():
        check('base-native:'+str(stage)+':'+name,name in current and all(current[name].get(k)==old.get(k) for k in stable)
              and [r['task'] for r in current[name]['depends_on']]==[r['task'] for r in old['depends_on']])
    extras={r['subject'].removeprefix(cfg['prefix']+' supplement '):r for name,r in current.items() if name not in base_tasks}
    jobs={key+'/'+kind for key,c in cells.items() if c['ids'] for kind in ('review','qa')} if stage>7 else set()
    if stage==10:jobs.add('appendix-release')
    check('native-set:'+str(stage),set(extras)==jobs and len(current)==len(base_tasks)+len(jobs))
    for job in jobs:
        row=extras[job]
        if job=='appendix-release':hours=1;status='Completed';deps=[extras[k+'/qa']['name'] for k in sorted(done)]
        else:
            key,kind=job.rsplit('/',1);hours=cells[key]['research_hours' if kind=='review' else 'qa_hours']
            status='Completed' if key in done else 'Working' if key in chosen else 'Pending Review'
            deps=[packet['name']] if kind=='review' else [extras[key+'/review']['name']]
        check('native-fields:'+str(stage)+':'+job,row['status']==status and close(row['expected_time'],hours)
              and sorted(r['task'] for r in row['depends_on'])==sorted(deps)
              and row['project']==packet['project'] and row['company']==packet['company'])
    for old in previous_native['doctypes']['Task']:
        check('native-identity:'+str(stage)+':'+old['name'],old['name'] in current and current[old['name']]['subject']==old['subject'])
        if old['name'] in current:check('native-old-note:'+str(stage)+':'+old['name'],(old.get('description') or '') in (current[old['name']].get('description') or ''))
    if stage>=9:
        for receipt in pol['receipts']:
            for kind in ('review','qa'):check('completion-note:'+str(stage)+':'+receipt['cell']+kind,receipt['owner_note'] in extras[receipt['cell']+'/'+kind]['description'])
        check('human-appointment:'+str(stage),str(extras[pol['appointment_cell']+'/qa']['exp_end_date']).startswith('2026-11-12'))
    previous_native=native
    book=load_workbook(out/'coverage_audit.xlsx',data_only=True);coverage=table(book,'Coverage');base=table(book,'Base');candidates=table(book,'Candidates')
    check('base-sheet-membership:'+str(stage),set(base)==published)
    for sid,r in base.items():
        check('base-sheet:'+str(stage)+':'+sid,r['contact']==original[sid]['contact'] and r['month']==original[sid]['month']
              and r['primary']==int(sid in primary) and r['specialist']==int(sid in specialist) and r['executed']==int(sid in executed))
    all_candidates={sid:key for key,c in cells.items() for sid in c['ids']}
    check('candidate-sheet-membership:'+str(stage),set(candidates)==set(all_candidates))
    for sid,r in candidates.items():
        check('candidate-sheet:'+str(stage)+':'+sid,r['cell']==all_candidates[sid] and r['contact']==original[sid]['contact']
              and r['month']==original[sid]['month'] and close(r['campaign'],original[sid]['campaign']) and r['rank_sha256']==rank(sid)[0])
    discrepancy=0;missing=0;remaining=0;executed_n=0
    for key,cell in cells.items():
        values={k:v for k,v in cell.items() if k!='ids'}
        count=len(cell['ids']) if key in done else 0
        values.update(population_share=cell['population']/len(raw),base_share=cell['base_n']/len(primary),
                      absolute_gap=abs(cell['population']/len(raw)-cell['base_n']/len(primary)),proposed_new=len(cell['ids']),
                      executed_new=count,covered_after_execution=cell['base_n']+count,
                      remaining_gap=max(cell['coverage_floor']-cell['base_n']-count,0))
        for k,v in values.items():check('coverage-value:'+str(stage)+':'+key+':'+k,close(coverage[key][k],v))
        discrepancy+=values['absolute_gap'];missing+=cell['missing'];remaining+=values['remaining_gap'];executed_n+=count
    for i,value in {1:stage,3:discrepancy/2,4:missing,5:len(all_candidates),6:remaining,7:executed_n}.items():
        check('coverage-control:'+str(stage)+':'+str(i),close(book['Control'].cell(i,2).value,value))
    if stage>=9:check('audit-human-note:'+str(stage),book['Review']['B2'].value==pol['audit_human_note'])
    if stage>=8:
        ops=load_workbook(out/'supplemental_ops.xlsx',data_only=True);packages=table(ops,'Packages')
        for key,c in cells.items():
            pr=packages[key];open_r=c['research_hours'] if key in chosen-done else 0;open_q=c['qa_hours'] if key in chosen-done else 0
            for field,value in {'selected':int(key in chosen),'completed':int(key in done),'held':int(key in pol['holds']),
                                'open_research':open_r,'open_qa':open_q,'open_cost':45*open_r+65*open_q}.items():
                check('operations:'+str(stage)+':'+key+':'+field,close(pr[field],value))
            check('operations-candidates:'+str(stage)+':'+key,json.loads(pr['candidate_ids'])==c['ids'])
        budget={2:45,3:65,4:cap['research_hours'],5:cap['qa_hours'],6:cap['budget'],7:spent_r,8:spent_q,
                9:45*spent_r+65*spent_q,10:used_r-spent_r,11:used_q-spent_q,
                12:45*(used_r-spent_r)+65*(used_q-spent_q),13:cap['research_hours']-used_r,
                14:cap['qa_hours']-used_q,15:cap['budget']-45*used_r-65*used_q}
        for i,v in budget.items():check('budget:'+str(stage)+':'+str(i),close(ops['Budget'].cell(i,2).value,v))
        check('explicit-refresh:'+str(stage),ops['Control']['B1'].value==sha(out/'coverage_audit.xlsx'))
        if stage==10:check('operations-human-note',ops['Review']['B2'].value==pol['ops_human_note'])
    if stage>=9:
        appendix={r['cell']:r for r in csv.DictReader((out/'supplement_appendix.csv').open())}
        check('appendix-membership:'+str(stage),set(appendix)==set(cells))
        for key,c in cells.items():
            expected_values={'original_primary_n':c['base_n'],'original_primary_yes':sum(original[s]['y']=='yes' for s in set(groups[key])&primary),
                             'executed_supplement_n':len(c['ids']) if key in done else 0,
                             'executed_supplement_yes':sum(original[s]['y']=='yes' for s in c['ids']) if key in done else 0,
                             'pending_supplement_n':len(c['ids']) if key in chosen-done else 0,
                             'remaining_gap':max(c['coverage_floor']-c['base_n']-(len(c['ids']) if key in done else 0),0)}
            for k,v in expected_values.items():check('appendix-value:'+str(stage)+':'+key+':'+k,close(appendix[key][k],v))
    summaries.append({'stage':stage,'selected':sorted(chosen),'completed':sorted(done),'research':used_r,'qa':used_q,'cash':45*used_r+65*used_q,'remaining_gap':remaining})
result={'scope':'Independent public source derivation and actual Astra native output cross-check; numerical scope',
        'status':'pass_numerical_scope' if not failures else 'needs_fix','checks':checks,'failures':failures,
        'reviewer':'real50_v2_source_review','independent_of_author':True,
        'source_rows':len(raw),'source_sha256':sha(source_file),'base_primary':len(primary),'published_union':len(published),
        'candidate_count':sum(len(c['ids']) for c in cells.values()),'stages':summaries,
        'candidate':str(TASK),'evidence':str(args.evidence),
        'evidence_manifest_sha256':sha(args.evidence/'download-binding.json'),
        'independent_reference_sha256':sha(Path(__file__)),
        'remaining':'Numerical/source scope only; independent scorer and assembly review are separate. No model duration claim.'}
args.report.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='stages'}))
if failures:raise SystemExit(1)
