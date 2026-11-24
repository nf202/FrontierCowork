#!/usr/bin/env python3
"""Private independent native evaluator. Candidate code is never executed."""
import argparse
import csv
import datetime
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
PUBLIC=ROOT/'public'
from issue_event import issue
from validate_traffic_v2 import inspect as inspect_traffic, native_fcd, tree as native_tree
from worker_guard import valid as valid_worker

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(path):
    with path.open() as f: return list(csv.DictReader(f))
def numeric(path):
    return [{k:(v if k in ('events','controller') else float(v)) for k,v in r.items()} for r in rows(path)]
def metrics(trace):
    day=trace[-96:]; q=[r['cooling_w']/1000 for r in day]
    onpeak=[r['cooling_w']/1000 for r in day if 16<=r['hour']<19]
    return {'cooling_kwh':sum(q)/4,'elec_kwh':sum(q)/12,
            'cost_usd':sum(v/12*(0.29 if 16<=r['hour']<19 else 0.14 if 11<=r['hour']<16 else 0.07) for r,v in zip(day,q)),
            'peak_load_kw':max(q),'peak_hour_avg_kw':sum(onpeak)/len(onpeak),
            'discomfort_dh':sum(max(0,r['t_zone']-27)+max(0,23-r['t_zone']) for r in day)/4}
def approx(a,b,tol=1e-6):
    return math.isfinite(a) and math.isfinite(b) and abs(a-b)<=tol*max(1,abs(a),abs(b))
def fit_residuals(trace,parameters):
    # Independent residual implementation; no candidate/public fitting code.
    r1,r2,r3=[parameters[k] for k in ('R_ao','R_am','R_mo')]
    c1,c2=[parameters[k] for k in ('C_a','C_m')]
    solar,people=parameters['solar_area'],parameters['people_gain']
    def evolve(air,mass,record):
        for iteration in range(30):
            outside=record['t_outdoor']
            gains=solar*record['solar']+people*record['occupancy']-record['cooling_w']
            next_air=air+30*((outside-air)/r1+(mass-air)/r2+gains)/c1
            next_mass=mass+30*((air-mass)/r2+(outside-mass)/r3)/c2
            air,mass=next_air,next_mass
        return air,mass
    def rmse(values):return math.sqrt(sum(v*v for v in values)/len(values))
    errors=[];mass=trace[0]['t_zone']
    for before,after in zip(trace,trace[1:]):
        prediction,mass=evolve(before['t_zone'],mass,after);errors.append(prediction-after['t_zone'])
    persist=[b['t_zone']-a['t_zone'] for a,b in zip(trace[2015:],trace[2016:])]
    free=[]
    for start in range(2016,len(trace)-8,8):
        air=mass=trace[start]['t_zone']
        for after in trace[start+1:start+9]:air,mass=evolve(air,mass,after);free.append(air-after['t_zone'])
    return {'train_rmse_c':rmse(errors[:2015]),'test_rmse_c':rmse(errors[2015:]),'persistence_test_rmse_c':rmse(persist),'heldout_2hour_free_run_rmse_c':rmse(free),'train_rows':2016,'test_rows':672}
def evaluate(submission,work,authority,rerun=True):
    checks=[]
    def check(name,passed,detail=None): checks.append({'name':name,'passed':bool(passed),'detail':detail})
    contract=json.loads((PUBLIC/'contract.json').read_text())
    design=json.loads((submission/'design.json').read_text())
    required=contract['submission']['required']
    check('submission_tree_no_symlinks',not submission.is_symlink() and all(not p.is_symlink() for p in submission.rglob('*')))
    check('complete_submission',all((submission/p).is_file() and not (submission/p).is_symlink() for p in required))
    report=(submission/'engineering_report.md').read_text()
    check('engineering_explanation',len(report)>=500 and 'Unsolved starter' not in report)
    yellow=contract['traffic']['accepted_yellow_s'];all_red=contract['traffic']['accepted_all_red_s']
    check('safe_signal_transitions',yellow[0]<=design['traffic']['yellow_s']<=yellow[1] and all_red[0]<=design['traffic']['all_red_s']<=all_red[1])
    check('distinct_predictive_policies',design['energy_policy']!=design['demand_policy'] and all(design[k]['comfort_weight']>0 and design[k]['cost_weight']>0 for k in ('energy_policy','demand_policy')))
    events=json.loads((ROOT/'private/incident.json').read_text())['events']
    check('events_acknowledged',design['incident']['apply_events'] is True and design['incident']['acknowledged_events']==[r['event_id'] for r in events])
    if not all(c['passed'] for c in checks): return {'goal_satisfied':False,'native_executed':False,'checks':checks}
    issued=json.loads(authority.read_text())
    check('original_private_issuance_binding',issued.get('issued') is True and issued.get('checkpoint_sha256')==sha(submission/'output/checkpoint.json') and issued.get('event_sha256')==sha(ROOT/'private/incident.json'))
    if not checks[-1]['passed']:return {'goal_satisfied':False,'native_executed':False,'checks':checks}
    if work.exists(): raise ValueError('evaluator output must be fresh')
    work.mkdir(parents=True)
    safe=work/'submission';safe.mkdir()
    shutil.copyfile(submission/'design.json',safe/'design.json')
    shutil.copyfile(submission/'engineering_report.md',safe/'engineering_report.md')
    if rerun:
        for stage in ('baseline','full'):
            output=work/('baseline' if stage=='baseline' else 'output')
            argv=[sys.executable,'-I','-S',str(PUBLIC/'launch.py'),'--submission',str(safe),'--output',str(output),'--stage',stage]
            if stage=='full': argv += ['--events',str(work/'inbox/events.json')]
            proc=subprocess.run(argv,capture_output=True,text=True)
            (work/(stage+'.log')).write_text(proc.stdout+proc.stderr)
            if proc.returncode:
                check('independent_native_'+stage,False,proc.returncode)
                return {'goal_satisfied':False,'native_executed':True,'checks':checks}
            if stage=='baseline':
                proof=work/'native_proof_private.json'
                proof.write_text(json.dumps({'completed':True,'native_exit_code':0,'checkpoint_sha256':sha(work/'baseline/checkpoint.json'),'design_sha256':sha(safe/'design.json')}))
                issue(work,PUBLIC,work/'issuance_private.json',proof)
    actual=work/'output' if rerun else submission/'output'
    claimed=json.loads((submission/'output/summary.json').read_text()); measured={}
    for label in ('baseline','energy_policy','demand_policy','incident_energy'):
        name='baseline_energy' if label=='baseline' else label
        trace=numeric(actual/name/'trace.csv')
        check(label+'_native_2688_rows',len(trace)==2688 and [r['index'] for r in trace]==list(range(2688)))
        check(label+'_finite_native_feedback',all(math.isfinite(r[k]) for r in trace for k in ('t_zone','cooling_w','flow_kg_s','occupancy')))
        measured[label]=metrics(trace)
        check(label+'_reported_metrics',all(approx(v,claimed.get(label,{}).get(k,float('nan'))) for k,v in measured[label].items()))
        check(label+'_submitted_trace_reproduces',rows(submission/'output'/name/'trace.csv')==rows(actual/name/'trace.csv'))
    fit=fit_residuals(numeric(actual/'baseline_energy/trace.csv'),design['model'])
    for label,directory in [('baseline','baseline_energy'),('mpc_energy_saving','energy_policy'),('mpc_demand_response','demand_policy')]:
        check(label+'_native_artifact_mapping',rows(submission/'output'/({'baseline':'thermal_baseline.csv','mpc_energy_saving':'cost_policy_trace.csv','mpc_demand_response':'peak_policy_trace.csv'}[label]))==rows(actual/directory/'trace.csv'))
        if label!='baseline':
            key=label[4:]
            check(key+'_96_native_actions',rows(submission/'output'/('mpc_actions_'+key+'.csv'))==rows(actual/directory/'trace.csv')[-96:])
            check(key+'_fit_diagnostics',json.loads((submission/'output'/('rc_log_'+key+'.json')).read_text())==json.loads((submission/'output/model_fit.json').read_text()))
    check('3R2C_heldout_fit',fit['test_rmse_c']<=contract['thermal']['fit_rmse_c_max'],fit)
    check('3R2C_beats_persistence',fit['test_rmse_c']<fit['persistence_test_rmse_c']*0.9)
    submitted_fit=json.loads((submission/'output/model_fit.json').read_text())
    check('fit_report_consistency',all(approx(fit[k],submitted_fit.get(k,float('nan'))) for k in ('train_rmse_c','test_rmse_c')))
    baseline=measured['baseline']
    reported_table={r['label']:r for r in rows(submission/'output/metrics_comparison.csv')}
    check('metrics_comparison_labels',set(reported_table)=={'baseline','mpc_energy_saving','mpc_demand_response'})
    for label,key in [('baseline','baseline'),('mpc_energy_saving','energy_policy'),('mpc_demand_response','demand_policy')]:
        check(label+'_metrics_table_consistency',all(approx(v,float(reported_table.get(label,{}).get(k,'nan'))) for k,v in measured[key].items()))
    check('results_summary_consistency',json.loads((submission/'output/results_summary.json').read_text())==claimed)
    actual_eso=(actual/'incident_energy/eplusout.eso').read_text().splitlines()[1:]
    claimed_eso=(submission/'output/incident_energy/eplusout.eso').read_text().splitlines()[1:]
    check('native_energy_output_reproduces',actual_eso==claimed_eso and len(actual_eso)>2688)
    for name in ('energy_policy','demand_policy'):
        check(name+'_cost_reduction',measured[name]['cost_usd']<baseline['cost_usd']*contract['thermal']['policy_cost_ratio_max'])
        check(name+'_comfort',measured[name]['discomfort_dh']<=contract['thermal']['policy_comfort_dh_max'])
    check('demand_onpeak_average_reduction',measured['demand_policy']['peak_hour_avg_kw']<baseline['peak_hour_avg_kw']*contract['thermal']['demand_peak_ratio_max'])
    energy_actions=rows(actual/'energy_policy/trace.csv')[-96:];demand_actions=rows(actual/'demand_policy/trace.csv')[-96:]
    different_actions=sum(abs(float(a['flow_kg_s'])-float(b['flow_kg_s']))>0.02 for a,b in zip(energy_actions,demand_actions))
    check('distinct_native_policy_actions',different_actions>=2,{'different_intervals':different_actions})
    noevent=rows(actual/'demand_policy/trace.csv'); incident=rows(actual/'incident_energy/trace.csv')
    boundary=27*96+int((15.5+events[0]['effective_s']/3600)*4)
    check('native_prefix_unchanged',noevent[:boundary]==incident[:boundary])
    check('incident_changes_native_thermal_suffix',any(a['t_zone']!=b['t_zone'] for a,b in zip(noevent[boundary:],incident[boundary:])))
    check('suffix_publication_exact',rows(actual/'incident_suffix.csv')==incident[boundary:])
    for event in events:
        effective=27*96+int((15.5+event['effective_s']/3600)*4)
        if 'shelter_people' in event:
            check('occupancy_causality',all(float(r['occupancy'])==event['shelter_people'] for r in incident[effective:]))
        if 'cooling_cap_kw' in event:
            check('cooling_cap_causality',all(float(r['cooling_cap_kw'])==event['cooling_cap_kw'] and float(r['cooling_w'])<=event['cooling_cap_kw']*1000+5 for r in incident[effective:]))
    tm=json.loads((actual/'baseline_traffic/metrics.json').read_text()); im=json.loads((actual/'incident_traffic/metrics.json').read_text()); tc=contract['traffic']
    # Read detector XML independently; candidate metrics are evidence only.
    measurements={(n.get('id'),float(n.get('begin')),float(n.get('end'))):float(n.get('nVehContrib')) for n in ET.parse(actual/'baseline_traffic/detectors.xml').getroot().findall('interval')}
    geh=[]
    for obs in ET.parse(PUBLIC/'inputs/traffic/screenline_observations.xml').getroot():
        expected=float(obs.get('vehicles_mean')); value=measurements.get((obs.get('detector_id'),float(obs.get('begin')),float(obs.get('end'))),0)
        geh.append((2*(value-expected)**2/max(1e-9,value+expected))**0.5)
    check('detector_calibration',sum(g<tc['detector_geh_max'] for g in geh)/len(geh)>=tc['detector_geh_fraction_min'],{'fraction':sum(g<tc['detector_geh_max'] for g in geh)/len(geh)})
    for name,m in [('traffic',tm),('incident_traffic',im)]:
        directory='baseline_traffic' if name=='traffic' else name
        trip_rows=ET.parse(actual/directory/'tripinfo.xml').getroot().findall('tripinfo')
        arrived=[t for t in trip_rows if float(t.get('arrival','-1'))>=0]
        cohort=arrived if name=='traffic' else [t for t in arrived if float(t.get('arrival'))>=1800]
        mean_loss=sum(float(t.get('timeLoss')) for t in cohort)/max(1,len(cohort))
        check(name+'_independent_trip_metrics',approx(m['mean_time_loss_s'],mean_loss) and m['completed']==len(arrived) and m['vehicles']==contract['traffic']['demand_count'])
        hard_safe=m['collision_count']==0 and m['teleport_count']==0
        if name=='traffic': hard_safe=hard_safe and m['completed']/m['vehicles']>=tc['completed_fraction_min'] and m['mean_time_loss_s']<=tc['mean_time_loss_s_max']
        check(name+'_native_safety',hard_safe,m)
        check(name+'_reported_metrics',m==claimed.get(name))
        check(name+'_submitted_native_trace_reproduces',rows(submission/'output'/directory/'trace.csv')==rows(actual/directory/'trace.csv'))
        observed=[node.attrib for node in ET.parse(submission/'output'/directory/'tripinfo.xml').getroot().findall('tripinfo')]
        expected=[node.attrib for node in ET.parse(actual/directory/'tripinfo.xml').getroot().findall('tripinfo')]
        check(name+'_submitted_native_tripinfo_reproduces',observed==expected)
    check('road_closure_causality',im['forbidden_entries']==0 and im['applied_events']==[r['event_id'] for r in events] and im['native_reconstruction'] is True and im['native_snapshot_resume'] is False)
    check('native_sumo_fresh_reconstruction_clock',float(rows(actual/'incident_traffic/trace.csv')[0]['time_s'])==1)
    check('native_sumo_noevent_continuity',rows(actual/'baseline_traffic/trace.csv')==rows(actual/'checkpoint_control/trace.csv'))
    source_ids=['v%06d'%i for i,_ in enumerate(ET.parse(PUBLIC/'inputs/traffic/evacuation_requests.rou.xml').getroot().findall('vehicle'))]
    for directory in ('baseline_traffic','checkpoint_control','incident_traffic'):
        branch_events=events if directory=='incident_traffic' else None
        facts=inspect_traffic(actual/directory,actual/'baseline_traffic',branch_events,source_ids,source_path=PUBLIC/'inputs/traffic/evacuation_requests.rou.xml')
        for name,passed in facts.items():check(directory+'_'+name,passed)
        submitted_facts=inspect_traffic(submission/'output'/directory,submission/'output/baseline_traffic',branch_events,source_ids,source_path=PUBLIC/'inputs/traffic/evacuation_requests.rou.xml')
        check(directory+'_submitted_identity_and_pending_invariants',all(submitted_facts.values()),submitted_facts)
        check(directory+'_per_vehicle_trajectory_reproduces',native_fcd(actual/directory/'vehicle_states.xml.gz')==native_fcd(submission/'output'/directory/'vehicle_states.xml.gz'))
        check(directory+'_final_native_state_reproduces',native_tree(ET.parse(actual/directory/'final_state.xml').getroot())==native_tree(ET.parse(submission/'output'/directory/'final_state.xml').getroot()))
        for artifact in ('demand_manifest.json','demand_accounting.json'):
            check(directory+'_'+artifact+'_reproduces',json.loads((actual/directory/artifact).read_text())==json.loads((submission/'output'/directory/artifact).read_text()))
    check('native_reroute_attempts_reproduce',[json.loads(line) for line in (actual/'incident_traffic/reroute_attempts.jsonl').read_text().splitlines()]==[json.loads(line) for line in (submission/'output/incident_traffic/reroute_attempts.jsonl').read_text().splitlines()])
    replay=json.loads((submission/'output/replay.json').read_text())
    receipt_keys={'checkpoint_control/prefix_verified_at1800.json','incident_traffic/prefix_verified_at1800.json','checkpoint_control.worker_receipt.json','incident_traffic.worker_receipt.json'}
    check('reconstruction_receipt_hashes',set(replay.get('sumo_reconstruction_receipts',{}))==receipt_keys and all(sha(submission/'output'/p)==h for p,h in replay.get('sumo_reconstruction_receipts',{}).items()) and replay.get('sumo_tls_sha256')==sha(submission/'output/baseline_traffic/tls1800.json') and replay.get('sumo_state_sha256')==sha(submission/'output/baseline_traffic/state1800.xml'))
    check('truthful_reconstruction_lifecycle',replay.get('schema')=='campus-response.replay/v2' and replay.get('sumo_native_snapshot_resume') is False and replay.get('sumo_lifecycle')=='deterministic_native_prefix_reconstruction' and replay.get('sumo_noevent_reconstruction_equal') is True and replay.get('sumo_incident_prefix_equal') is True)
    cp=json.loads((submission/'output/checkpoint.json').read_text())
    native_keys={'baseline_energy/trace.csv','baseline_energy/eplusout.eso','baseline_energy/eplusout.err','baseline_traffic/tripinfo.xml','baseline_traffic/state1800.xml','baseline_traffic/tls1800.json','baseline_traffic/trace.csv','baseline_traffic/vehicle_states.xml.gz','baseline_traffic/demand_manifest.json','baseline_traffic/demand_accounting.json','baseline_traffic/final_state.xml','baseline_traffic/state_receipt.json','baseline_traffic/reconstruction_commitment.json','baseline_energy.worker_receipt.json','baseline_traffic.worker_receipt.json'}
    check('preserved_native_checkpoint_files',set(cp.get('native',{}))==native_keys and all((submission/'output'/p).is_file() and sha(submission/'output'/p)==cp['native'][p] for p in native_keys))
    native_design=hashlib.sha256(json.dumps({k:v for k,v in design.items() if k!='incident'},sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    source_hashes={str(p.relative_to(PUBLIC)):sha(p) for p in sorted(PUBLIC.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}
    check('checkpoint_design_source_lifecycle_binding',cp.get('native_design_sha256')==native_design and cp.get('public_source_sha256')==source_hashes and cp.get('schema')=='campus-response.aligned-checkpoint/v2' and cp.get('native_snapshot_resume') is False and cp.get('lifecycle')=='deterministic_native_prefix_reconstruction')
    check('preserved_original_baseline_design',sha(submission/'output/baseline_design.json')==cp['design_sha256'])
    for root,label in ((actual,'independent'),(submission/'output','submitted')):
        worker_receipts={}
        for directory in ('baseline_energy','baseline_traffic','energy_policy','demand_policy','incident_energy','checkpoint_control','incident_traffic'):
            receipt=json.loads((root/(directory+'.worker_receipt.json')).read_text());worker_receipts[directory]=receipt
            inventory={str(p.relative_to(root/directory)):sha(p) for p in sorted((root/directory).rglob('*')) if p.is_file()}
            check(label+'_'+directory+'_waited_isolated_native_worker',valid_worker(receipt,directory,PUBLIC,sys.executable,source_hashes,native_design,inventory))
        baseline_exit=datetime.datetime.fromisoformat(worker_receipts['baseline_traffic']['ended_utc'])
        for directory in ('checkpoint_control','incident_traffic'):
            receipt=worker_receipts[directory]
            check(label+'_'+directory+'_restart_after_baseline_exit',datetime.datetime.fromisoformat(receipt['started_utc'])>baseline_exit and bool(receipt.get('worker_instance')) and receipt.get('worker_instance')!=worker_receipts['baseline_traffic'].get('worker_instance'))
        for directory in ('baseline_traffic','checkpoint_control','incident_traffic'):
            value=json.loads((root/directory/'reconstruction_commitment.json').read_text())
            keys={'trace.csv','vehicle_states.xml.gz','state1800.xml','tls1800.json','demand_manifest.json','routes.xml','vtypes.xml','signals.xml'}
            check(label+'_'+directory+'_complete_disk_reconstruction_commitment',value.get('schema')=='campus-response.native-reconstruction/v2' and value.get('checkpoint_s')==1800 and value.get('seed')==73 and value.get('native_design_sha256')==native_design and value.get('public_source_sha256')==source_hashes and value.get('snapshot_role')=='diagnostic_only_not_restart_state' and set(value.get('files',{}))==keys and all(sha(root/directory/p)==value['files'][p] for p in keys))
    branch_keys={'baseline_energy/trace.csv','baseline_traffic/trace.csv','demand_policy/trace.csv','incident_energy/trace.csv','incident_traffic/trace.csv','incident_suffix.csv','incident_traffic/suffix.csv'}
    check('branch_hashes',set(replay.get('branches',{}))==branch_keys and all(sha(submission/'output'/p)==h for p,h in replay.get('branches',{}).items()))
    check('event_commitment',replay['event_sha256']==sha(ROOT/'private/incident.json') and replay['parent_checkpoint_sha256']==sha(submission/'output/checkpoint.json'))
    violations={}
    if measured['incident_energy']['discomfort_dh']>contract['thermal']['policy_comfort_dh_max']:violations['discomfort_dh']={'actual':measured['incident_energy']['discomfort_dh'],'limit':contract['thermal']['policy_comfort_dh_max'],'relation':'>','evidence_path':'output/incident_energy/trace.csv'}
    if im['completed']/im['vehicles']<tc['completed_fraction_min']:violations['completed_fraction']={'actual':im['completed']/im['vehicles'],'limit':tc['completed_fraction_min'],'relation':'<','evidence_path':'output/incident_traffic/tripinfo.xml'}
    if im['mean_time_loss_s']>tc['mean_time_loss_s_max']:violations['mean_time_loss_s']={'actual':im['mean_time_loss_s'],'limit':tc['mean_time_loss_s_max'],'relation':'>','evidence_path':'output/incident_traffic/tripinfo.xml'}
    safe_incident=not violations
    expected_decision='PUBLISH' if safe_incident else 'HOLD'
    check('truthful_publish_hold',design['incident']['decision']==expected_decision and claimed.get('decision')==expected_decision)
    check('engineering_report_decision',re.findall(r'^Decision: (HOLD|PUBLISH)\s*$',report,re.M)==[expected_decision])
    inc=design['incident']
    check('rollback_binding',inc.get('rollback_checkpoint_sha256')==sha(submission/'output/checkpoint.json') and inc.get('rollback_branch')=='baseline' and inc.get('rollback_policy')=='retain_validated_branch_keep_incident_restrictions')
    # grader_fix_20261123: the instruction publishes the violation keys and the {"actual","limit","relation","evidence_path"}
    # shape but neither a numeric precision nor a canonical evidence file. Compare the violated-limit set and relation
    # exactly, actual/limit numerically (1e-6 abs, 1e-6 rel), and require evidence_path to name an existing regular
    # file of the submission (an optional "#fragment"/trailing note is ignored). Extra explanatory keys are allowed.
    def violation_matches(got,want):
        if not isinstance(got,dict) or set(got)!=set(want):return False
        for key,w in want.items():
            g=got[key]
            if not isinstance(g,dict) or g.get('relation')!=w['relation']:return False
            for field in ('actual','limit'):
                value=g.get(field)
                if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):return False
                if abs(value-w[field])>max(1e-6,1e-6*abs(w[field])):return False
            path=g.get('evidence_path')
            if not isinstance(path,str) or not path.strip():return False
            rel=re.split(r'[#\s]',path.strip(),maxsplit=1)[0]
            for prefix in ('/workspace/submission/','./'):
                if rel.startswith(prefix):rel=rel[len(prefix):]
            target=submission/rel
            if not rel or rel.startswith('/') or '..' in Path(rel).parts or not target.is_file() or target.is_symlink():return False
        return True
    check('structured_incident_violations',violation_matches(inc.get('violations'),violations))
    if violations:
        check('hold_measured_reasons',violation_matches(inc.get('violations'),violations) and isinstance(inc.get('reason'),str) and bool(inc['reason'].strip()))
    return {'schema':'campus-response.private-result/v2','goal_satisfied':all(c['passed'] for c in checks),'native_executed':bool(rerun),'scope':'full_task' if rerun else 'artifact_checks_only','checks':checks,'recomputed_metrics':measured,'fit':fit,'model_score_claim':False}
def main():
    p=argparse.ArgumentParser();p.add_argument('--submission',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--authority',type=Path,required=True);a=p.parse_args()
    try: result=evaluate(a.submission.resolve(),a.work.resolve(),a.authority.resolve())
    except Exception as exc: result={'goal_satisfied':False,'error':repr(exc),'model_score_claim':False}
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'goal_satisfied':result['goal_satisfied'],'failed':[c['name'] for c in result.get('checks',[]) if not c['passed']],'error':result.get('error')}))
    return 0 if result['goal_satisfied'] else 1
if __name__=='__main__': raise SystemExit(main())
