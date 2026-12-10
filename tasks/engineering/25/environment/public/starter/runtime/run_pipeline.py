"""Original current-commission public tool: live controls plus actual native CAD.

The private independent DOP853/holdpoint/lookahead/equivalence grader is separate.
This tool does not issue a task score or bypass baseline/bulletin obligations.
"""
import argparse,csv,hashlib,json
from pathlib import Path
from integrate import controls,propagate
from native_freecad_runner import run as native_run
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(starter,candidate,output,phase='baseline',checkpoint=None,event=None):
    starter,candidate,output=map(Path,(starter,candidate,output))
    if phase not in('baseline','suffix')or output.exists():raise ValueError('Fresh output and explicit phase required')
    mission=json.loads((starter.parent/'mission_r3.json').read_text())
    if phase=='baseline':
        start,stop=0,90;state=mission['target_initial_state']+mission['chaser_initial_state']+[mission['initial_mass_kg']];revision='r00'
    else:
        if checkpoint is None or event is None:raise ValueError('Real committed state and issued bulletin required')
        cp=json.loads(Path(checkpoint).read_text());notice=json.loads(Path(event).read_text())
        if notice['checkpoint_sha256']!=sha(checkpoint):raise ValueError('Bulletin does not bind this committed state')
        start,stop=90,255;state=cp['terminal_state'];revision='r01'
    plan=controls(candidate/('control.csv'if phase=='baseline'else'control_r01.csv'),start,stop)
    if phase=='suffix':
        for i,(throttle,_)in enumerate(plan):
            t=start+15*i
            if throttle and any(t<b and t+15>a for a,b in notice['no_fire_windows_s']):raise ValueError('Issued no-fire interval')
    trajectory=propagate(mission,plan,start,state);output.mkdir(parents=True)
    with(output/'trajectory.csv').open('w',newline='')as f:
        writer=csv.writer(f);writer.writerow(['time_s',*['state_'+str(i)for i in range(13)]]);writer.writerows(trajectory)
    report={'nature':'Public numerical aid only, not operator commitment or task acceptance','phase':phase,'terminal_state':list(trajectory[-1][1:]),'mission_sha256':sha(starter.parent/'mission_r3.json'),'control_sha256':sha(candidate/('control.csv'if phase=='baseline'else'control_r01.csv'))}
    (output/'public_simulation.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    native=native_run(candidate/revision/'docking_fixture.FCStd',starter/'fixture_spec.yaml',starter/'docking_fixture_geometry.yaml',output/'native_readback.json',event if phase=='suffix'else None)
    (output/'native_process.json').write_text(json.dumps(native,indent=2)+'\n')
    if native['returncode']!=0:raise RuntimeError('Actual native readback failed/held; no synthetic success')
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in('starter','candidate','output'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--phase',choices=('baseline','suffix'),default='baseline');p.add_argument('--checkpoint',type=Path);p.add_argument('--event',type=Path);a=p.parse_args()
    print(json.dumps(run(a.starter,a.candidate,a.output,a.phase,a.checkpoint,a.event)))
