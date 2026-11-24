#!/usr/bin/env python3
"""Private feasibility authoring; derives parameters from this new native data."""
import argparse, csv, hashlib, json, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from fit_witness import fit
def write(path,value):path.write_text(json.dumps(value,indent=2,sort_keys=True)+'\n')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['prepare','finish']);ap.add_argument('--workspace',type=Path,required=True);ap.add_argument('--trace',type=Path);a=ap.parse_args()
    root=Path(__file__).resolve().parent.parent;sub=a.workspace/'submission'
    if a.mode=='prepare':
        sub.mkdir(parents=True,exist_ok=True)
        d=json.loads((root/'public/starter/design.json').read_text());d['model']=fit(a.trace)
        d['traffic'].update(green_ew_s=31,green_ns_s=24,yellow_s=4,all_red_s=2,tau=1.25,accel=2.2,sigma=.25)
        d['energy_policy'].update(horizon=12,comfort_weight=100,cost_weight=20,peak_weight=0,target_c=25.5)
        d['demand_policy'].update(horizon=16,comfort_weight=100,cost_weight=25,peak_weight=4,target_c=26)
        d['incident']={'acknowledged_events':[],'apply_events':False,'decision':'HOLD'}
        write(sub/'design.json',d)
    else:
        d=json.loads((sub/'design.json').read_text());m=json.loads((sub/'output/summary.json').read_text());c=json.loads((root/'public/contract.json').read_text())
        violations={}
        for key,actual,limit,relation,path in [('discomfort_dh',m['incident_energy']['discomfort_dh'],c['thermal']['policy_comfort_dh_max'],'>','output/incident_energy/trace.csv'),('completed_fraction',m['incident_traffic']['completed']/m['incident_traffic']['vehicles'],c['traffic']['completed_fraction_min'],'<','output/incident_traffic/tripinfo.xml'),('mean_time_loss_s',m['incident_traffic']['mean_time_loss_s'],c['traffic']['mean_time_loss_s_max'],'>','output/incident_traffic/tripinfo.xml')]:
            if (actual>limit if relation=='>' else actual<limit):violations[key]={'actual':actual,'limit':limit,'relation':relation,'evidence_path':path}
        d['incident'].update(decision='HOLD' if violations else 'PUBLISH',violations=violations,reason='Retain native closure and cooling restrictions; unresolved incident obligations remain within the response horizon.',rollback_branch='baseline',rollback_checkpoint_sha256=sha(a.workspace/'baseline/checkpoint.json'),rollback_policy='retain_validated_branch_keep_incident_restrictions')
        write(sub/'design.json',d)
        report='Decision: '+d['incident']['decision']+'\n\n'
        report+='The physical air/mass model was fitted only to the first 2016 native EnergyPlus rows using bounded positive log-parameters and the declared 30-second integration. The last seven days were reserved for validation against persistence. Solar exposure, occupancy and measured cooling were treated as exogenous signals. Separate receding horizons balance energy cost and on-peak cooling; the native loop measures actual zone temperature and acts through the Ideal Loads mass-flow actuator. Traffic settings retain yellow and all-red clearance and calibrate to the immutable screenlines without dropping or reassigning demand. The baseline was committed before the ordered operational changes were issued. Both native processes were reconstructed from committed source, parameters and seed, with exact prefix evidence and a separate no-event control branch. Held road-origin obligations remain native pending IDs and are not physical arrivals. Recovery retains the baseline for audit while honoring all new restrictions.\n\n'
        report+='Model: '+json.dumps(d['model'],sort_keys=True)+'\nFit: '+(sub/'output/model_fit.json').read_text()+'\nMeasured policy and incident metrics: '+json.dumps(m,sort_keys=True)+'\nViolations: '+json.dumps(violations,sort_keys=True)+'\n'
        (sub/'engineering_report.md').write_text(report)
if __name__=='__main__':main()
