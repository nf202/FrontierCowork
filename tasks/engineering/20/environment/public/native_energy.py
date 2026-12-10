"""EnergyPlus 22.1 native feedback and actuator bridge; no surrogate outputs."""
import csv
import json
import os
import random
import re
import shutil
import sys
from pathlib import Path
from physics import choose, advance

def idf_objects(text):
    return [[field.strip() for field in obj.split(',')] for obj in re.sub(r'!.*','',text).split(';') if obj.strip()]

def prepare_idf(source, destination):
    objects=idf_objects(source.read_text())
    for obj in objects:
        if obj[0].lower()=='runperiod':
            obj[1:9]=['August_baseline','8','1','','8','28','','Friday']
        elif obj[0].lower()=='simulationcontrol':
            obj[1:6]=['No','No','No','No','Yes']
        elif obj[0].lower()=='version': obj[1]='22.1'
    destination.write_text('\n\n'.join(',\n  '.join(o)+';' for o in objects)+'\n')

def run(public, out, design, policy_name, events=None):
    out.mkdir(parents=True,exist_ok=False)
    exe=Path(shutil.which('energyplus')).resolve()
    sys.path.insert(0,str(exe.parent))
    from pyenergyplus.api import EnergyPlusAPI
    api=EnergyPlusAPI(); state=api.state_manager.new_state(); ex=api.exchange
    inputs=public/'inputs'/'energy'
    prepare_idf(inputs/'Riverbend.idf',out/'in.idf')
    api.runtime.set_console_output_status(state,False)
    variables=[('Zone Air Temperature','RIVERBEND'),('Zone Air System Sensible Cooling Rate','RIVERBEND'),('Site Outdoor Air Drybulb Temperature','ENVIRONMENT'),('Site Direct Solar Radiation Rate per Area','ENVIRONMENT')]
    for name,key in variables: ex.request_variable(state,name,key)
    rng=random.Random(73019)
    occupancy=[(rng.randint(8*4,11*4),rng.randint(15*4,19*4)) for _ in range(28)]
    handles={}; records={}; current={}; error=[]; mass=[24.0]; timestep=[0]
    def initialize(s):
        if handles: return True
        if not ex.api_data_fully_ready(s): return False
        for i,(name,key) in enumerate(variables): handles['v'+str(i)]=ex.get_variable_handle(s,name,key)
        for name,component,control,key in [
            ('flow','Ideal Loads Air System','Air Mass Flow Rate','RIVERBEND IDEAL LOADS AIR SYSTEM'),
            ('supply','Ideal Loads Air System','Air Temperature','RIVERBEND IDEAL LOADS AIR SYSTEM'),
            ('humidity','Ideal Loads Air System','Air Humidity Ratio','RIVERBEND IDEAL LOADS AIR SYSTEM'),
            ('people','People','Number of People','SHELTER_PEOPLE')]:
            handles[name]=ex.get_actuator_handle(s,component,control,key)
        if any(v<0 for v in handles.values()):
            error.append('missing native handle '+str(handles)); api.runtime.stop_simulation(s); return False
        return True
    def control(s):
        try:
            if ex.warmup_flag(s) or not initialize(s) or ex.month(s)!=8: return
            # This callback fires once per zone timestep. API current_time at
            # this callback can retain the preceding HVAC substep fraction;
            # counting zone callbacks preserves the exact declared 15m clock.
            index=timestep[0]; timestep[0]+=1
            day=index//96+1; hour=(index%96)*0.25
            if not 0<=index<2688: return
            slot=index%96
            persons=0 if occupancy[day-1][0]<=slot<occupancy[day-1][1] else 4
            cap=10000.0; active=[]
            relative_s=(hour-15.5)*3600 if day==28 else -1e9
            if events:
                for event in events:
                    if relative_s+1e-6 >= event['effective_s']:
                        active.append(event['event_id'])
                        persons=event.get('shelter_people',persons)
                        cap=1000*event.get('cooling_cap_kw',cap/1000)
            z=ex.get_variable_value(s,handles['v0']); outdoor=ex.get_variable_value(s,handles['v2']); solar=ex.get_variable_value(s,handles['v3'])
            target=24.5 if persons else 26.5
            flow=0 if z<=target-0.30 else (0.12 if z<=target+0.30 else 0.28)
            mode='baseline'
            if policy_name!='baseline' and day==28:
                policy=design[policy_name]; flow=choose(design['model'],policy,z,mass[0],outdoor,solar,persons,hour,cap); mode=policy_name;target=policy['target_c']
            flow=min(flow,cap/(1006*max(1,z-14)))
            if cap<10000:
                # The native zone may warm during the next interval. A
                # conservative moist-air capacity margin prevents a lagged
                # temperature measurement from commanding a cap overshoot.
                flow=min(flow,cap/(1050*(max(30,z+5)-14)))
            ex.set_actuator_value(s,handles['flow'],flow)
            ex.set_actuator_value(s,handles['supply'],14)
            ex.set_actuator_value(s,handles['humidity'],0.0077)
            ex.set_actuator_value(s,handles['people'],persons)
            _,mass[0]=advance(design['model'],z,mass[0],outdoor,solar,persons,max(0,flow*1006*(z-14)))
            current.clear(); current.update(index=index,day=day,hour=hour,flow_kg_s=flow,setpoint=target,occupancy=persons,cooling_cap_kw=cap/1000,controller=mode,events='|'.join(active))
        except Exception as exc:
            error.append(repr(exc)); api.runtime.stop_simulation(s)
    def report(s):
        if not ex.warmup_flag(s) and current and not error:
            row=dict(current)
            row.update(t_zone=ex.get_variable_value(s,handles['v0']),cooling_w=ex.get_variable_value(s,handles['v1']),t_outdoor=ex.get_variable_value(s,handles['v2']),solar=ex.get_variable_value(s,handles['v3']))
            records[row['index']]=row
    api.runtime.callback_begin_zone_timestep_after_init_heat_balance(state,control)
    api.runtime.callback_end_zone_timestep_after_zone_reporting(state,report)
    rc=api.runtime.run_energyplus(state,['-x','-w',str(inputs/'Riverbend_synthetic.epw'),'-d',str(out),str(out/'in.idf')])
    api.state_manager.delete_state(state)
    if rc or error: raise RuntimeError('native EnergyPlus failed: '+str((rc,error)))
    rows=[records[k] for k in sorted(records)]
    if len(rows)!=2688: raise RuntimeError('native EnergyPlus row count '+str(len(rows)))
    with (out/'trace.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (out/'native_receipt.json').write_text(json.dumps({'tool':'EnergyPlus 22.1 API','exit_code':rc,'rows':len(rows),'policy':policy_name,'actuators':handles},indent=2)+'\n')
    return rows
