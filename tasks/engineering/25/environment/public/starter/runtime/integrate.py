"""Original transparent two-body/thrust propagation; NOT the private grader."""
import csv,math
from pathlib import Path
def norm(v):return math.sqrt(sum(x*x for x in v))
def controls(path,start,stop,step=15):
    with Path(path).open(newline='')as f:r=csv.DictReader(f);rows=list(r);fields=r.fieldnames
    if fields!=['time_s','throttle','ux','uy','uz']or len(rows)!=int((stop-start)/step):raise ValueError('Exact phase control schedule required')
    result=[]
    for i,row in enumerate(rows):
        t,p,*u=[float(row[k])for k in fields]
        length=norm(u)
        if not all(math.isfinite(v)for v in(t,p,*u))or t!=start+i*step or not 0<=p<=.28 or(p>0 and abs(length-1)>1e-9)or(p==0 and length>1+1e-9):raise ValueError('Invalid time/duty/unit control')
        result.append((p,u))
    return result
def derivative(state,mission,command):
    mu=float(mission['mu_km3_s2']);mass=state[12];p,u=command
    result=[]
    for offset in(0,6):
        radius=norm(state[offset:offset+3]);result.extend(state[offset+3:offset+6])
        result.extend(-mu*state[offset+i]/radius**3+(mission['max_thrust_N']*p*u[i]/mass/1000 if offset==6 else 0)for i in range(3))
    result.append(-mission['max_thrust_N']*p/(mission['specific_impulse_s']*9.80665))
    return result
def step(state,dt,mission,command):
    f=lambda s:derivative(s,mission,command);a=f(state);b=f([v+dt*k/2 for v,k in zip(state,a)]);c=f([v+dt*k/2 for v,k in zip(state,b)]);d=f([v+dt*k for v,k in zip(state,c)])
    return [v+dt*(w+2*x+2*y+z)/6 for v,w,x,y,z in zip(state,a,b,c,d)]
def propagate(mission,plan,start,initial,dt=.25):
    state=list(initial);rows=[(float(start),*state)]
    if not 0<dt<=.25:raise ValueError('Public integration step bound .25s')
    for segment,command in enumerate(plan):
        now=start+15*segment;end=now+15
        while now<end-1e-10:
            h=min(dt,end-now);state=step(state,h,mission,command);now+=h
            if state[12]<mission['dry_mass_kg']:raise ValueError('Dry-mass boundary')
        rows.append((float(end),*state))
    return rows
