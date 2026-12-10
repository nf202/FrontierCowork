#!/usr/bin/env python3
"""Variable-EI Euler-Bernoulli simply-supported beam, composite bottom plate."""
import math

def section(b,h,tf,tw,t):
    rect=[(b*tf,tf/2,b*tf**3/12),(tw*(h-2*tf),h/2,tw*(h-2*tf)**3/12),(b*tf,h-tf/2,b*tf**3/12)]
    if t: rect.append((b*t,-t/2,b*t**3/12))
    area=sum(a for a,y,i in rect); cy=sum(a*y for a,y,i in rect)/area
    inertia=sum(i+a*(y-cy)**2 for a,y,i in rect)
    return inertia,cy+t,h-cy

def solve_one(q,t,b=.3,h=.9,tf=.02,tw=.01,L=20.,factor=1.,n=800):
    # kN/m is already per girder; plate dimensions m.
    qp=7850*9.80665*b*t/1000*factor
    left,right=(L-8)/2,(L+8)/2
    reaction=(q*L+qp*8)/2
    def moment(x):
        return reaction*x-q*x*x/2-qp*max(0,x-left)**2/2+qp*max(0,x-right)**2/2
    delta=0.; peak=0.
    for a,c,tt in ((0,left,0.),(left,right,t),(right,L,0.)):
        I,cb,ct=section(b,h,tf,tw,tt)
        dx=(c-a)/n
        for k in range(n):
            x=a+(k+.5)*dx; m=min(x,L-x)/2
            delta+=moment(x)*1000*m/(200e9*I)*dx
        # Moment is concave, maximum at dM/dx=0 or an interval endpoint.
        candidates=[a,c,L/2]
        for x in candidates:
            if a<=x<=c: peak=max(peak,moment(x)*1000*max(cb,ct)/I/1e6)
    return {'deflection_mm':delta*1000,'stress_MPa':peak,'moment_kNm':moment(L/2),'plate_mass_kg':2*7850*b*t*8,'load_kN_m':q*2}
