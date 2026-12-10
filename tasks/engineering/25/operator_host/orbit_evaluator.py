"""Independent DOP853 physical integration for commissioned rendezvous R3."""
import argparse,csv,json,math
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

def continuous_minimum_range(run):
    """Include interior relative-distance extrema, not only display samples."""
    def rate(t):
        state=run.sol(t)
        return float(np.dot(state[6:9]-state[:3],state[9:12]-state[3:6]))
    times=list(run.t)
    for left,right in zip(run.t,run.t[1:]):
        a,b=rate(left),rate(right)
        if a*b<0: times.append(brentq(rate,left,right,xtol=1e-10))
    return min(float(np.linalg.norm(run.sol(t)[6:9]-run.sol(t)[:3])*1000) for t in times)

def controls(path,begin,end,mission,event=None):
    if Path(path).stat().st_size>128*1024: raise ValueError('Control CSV exceeds128KiB parser bound')
    with Path(path).open(newline='') as stream:
        reader=csv.DictReader(stream)
        if reader.fieldnames!=['time_s','throttle','ux','uy','uz']: raise ValueError('Exact ordered nonduplicated control CSV header required')
        raw=list(reader)
    if len(raw)!=(end-begin)//15: raise ValueError('Control phase row count/time coverage differs')
    result=[]
    for i,row in enumerate(raw):
        if set(row)!={'time_s','throttle','ux','uy','uz'}: raise ValueError('Control schema differs')
        values=[float(row[k]) for k in ('time_s','throttle','ux','uy','uz')]
        t,throttle,*u=values
        if any(not math.isfinite(v) for v in values) or t!=begin+15*i or not 0<=throttle<=mission['max_duty_cycle']+1e-12: raise ValueError('Nonfinite, wrong-time or thrust/duty violation')
        norm=math.sqrt(sum(x*x for x in u))
        if throttle>0 and abs(norm-1)>1e-9 or throttle==0 and norm>1+1e-9: raise ValueError('Thrust direction must be a unit vector')
        if event and any(t<hi and t+15>lo for lo,hi in event['no_fire_windows_s']) and throttle!=0: raise ValueError('Burn overlaps authoritative no-fire window')
        result.append((t,np.array(u)*mission['max_thrust_N']*throttle))
    return result

def derivative(state,force,mission):
    target,craft=state[:6],state[6:12]
    mu=mission['mu_km3_s2'];rt=np.linalg.norm(target[:3]);rc=np.linalg.norm(craft[:3])
    return np.r_[target[3:],-mu*target[:3]/rt**3,craft[3:],-mu*craft[:3]/rc**3+force/state[12]/1000.,
                 -np.linalg.norm(force)/(mission['specific_impulse_s']*9.80665)]

def evaluate(mission,plan,phase,checkpoint=None,event=None):
    if [r['time_s'] for r in mission['target_ephemeris']]!=list(range(0,256,15)): raise ValueError('Target ephemeris has a wrong time base')
    if phase=='baseline':
        begin,end=0,90;state=np.r_[mission['target_initial_state'],mission['chaser_initial_state'],mission['initial_mass_kg']]
        radius=mission['baseline_keepout_m']
    else:
        if not checkpoint or not event or event['effective_after_s']!=90 or event['keepout_radius_m']!=32 or event['no_fire_windows_s']!=[[105,135]]: raise ValueError('Wrong same-trial event/checkpoint')
        begin,end=90,255;state=np.array(checkpoint['terminal_state'],dtype=float);radius=event['keepout_radius_m']
    commands=controls(plan,begin,end,mission,event)
    history=[];ranges=[]
    for t,force in commands:
        times=np.linspace(t,t+15,61)
        run=solve_ivp(lambda _,s:derivative(s,force,mission),(t,t+15),state,method='DOP853',rtol=2e-13,atol=1e-13,t_eval=times,dense_output=True)
        if not run.success or not np.isfinite(run.y).all(): raise RuntimeError('Independent DOP853 numerical solve failed')
        minimum=continuous_minimum_range(run)
        if minimum<radius-1e-7: raise ValueError('Trajectory crosses keepout at an independently located interior extremum')
        ranges.append(minimum)
        for time,sample in zip(run.t,run.y.T):
            distance=float(np.linalg.norm(sample[6:9]-sample[:3])*1000.)
            if distance<radius-1e-7: raise ValueError('Trajectory enters the true moving target keepout volume')
            if sample[12]<mission['dry_mass_kg'] or sample[12]>mission['initial_mass_kg']+1e-8: raise ValueError('Propellant/mass accounting fails')
            ranges.append(distance)
            history.append(dict(time_s=float(time),state=sample.tolist(),range_m=distance))
        state=run.y[:,-1]
    # Independently establish that ephemeris rows refer to the actual target,
    # not the source's mismatched180s endpoint compared with a255s chaser.
    target0=np.r_[mission['target_initial_state'],mission['chaser_initial_state'],mission['initial_mass_kg']]
    coast=solve_ivp(lambda _,s:derivative(s,np.zeros(3),mission),(0,255),target0,method='DOP853',
                    rtol=2e-13,atol=1e-13,t_eval=[r['time_s'] for r in mission['target_ephemeris']])
    target_error=float(np.max(np.abs(coast.y[:6].T-np.array([r['state'] for r in mission['target_ephemeris']]))))
    if target_error>1e-8: raise ValueError('Frozen target ephemeris is not a self-consistent same-clock two-body orbit')
    result=dict(schema='rendezvous-commission-R3-native',phase=phase,terminal_state=state.tolist(),
                samples=history,min_range_m=min(ranges),target_ephemeris_max_error=target_error,passed=True)
    if phase=='suffix':
        tangent=state[3:6]/np.linalg.norm(state[3:6]);holdpoint=state[:3]-.04*tangent
        pose_tolerance=(mission['holdpoint_behind_target_m']-radius)/2
        velocity_limit=pose_tolerance/mission['hold_safety_duration_s']
        position=float(np.linalg.norm(state[6:9]-state[:3]));velocity=float(np.linalg.norm(state[9:12]-state[3:6]))
        pose=float(np.linalg.norm(state[6:9]-holdpoint)*1000.)
        hold=solve_ivp(lambda _,s:derivative(s,np.zeros(3),mission),(255,315),state,method='DOP853',
            rtol=2e-13,atol=1e-13,t_eval=np.linspace(255,315,241),dense_output=True)
        if not hold.success: raise RuntimeError('Independent hold lookahead solve failed')
        hold_ranges=np.linalg.norm(hold.y[6:9]-hold.y[:3],axis=0)*1000.
        hold_minimum=continuous_minimum_range(hold)
        checks=dict(original_5km_position=position<=mission['original_outer_position_gate_km'],
                    original_10m_s_velocity=velocity<=mission['original_outer_velocity_gate_km_s'],
                    source_derived_standoff_pose=pose<=pose_tolerance,
                    source_derived_hold_drift_velocity=velocity*1000<=velocity_limit,
                    actual_60s_coast_keepout=bool(np.isfinite(hold_ranges).all() and hold_minimum>=radius))
        result.update(checks=checks,pose_error_m=pose,relative_velocity_m_s=velocity*1000,
                      hold_min_range_m=hold_minimum,pose_tolerance_m=pose_tolerance,velocity_limit_m_s=velocity_limit,passed=all(checks.values()))
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--mission',type=Path,required=True);p.add_argument('--plan',type=Path,required=True)
    p.add_argument('--phase',choices=['baseline','suffix'],required=True);p.add_argument('--checkpoint',type=Path);p.add_argument('--event',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    try: result=evaluate(json.loads(a.mission.read_text()),a.plan,a.phase,
        json.loads(a.checkpoint.read_text()) if a.checkpoint else None,json.loads(a.event.read_text()) if a.event else None)
    except (ValueError,KeyError,FileNotFoundError) as error: result=dict(schema='rendezvous-commission-R3-native',phase=a.phase,passed=False,reason=str(error))
    a.output.write_text(json.dumps(result,sort_keys=True,allow_nan=False)+'\n')
    return 0 if result.get('passed') is True else 1

if __name__=='__main__': raise SystemExit(main())
