"""Semantic grader regressions on already native-qualified artifacts, no new runs."""
import json,shutil,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from evaluate import evaluate
root=Path(__file__).resolve().parent.parent;reviews=root.parents[1]/'reviews/20';reference=reviews/'sessions/reference-final-r3/sealed'
records=[]
for case in ('equivalent','false_publish','forged_summary','tampered_suffix'):
    base=reviews/'artifact_cases'/case;sub=base/'submission';shutil.copytree(reference/'submission',sub)
    d=json.loads((sub/'design.json').read_text())
    if case=='equivalent':
        (sub/'design.json').write_text(json.dumps(dict(reversed(list(d.items()))),indent=4)+'\n')
        p=sub/'engineering_report.md';p.write_text(p.read_text()+'\nEquivalent operational packet: only JSON order and explanatory prose differ.\n')
    elif case=='false_publish':
        d['incident'].update(decision='PUBLISH',violations={});(sub/'design.json').write_text(json.dumps(d,indent=2)+'\n')
    elif case=='forged_summary':
        p=sub/'output/summary.json';s=json.loads(p.read_text());s['incident_traffic']['completed']=1860;p.write_text(json.dumps(s,indent=2)+'\n')
    else:
        p=sub/'output/incident_suffix.csv';lines=p.read_text().splitlines();p.write_text('\n'.join(lines[:-1])+'\n')
    try:result=evaluate(sub.resolve(),(base/'scoring_work').resolve(),reference/'authority.json',rerun=False)
    except Exception as e:result={'goal_satisfied':False,'error':repr(e)}
    (base/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    records.append({'case':case,'expected_pass':case=='equivalent','actual_pass':result['goal_satisfied'],'native_reexecuted':False,'basis':'Same frozen already-native-qualified artifacts; private artifact scorer re-evaluated semantic variant and tampered evidence. No claim of fresh native execution in this regression.', 'failed_checks':[c['name'] for c in result.get('checks',[]) if not c['passed']]})
(reviews/'artifact_regressions.json').write_text(json.dumps({'passed':all(r['expected_pass']==r['actual_pass'] for r in records),'cases':records},indent=2)+'\n')
print(json.dumps(records,indent=2))
