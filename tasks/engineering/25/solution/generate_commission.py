"""Private reproducible synthetic seed construction, NOT a model blind run.

Classical RK4 h=.25s generates a target orbit and inverse-integrates the chaser
from a physically admissible inspection state. The evaluator is independent
SciPy DOP853; it does not import this generator or its pilot.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

MU=398600.4418
INITIAL=[7000.,0.,0.,0.,7.546,0.,127.4]
H=.25

def norm(v): return math.sqrt(sum(x*x for x in v))
def derivative(state,force):
    radius=norm(state[:3]);size=norm(force)
    return state[3:6]+[-MU*state[i]/radius**3+force[i]/state[6]/1000 for i in range(3)]+[-size/(1850*9.80665)]

def rk4(state,dt,force):
    k1=derivative(state,force)
    k2=derivative([s+dt*k/2 for s,k in zip(state,k1)],force)
    k3=derivative([s+dt*k/2 for s,k in zip(state,k2)],force)
    k4=derivative([s+dt*k for s,k in zip(state,k3)],force)
    return [s+dt*(a+2*b+2*c+d)/6 for s,a,b,c,d in zip(state,k1,k2,k3,k4)]

def construct():
    trajectory=[INITIAL[:]]
    for _ in range(1020):trajectory.append(rk4(trajectory[-1],H,[0.,0.,0.]))
    ephemeris=[dict(time_s=t,state=trajectory[int(t/H)][:6]) for t in range(0,256,15)]
    pilot=[]
    for t in range(0,255,15):
        velocity=trajectory[int((t+7.5)/H)][3:6]
        unit=[-v/norm(velocity) for v in velocity]
        throttle=0. if t in (105,120) else .2
        pilot.append(dict(time_s=t,throttle=throttle,direction=unit,force=[.42*throttle*u for u in unit]))
    target=trajectory[-1];along=[v/norm(target[3:6]) for v in target[3:6]]
    craft=[target[i]-.04*along[i] for i in range(3)]+[target[i+3]+.00003*along[i] for i in range(3)]
    craft += [127.4-.42*.2*225/(1850*9.80665)]
    for command in reversed(pilot):
        for _ in range(60):craft=rk4(craft,-H,command['force'])
    return dict(target_ephemeris=ephemeris,chaser_initial_state=craft[:6],recovered_initial_mass_kg=craft[6],pilot=pilot,
                method='classical RK4 h=.25s, reverse 17 constant-force intervals, no threshold fitting')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path)
    arguments=parser.parse_args();result=construct()
    frozen=Path(__file__).resolve().parents[1]/'environment/public/mission_r3.json'
    mission=json.loads(frozen.read_text())
    result['frozen_mission_sha256']=hashlib.sha256(frozen.read_bytes()).hexdigest()
    result['max_initial_state_difference']=max(abs(a-b) for a,b in zip(result['chaser_initial_state'],mission['chaser_initial_state']))
    result['max_ephemeris_difference']=max(abs(a-b) for r,s in zip(result['target_ephemeris'],mission['target_ephemeris']) for a,b in zip(r['state'],s['state']))
    assert result['max_initial_state_difference']<2e-9
    assert result['max_ephemeris_difference']<2e-9
    assert abs(result['recovered_initial_mass_kg']-mission['initial_mass_kg'])<1e-9
    encoded=json.dumps(result,indent=2)+'\n'
    if arguments.output: arguments.output.write_text(encoded)
    else: print(encoded,end='')

if __name__=='__main__':main()
