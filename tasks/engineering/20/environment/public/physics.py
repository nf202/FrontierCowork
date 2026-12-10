"""Public 3R2C equations and bounded receding-horizon control infrastructure."""
import math

FLOWS = (0.0, 0.12, 0.28)

def tariff(hour):
    hour %= 24
    return 0.29 if 16 <= hour < 19 else (0.14 if 11 <= hour < 16 else 0.07)

def advance(model, zone, mass, outdoor, solar, people, cooling):
    # Three resistances: air-outdoor, air-mass, mass-outdoor; two capacitances.
    for _ in range(30):
        za = ((outdoor-zone)/model['R_ao'] + (mass-zone)/model['R_am']
              + model['solar_area']*solar + model['people_gain']*people-cooling)/model['C_a']
        ma = ((zone-mass)/model['R_am']+(outdoor-mass)/model['R_mo'])/model['C_m']
        zone, mass = zone+30*za, mass+30*ma
    return zone, mass

def choose(model, policy, zone, mass, outdoor, solar, people, hour, cap=10000):
    horizon = int(policy['horizon'])
    beam = [(0.0, zone, mass, 0.0)]
    for step in range(horizon):
        candidates = []
        h = (hour+0.25*step)%24
        for cost, z, m, first in beam:
            for flow in FLOWS:
                cooling = min(cap, max(0, flow*1006*(z-14)))
                z2,m2 = advance(model,z,m,outdoor,solar,people,cooling)
                discomfort = max(0, z2-policy['target_c'])**2 + max(0,23-z2)**2
                penalty = policy['comfort_weight']*discomfort
                penalty += policy['cost_weight']*cooling/3000*0.25*tariff(h)
                if 16 <= h < 19:
                    penalty += policy['peak_weight']*(cooling/1000)**2
                candidates.append((cost+penalty,z2,m2,flow if step==0 else first))
        beam = sorted(candidates, key=lambda x:x[0])[:8]
    return beam[0][3]

def validate_design(design):
    m=design['model']
    bounds={'R_ao':(0.0001,1),'R_am':(0.0001,1),'R_mo':(0.0001,1),
            'C_a':(100000,1e9),'C_m':(100000,1e10),'solar_area':(0,50),'people_gain':(0,500)}
    for k,(lo,hi) in bounds.items():
        if not isinstance(m.get(k),(int,float)) or not math.isfinite(m[k]) or not lo <= m[k] <= hi:
            raise ValueError('invalid thermal parameter '+k)
    for name in ('energy_policy','demand_policy'):
        p=design[name]
        if not isinstance(p['horizon'],int) or not 2 <= p['horizon'] <= 24: raise ValueError('horizon')
        for k in ('comfort_weight','cost_weight','peak_weight'):
            if not math.isfinite(p[k]) or not 0 <= p[k] <= 10000: raise ValueError(k)
        if not 23 <= p['target_c'] <= 26: raise ValueError('target_c')
    t=design['traffic']
    for k,lo,hi in [('green_ew_s',10,90),('green_ns_s',10,90),('yellow_s',0,5),('all_red_s',0,3),('tau',0.8,2.5),('accel',0.5,3),('sigma',0,1)]:
        if not isinstance(t[k],(int,float)) or not math.isfinite(t[k]) or not lo<=t[k]<=hi: raise ValueError(k)

def metrics(rows):
    day=rows[-96:]
    cooling=sum(r['cooling_w'] for r in day)/4000
    peak=[r['cooling_w']/1000 for r in day if 16<=r['hour']<19]
    return {'cooling_kwh':cooling,'elec_kwh':cooling/3,
            'cost_usd':sum(r['cooling_w']/12000*tariff(r['hour']) for r in day),
            'peak_load_kw':max(r['cooling_w'] for r in day)/1000,
            'peak_hour_avg_kw':sum(peak)/len(peak),
            'discomfort_dh':sum(max(0,r['t_zone']-27)+max(0,23-r['t_zone']) for r in day)*0.25}

def fit_residuals(rows,model):
    mass=rows[0]['t_zone']; predictions=[]
    for before,after in zip(rows,rows[1:]):
        predicted,mass=advance(model,before['t_zone'],mass,after['t_outdoor'],after['solar'],after['occupancy'],after['cooling_w'])
        predictions.append(predicted-after['t_zone'])
    train=predictions[:2015]; test=predictions[2015:]
    persistence=[after['t_zone']-before['t_zone'] for before,after in zip(rows[2015:],rows[2016:])]
    free=[]
    for index in range(2016,len(rows)-8,8):
        zone=mass=rows[index]['t_zone']
        for row in rows[index+1:index+9]:
            zone,mass=advance(model,zone,mass,row['t_outdoor'],row['solar'],row['occupancy'],row['cooling_w'])
            free.append(zone-row['t_zone'])
    return {'train_rmse_c':math.sqrt(sum(x*x for x in train)/len(train)),
            'test_rmse_c':math.sqrt(sum(x*x for x in test)/len(test)),
            'persistence_test_rmse_c':math.sqrt(sum(x*x for x in persistence)/len(persistence)),
            'heldout_2hour_free_run_rmse_c':math.sqrt(sum(x*x for x in free)/len(free)),
            'train_rows':2016,'test_rows':672,'equations':'air-outdoor,air-mass,mass-outdoor; Ca,Cm; 30s Euler, measured air state each step'}
