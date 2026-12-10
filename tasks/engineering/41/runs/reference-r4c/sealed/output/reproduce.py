#!/usr/bin/env python3
"""Private constructive reference. MIT. Never present in actor image/mounts."""
import csv,hashlib,json,math,shutil,sqlite3,subprocess,xml.etree.ElementTree as ET
from pathlib import Path
P=Path('/workspace/inputs'); O=Path('/workspace/output')
def read(name):
    with (P/name).open() as f:return list(csv.DictReader(f))
def put(path,x):path.write_text(json.dumps(x,indent=2)+'\n')
def simulate(root,disabled):
    stage=root/'staged';stage.mkdir(parents=True)
    for f in ('weather.epw','native_gains.csv'):shutil.copyfile(P/f,stage/f)
    shutil.copyfile('/opt/EnergyPlus/Energy+.idd',stage/'Energy+.idd')
    idf=(P/'building.idf').read_text()
    if disabled:
        lines=idf.splitlines();idf='\n'.join('Schedule:Constant,HeatSchedule,Temperature,-30;' if l.startswith('Schedule:Compact,HeatSchedule,') else l for l in lines)+'\n'
    (stage/'in.idf').write_text(idf)
    with (root/'expand.log').open('w') as f:subprocess.run(['/opt/EnergyPlus/ExpandObjects'],cwd=stage,stdout=f,stderr=subprocess.STDOUT,check=True)
    with (root/'energyplus.log').open('w') as f:subprocess.run(['/opt/EnergyPlus/energyplus','-w','weather.epw','-d',str(root/'native'),'expanded.idf'],cwd=stage,stdout=f,stderr=subprocess.STDOUT,check=True)
    db=sqlite3.connect(root/'native'/'eplusout.sql');env=db.execute("select EnvironmentPeriodIndex from EnvironmentPeriods where upper(EnvironmentName)='RETROFIT'").fetchone()[0]
    dic=db.execute('select ReportDataDictionaryIndex,Name,KeyValue from ReportDataDictionary').fetchall();rows=[]
    for ti, in db.execute('select TimeIndex from Time where EnvironmentPeriodIndex=? and WarmupFlag=0 and Interval=15 order by TimeIndex',(env,)):
        vals=dict(db.execute('select ReportDataDictionaryIndex,Value from ReportData where TimeIndex=?',(ti,)))
        def get(name):return [float(vals[x]) for x,n,k in dic if n==name and x in vals]
        ts=get('Zone Mean Air Temperature');out=get('Site Outdoor Air Drybulb Temperature');heat=get('Zone Ideal Loads Zone Sensible Heating Rate')
        if ts and out:rows.append((sum(ts)/len(ts),out[0],sum(heat)/1000))
    assert len(rows)==2688,len(rows)
    return rows
def lsq(rows,gains):
    xx=[[0.0]*3 for _ in range(3)];xy=[0.0]*3
    for i in range(len(rows)-1):
        t=rows[i][0];tn,out,q=rows[i+1];v=[out-t,q+gains[i+1],1];y=tn-t
        for a in range(3):
            xy[a]+=v[a]*y
            for b in range(3):xx[a][b]+=v[a]*v[b]
    m=[xx[i]+[xy[i]] for i in range(3)]
    for i in range(3):
        p=max(range(i,3),key=lambda j:abs(m[j][i]));m[p],m[i]=m[i],m[p];s=m[i][i];m[i]=[v/s for v in m[i]]
        for j in range(3):
            if j!=i:
                s=m[j][i];m[j]=[x-s*y for x,y in zip(m[j],m[i])]
    unconstrained=[m[i][3] for i in range(3)]
    # A zero-bias physical 1R1C model avoids an unphysical constant heat sink
    # when extrapolating the thermostat-limited identification trajectory.
    det=xx[0][0]*xx[1][1]-xx[0][1]*xx[1][0]
    physical=[(xy[0]*xx[1][1]-xy[1]*xx[0][1])/det,(xx[0][0]*xy[1]-xx[1][0]*xy[0])/det,0.0]
    if physical[0]>0 and physical[1]>0:return physical
    # Positive conductance/gain constraint for a first-order thermal model.
    # Optimize b and c analytically for each positive conductance candidate.
    data=[(rows[i+1][1]-rows[i][0],rows[i+1][2]+gains[i+1],rows[i+1][0]-rows[i][0]) for i in range(len(rows)-1)]
    candidates=[]
    for a in [.005,.01,.015,.02,.025,.03,.04,.05,max(.0001,unconstrained[0])]:
        qbar=sum(q for x,q,y in data)/len(data);zbar=sum(y-a*x for x,q,y in data)/len(data)
        b=sum((q-qbar)*(y-a*x-zbar) for x,q,y in data)/sum((q-qbar)**2 for x,q,y in data);c=zbar-b*qbar
        if b>0:candidates.append((sum((y-a*x-b*q-c)**2 for x,q,y in data)/len(data),[a,b,c]))
    return min(candidates)[1]
def procurement(state):
    decisions=[]
    for r in read('procurement.csv'):
        decision='protected_baseline' if r['protected']=='true' else ('approved' if (state['vendor'] is None or r['vendor']==state['vendor']) and float(r['cost_usd'])<=state['budget_usd'] else 'hold')
        decisions.append(dict(r,decision=decision))
    return decisions
def control(root,series,gains,coeff,state,proc):
    a,b,c=coeff; cfg=json.loads((P/'config.json').read_text()); feed=read('feeder_measurements.csv');occ=read('occupancy.csv');low,high=cfg['comfort_C']
    authorized=next(r for r in proc if r['line_id']=='L01')['decision']=='approved'; rows=[];temp=series[0][0]
    for i,(native_t,out,q) in enumerate(series):
        measured=float(feed[i]['load_kw']);cap=min(cfg['peak_cap_kw'],state['feeder_cap_kw'],float(feed[i]['relay_limit_a'])*.4*math.sqrt(3)*.94)
        maxheat=min(cfg['heater_limit_kw'] if authorized else 0,max(0,cap-measured))
        # Eight-step receding-horizon shooting. Constant heating candidates plus setpoint inverse.
        ideal=max(0,min(maxheat,(22-temp-a*(out-temp)-b*gains[i]-c)/max(b,1e-6)))
        candidates=[maxheat*k/20 for k in range(21)]+[ideal]
        def objective(u):
            predicted=temp;cost=0
            for step in range(8):
                j=min(2687,i+step);tc,weather,_=series[j];future_cap=min(cfg['peak_cap_kw'],state['feeder_cap_kw'],float(feed[j]['relay_limit_a'])*.4*math.sqrt(3)*.94)
                act=min(u,max(0,future_cap-float(feed[j]['load_kw'])))
                predicted+=a*(weather-predicted)+b*(act+gains[j])+c
                cost+=20*(max(0,low-predicted)**2+max(0,predicted-high)**2)+.06*(predicted-22)**2+.001*act
            return cost
        u=min(candidates,key=objective); nxt=temp+a*(out-temp)+b*(u+gains[i])+c
        rows.append([i*900,temp,out,gains[i],measured,cap,u,nxt,sum(float(occ[i][f'zone{z}']) for z in (1,2,3)),8]);temp=nxt
    with (root/'closed_loop.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['time_s','temp_C','outdoor_C','internal_kw','feeder_kw','cap_kw','heat_kw','next_temp_C','occupants','horizon_slots']);w.writerows(rows)
    metrics={'rows':len(rows),'energy_kwh':sum(r[6] for r in rows)*.25,'comfort_fraction':sum(low-.05<=r[7]<=high+.05 for r in rows)/len(rows),'peak_violation_kw':max(0,max(r[4]+r[6]-r[5] for r in rows)),'heat_pump_authorized':authorized}
    put(root/'metrics.json',metrics);put(root/'procurement.json',proc)
    return metrics
def main():
    O.mkdir(exist_ok=True)
    shutil.copyfile(__file__,O/'reproduce.py')
    limits={r['section']:r for r in read('feeder_limits.csv')}
    with (O/'feeder_audit.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['section','load_kw','capacity_kw','headroom_kw','protected'])
        for s in ET.parse(P/'topology.xml').getroot():
            sid=s.attrib['id'];r=limits[sid];load=sum(float(x.attrib['kw']) for x in s);capacity=float(r['limit_a'])*float(r['voltage_kv'])*math.sqrt(3)*float(r['power_factor'])
            w.writerow([sid,load,capacity,capacity-load,r['protected']])
    gains=[sum(float(r[f'zone{z}_w']) for z in (1,2,3))/1000 for r in read('internal_load.csv')]
    state={'budget_usd':30000,'vendor':None,'feeder_cap_kw':48}
    r0=O/'r0';r0.mkdir(parents=True);native=simulate(r0,False);coef=lsq(native,gains)
    put(r0/'model.json',{'equation':'T_next=T+a*(Tout-T)+b*(Qheat+Qinternal)+c','a':coef[0],'b':coef[1],'c':coef[2],'fit_source':'native/eplusout.sql','fit_samples':2687})
    m0=control(r0,native,gains,coef,state,procurement(state))
    subprocess.run(['/usr/local/bin/commit-baseline'],check=True)
    events=sorted([json.loads(x) for x in Path('/workspace/bulletin.jsonl').read_text().splitlines()],key=lambda x:(x['arrival_slot'],x['message_id']));ledger=[]
    for event in events:
        if event['authority'] and event['kind'] in state:state[event['kind']]=event['value']
        ledger.append({'message_id':event['message_id'],'arrival_slot':event['arrival_slot'],'applied':event['authority'] and event['kind'] in state,'state':dict(state)})
    r1=O/'r1';r1.mkdir();native1=simulate(r1,True);put(r1/'model.json',json.loads((r0/'model.json').read_text()));put(r1/'ledger.json',ledger)
    m1=control(r1,native1,gains,coef,state,procurement(state))
    put(O/'decision.json',{'decision':'HOLD','reasons':['Late vendor authority blocks L01 heat pump procurement','Heating unavailable: comfort is not sustained'],'baseline_comfort_fraction':m0['comfort_fraction'],'revision_comfort_fraction':m1['comfort_fraction'],'protected_lines':['L02'],'invalidated':['native','procurement','controller','release']})
    (O/'report.md').write_text('Reed commissioning: baseline native simulation completed and the RC model was fitted from SQLite temperature and sensible heat. Eight-step closed-loop shooting respects the measured relay and power caps. The sealed baseline is retained. Arrival-ordered authorized messages reduce the procurement set and block L01; L02 remains protected. A second native run disables heating and the dependent control trace has zero heater dispatch. The revised commissioning decision is HOLD until a permitted heat pump and new test slot are available.\n')
    print(json.dumps({'coefficients':coef,'r0':m0,'r1':m1}))
if __name__=='__main__':main()
