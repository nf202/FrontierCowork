#!/usr/bin/env python3
"""Private feasibility builder: fit the declared physical equations to native data."""
import argparse
import csv
import json
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from scipy.signal import lfilter

def fit(path):
    with path.open() as f: raw=list(csv.DictReader(f))
    z=np.array([float(r['t_zone']) for r in raw[:2016]])
    u=np.array([[float(r[k]) for k in ('t_outdoor','solar','occupancy','cooling_w')] for r in raw[1:2016]])
    keys=['R_ao','R_am','R_mo','C_a','C_m','solar_area','people_gain']
    lo=np.array([0.0002,0.0002,0.0002,1e5,1e5,0.001,0.01]);hi=np.array([1,1,1,1e9,1e10,50,500])
    def residual(theta):
        ra,ram,rm,ca,cm,sol,people=np.exp(theta)
        a=np.array([[1-30/ca*(1/ra+1/ram),30/ca/ram],[30/cm/ram,1-30/cm*(1/ram+1/rm)]])
        b=np.array([[30/ca/ra,30/ca*sol,30/ca*people,-30/ca],[30/cm/rm,0,0,0]])
        aa=np.linalg.matrix_power(a,30);bb=sum((np.linalg.matrix_power(a,j)@b for j in range(30)))
        forcing=aa[1,0]*z[:-1]+u@bb[1]
        nextmass,_=lfilter([1],[1,-aa[1,1]],forcing,zi=[aa[1,1]*z[0]])
        premass=np.r_[z[0],nextmass[:-1]]
        predicted=aa[0,0]*z[:-1]+aa[0,1]*premass+u@bb[0]
        return predicted-z[1:]
    best=None
    for seed in ([.02,.005,.02,3e6,1e7,1,100],[.005,.003,.05,8e5,2e7,2,120],[.01,.01,.01,2e6,5e7,4,100]):
        result=least_squares(residual,np.log(seed),bounds=(np.log(lo),np.log(hi)),max_nfev=160)
        if best is None or result.cost<best.cost: best=result
    return dict(zip(keys,np.exp(best.x).tolist()))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--trace',type=Path,required=True);ap.add_argument('--design',type=Path,required=True);a=ap.parse_args()
    design=json.loads(a.design.read_text());design['model']=fit(a.trace)
    a.design.write_text(json.dumps(design,indent=2)+'\n');print(json.dumps(design['model']))
