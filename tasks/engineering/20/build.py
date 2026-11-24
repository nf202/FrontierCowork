#!/usr/bin/env python3
"""Original Riverbend fixture generator. Data CC0-1.0; code MIT."""
import csv, datetime, hashlib, json, math, random, shutil
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parent
OLD=ROOT.parents[2]/'_repairs/group20_23_delivery_20261008/task23_delivery_20261008'
PUB=ROOT/'public'; PRIV=ROOT/'private'
def put(path, text):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
def js(path, value):put(path,json.dumps(value,indent=2,sort_keys=True)+'\n')
def main():
    PUB.mkdir(parents=True,exist_ok=True);PRIV.mkdir(exist_ok=True)
    copied=[]
    existing_reuse=json.loads((ROOT/'CODE_REUSE.json').read_text()) if (ROOT/'CODE_REUSE.json').exists() else []
    for sub,files in [('public',['launch.py','native_energy.py','native_traffic_v2.py','pending_reschedule.py','physics.py','reconstruction.py','runner.py']),('operator',['evaluate.py','grade_launch.py','validate_traffic.py','validate_traffic_v2.py','worker_guard.py','issue_event.py','fit_witness.py'])]:
        for name in files:
            src=OLD/sub/name; dest=(PUB if sub=='public' else PRIV)/name
            if dest.exists() or not src.exists():
                if not dest.is_file():raise FileNotFoundError('Packaged implementation missing: '+str(dest))
                copied.extend(r for r in existing_reuse if r['file']==str(dest.relative_to(ROOT)))
                continue
            code=src.read_text().replace("ROOT/'operator/incident.json'","ROOT/'private/incident.json'")
            for a,b in [('SFH.idf','Riverbend.idf'),('Denver_current_TMY.epw','Riverbend_synthetic.epw'),('LIVING_UNIT1','RIVERBEND'),('PEOPLE_UNIT1','SHELTER_PEOPLE'),('starter.net.xml','riverbend.net.xml'),('routes_broken.rou.xml','evacuation_requests.rou.xml'),('detectors_public.add.xml','screenlines.add.xml'),('counts_AM_peak.xml','screenline_observations.xml'),('_ALE_artifact_mapping','_native_artifact_mapping')]:code=code.replace(a,b)
            code=code.replace("m['vehicles']==2027","m['vehicles']==contract['traffic']['demand_count']")
            # New independently chosen operating specification; reuse equations,
            # not the upstream benchmark's controller/calendar/tariff instance.
            code=code.replace('July','August').replace('142857','73019').replace('16.5','15.5')
            code=code.replace("'7','1','','7','28'","'8','1','','8','28'").replace('ex.month(s)!=7','ex.month(s)!=8')
            code=code.replace('7*4,10*4','8*4,11*4').replace('16*4,20*4','15*4,19*4').replace('else 3\n','else 4\n')
            code=code.replace('target=24 if persons else 26','target=24.5 if persons else 26.5').replace('target-0.25','target-0.30').replace('target+0.25','target+0.30')
            code=code.replace('0.1 if z<=target+0.30 else 0.3','0.12 if z<=target+0.30 else 0.28').replace('FLOWS = (0.0, 0.1, 0.3)','FLOWS = (0.0, 0.12, 0.28)')
            code=code.replace('z-13','z-14').replace('z+5)-13','z+5)-14').replace("handles['supply'],13","handles['supply'],14")
            code=code.replace('17 <= h < 20','16 <= h < 19').replace('17<=r[\'hour\']<20','16<=r[\'hour\']<19').replace('17 <= hour < 20','16 <= hour < 19')
            code=code.replace('12 <= hour < 17','11 <= hour < 16').replace("12<=r['hour']<17","11<=r['hour']<16")
            code=code.replace('0.25 if','0.29 if').replace('0.12 if','0.14 if').replace('else 0.06','else 0.07')
            code=code.replace('0.14 if z<=target+0.30','0.12 if z<=target+0.30').replace('August28T16:30:00','August28T15:30:00')
            code=code.replace("'8','28','','Saturday'","'8','28','','Friday'")
            code=code.replace("'--seed','23'","'--seed','73'").replace("'seed':23","'seed':73").replace("['seed']!=23","['seed']!=73").replace("get('seed')==23","get('seed')==73")
            code=code.replace('baseline_data.csv','thermal_baseline.csv').replace("label+'_data.csv'","{'baseline':'thermal_baseline.csv','mpc_energy_saving':'cost_policy_trace.csv','mpc_demand_response':'peak_policy_trace.csv'}[label]")
            if name=='issue_event.py':code=code.replace('locally authored event values retained from20261008-r1; reconstruction lifecycle r2','Riverbend original event fixture 20261012; deterministic native reconstruction')
            put(dest,code);copied.append({'file':str(dest.relative_to(ROOT)),'source':str(src),'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'license':'MIT','origin':'Locally authored engineering infrastructure, reused with asset adapters; no upstream benchmark input data'})
    # Original 48 m2 insulated modular coordination room. Vertex order faces out.
    objects=[]
    def obj(*fields):objects.append(',\n  '.join(map(str,fields))+';')
    obj('Version','22.1');obj('SimulationControl','No','No','No','No','Yes')
    obj('Building','Riverbend coordination shelter',0,'Suburbs',0.04,0.4,'FullExterior',30,6)
    obj('Timestep',4);obj('GlobalGeometryRules','UpperLeftCorner','CounterClockWise','World')
    obj('Site:Location','Riverbend synthetic inland campus',36.7,-119.8,-8,110)
    obj('RunPeriod','August baseline',8,1,'',8,28,'','Friday','No','No','No','Yes','Yes')
    obj('HeatBalanceAlgorithm','ConductionTransferFunction')
    obj('SurfaceConvectionAlgorithm:Inside','TARP');obj('SurfaceConvectionAlgorithm:Outside','DOE-2')
    obj('Zone','RIVERBEND',0,0,0,0,1,1,3,144,48)
    obj('Material','Exterior board','MediumRough',0.015,0.19,620,1250,0.9,0.55,0.55)
    obj('Material','Mineral fibre','Rough',0.10,0.04,35,840,0.9,0.5,0.5)
    obj('Material','Inner gypsum','Smooth',0.020,0.16,800,1090,0.9,0.5,0.5)
    obj('Material','Slab','MediumRough',0.15,1.5,2200,900,0.9,0.6,0.6)
    obj('Construction','Panel','Exterior board','Mineral fibre','Inner gypsum')
    obj('Construction','Floor','Slab','Mineral fibre')
    obj('WindowMaterial:SimpleGlazingSystem','Double clear',2.2,0.42,0.65)
    obj('Construction','Glass','Double clear')
    walls={'South':[(8,0,3),(0,0,3),(0,0,0),(8,0,0)],'East':[(8,6,3),(8,0,3),(8,0,0),(8,6,0)],'North':[(0,6,3),(8,6,3),(8,6,0),(0,6,0)],'West':[(0,0,3),(0,6,3),(0,6,0),(0,0,0)]}
    for name,verts in walls.items():obj('BuildingSurface:Detailed',name,'Wall','Panel','RIVERBEND','','Outdoors','','SunExposed','WindExposed',0.5,4,*[v for p in verts for v in p])
    obj('BuildingSurface:Detailed','Roof','Roof','Panel','RIVERBEND','','Outdoors','','SunExposed','WindExposed',0,4,0,0,3,8,0,3,8,6,3,0,6,3)
    obj('BuildingSurface:Detailed','Floor slab','Floor','Floor','RIVERBEND','','Ground','','NoSun','NoWind',1,4,0,6,0,8,6,0,8,0,0,0,0,0)
    obj('FenestrationSurface:Detailed','South glazing','Window','Glass','South','',0.5,'',1,4,6.8,0,2.4,1.2,0,2.4,1.2,0,1.0,6.8,0,1.0)
    obj('ScheduleTypeLimits','Any Number');obj('Schedule:Constant','Always','Any Number',1)
    obj('Schedule:Constant','Activity','Any Number',115);obj('Schedule:Constant','Heat set','Any Number',20);obj('Schedule:Constant','Cool set','Any Number',24)
    obj('Schedule:Constant','Dual control','Any Number',4)
    obj('People','SHELTER_PEOPLE','RIVERBEND','Always','People',3,'','',0.3,'','Activity')
    obj('ElectricEquipment','Comms equipment','RIVERBEND','Always','EquipmentLevel',180,'','',0,0.2,0)
    obj('ZoneInfiltration:DesignFlowRate','Background leakage','RIVERBEND','Always','AirChanges/Hour','','','',0.25,1,0,0,0)
    obj('HVACTemplate:Thermostat','Shelter thermostat','Heat set',20,'Cool set',24)
    obj('HVACTemplate:Zone:IdealLoadsAirSystem','RIVERBEND','Shelter thermostat','Always',50,14,0.015,0.0077,'NoLimit','','','NoLimit','','','Always','Always','None',0.7,60,'None',30,'None',0,0,0,'','None','NoEconomizer','None',0.7,0.65)
    obj('Output:Variable','*','Zone Air Temperature','Timestep');obj('Output:Variable','*','Zone Air System Sensible Cooling Rate','Timestep')
    obj('Output:Variable','*','Site Outdoor Air Drybulb Temperature','Timestep');obj('Output:Variable','*','Site Direct Solar Radiation Rate per Area','Timestep')
    obj('Output:Diagnostics','DisplayExtraWarnings')
    put(PUB/'inputs/energy/Riverbend.idf','! Original geometry and material assembly, CC0-1.0\n'+'\n\n'.join(objects)+'\n')
    # Entire EPW synthesized from explicit weather equations, no station/TMY records.
    headers=['LOCATION,Riverbend,Synthetic,USA,CC0 analytic fixture,000000,36.7,-119.8,-8,110','DESIGN CONDITIONS,0','TYPICAL/EXTREME PERIODS,0','GROUND TEMPERATURES,0','HOLIDAYS/DAYLIGHT SAVINGS,No,0,0,0','COMMENTS 1,Original deterministic synthetic weather; not observations or TMY','COMMENTS 2,seed 12062026; analytic annual and diurnal cycles with five-day modulation','DATA PERIODS,1,1,Data,Wednesday,1/1,12/31']
    weather=[]
    for day in range(365):
        d=datetime.date(2025,1,1)+datetime.timedelta(days=day)
        for hour in range(1,25):
            h=hour-.5; season=math.cos(2*math.pi*(day-199)/365)
            temp=21+6*season+4.8*math.sin(2*math.pi*(h-9)/24)+1.0*math.sin(2*math.pi*day/5.7)
            sun=max(0,math.sin(math.pi*(h-5.5)/14));direct=690*sun*(.86+.12*math.cos(day*1.13)); diffuse=95*sun; global_=direct*sun+diffuse
            row=[2025,d.month,d.day,hour,60,'?9?9?9?9',round(temp,3),round(temp-10,3),53,100000,0,0,310,round(global_,2),round(direct,2),round(diffuse,2),round(global_*110),round(direct*100),round(diffuse*120),0,220,2.1,3,3,30,77777,9,999999999,15,0,0,99,.18,0,0]
            assert len(row)==35;weather.append(','.join(map(str,row)))
    put(PUB/'inputs/energy/Riverbend_synthetic.epw','\n'.join(headers+weather)+'\n')
    js(PUB/'inputs/energy/site_specification.json',{'site':'Riverbend coordination shelter','synthetic':True,'geometry_m':[8,6,3],'floor_area_m2':48,'weather_origin':'Analytic 8760-hour series generated by build.py; no real station data','thermal_timestep_s':900,'simulation_days':28,'calendar':'August 1-28','occupancy_seed':73019,'cooling_flows_kg_s':[0,.12,.28],'supply_c':14,'baseline_occupied_target_c':24.5,'unoccupied_target_c':26.5,'deadband_c':.6,'cop':3,'tariff_usd_kwh':{'16-19':.29,'11-16':.14,'other':.07}})
    nodes=ET.Element('nodes');edges=ET.Element('edges')
    for y in range(3):
        for x in range(4):ET.SubElement(nodes,'node',id=f'J{x}{y}',x=str(x*230),y=str(y*190),type='traffic_light' if x in (1,2) or y==1 else 'priority')
    for y in range(3):
        for x in range(4):
            for dx,dy in [(1,0),(0,1)]:
                if x+dx<4 and y+dy<3:
                    a=f'J{x}{y}';b=f'J{x+dx}{y+dy}'
                    for u,v in [(a,b),(b,a)]:ET.SubElement(edges,'edge',id=f'{u}_{v}',**{'from':u,'to':v},numLanes='1',speed='12.5',priority='3' if y==1 and dy==0 else '2')
    (PUB/'inputs/traffic').mkdir(parents=True,exist_ok=True)
    ET.ElementTree(nodes).write(PUB/'inputs/traffic/riverbend.nod.xml');ET.ElementTree(edges).write(PUB/'inputs/traffic/riverbend.edg.xml')
    rng=random.Random(12062026)
    ods=[('J01_J11','J21_J31'),('J31_J21','J11_J01'),('J00_J10','J20_J30'),('J30_J20','J10_J00'),('J02_J12','J22_J32'),('J32_J22','J12_J02'),('J10_J11','J11_J12'),('J22_J21','J21_J20')]
    requests=[]
    for i in range(1800):
        a,b=ods[rng.randrange(len(ods))];dep=round(rng.uniform(0,4300),2)
        requests.append((dep,f'evac-{i:04}',a,b,'hgv' if i%17==0 else 'passenger'))
    for i in range(60):requests.append((1850+i*32,f'clinic-{i:03}','J11_J21','J21_J31','passenger'))
    routes=ET.Element('routes')
    for dep,vid,a,b,kind in sorted(requests):
        v=ET.SubElement(routes,'vehicle',id=vid,type=kind,depart=str(dep));ET.SubElement(v,'route',edges=f'{a} {b}')
    ET.ElementTree(routes).write(PUB/'inputs/traffic/evacuation_requests.rou.xml')
    detectors=ET.Element('additional')
    for i,edge in enumerate(['J01_J11','J31_J21','J00_J10','J30_J20','J02_J12','J32_J22','J10_J11','J22_J21']):ET.SubElement(detectors,'inductionLoop',id=f'screen-{i}',lane=edge+'_0',pos='80',freq='900',file='screenlines.xml')
    ET.ElementTree(detectors).write(PUB/'inputs/traffic/screenlines.add.xml')
    obs=ET.Element('observations')
    for det in detectors:
        origin=det.get('lane')[:-2]
        for start in range(0,3600,900):
            count=sum(a==origin and start<=dep+10<start+900 for dep,vid,a,b,t in requests)
            ET.SubElement(obs,'observation',detector_id=det.get('id'),begin=str(start),end=str(start+900),vehicles_mean=str(count))
    ET.ElementTree(obs).write(PUB/'inputs/traffic/screenline_observations.xml')
    required=['design.json','engineering_report.md']
    required+=['output/'+n for n in ['summary.json','replay.json','checkpoint.json','baseline_design.json','model_fit.json','thermal_baseline.csv','cost_policy_trace.csv','peak_policy_trace.csv','mpc_actions_energy_saving.csv','mpc_actions_demand_response.csv','rc_log_energy_saving.json','rc_log_demand_response.json','metrics_comparison.csv','results_summary.json','incident_suffix.csv']]
    for branch in ['baseline_energy','energy_policy','demand_policy','incident_energy']:
        required+=['output/'+branch+'/'+n for n in ['trace.csv','eplusout.eso','eplusout.err','native_receipt.json']]
        required+=['output/'+branch+'.worker_receipt.json']
    for branch in ['baseline_traffic','checkpoint_control','incident_traffic']:
        required+=['output/'+branch+'/'+n for n in ['trace.csv','tripinfo.xml','detectors.xml','state1800.xml','tls1800.json','vehicle_states.xml.gz','final_state.xml','demand_accounting.json','demand_manifest.json','state_receipt.json','reconstruction_commitment.json']]
        required+=['output/'+branch+'.worker_receipt.json']
        if branch!='baseline_traffic':required+=['output/'+branch+'/'+n for n in ['prefix_verified_at1800.json','suffix.csv']]
    required+=['output/incident_traffic/'+n for n in ['event_before.xml','event_after.xml','event_actions.json','closure_actions.json','reroute_attempts.jsonl']]
    contract={'schema':'riverbend-response.contract/v1','version':'20261012-original-data-r1','thermal':{'rows':2688,'train_rows':2016,'dt_s':900,'fit_rmse_c_max':1.5,'fit_persistence_ratio_max':.9,'distinct_action_intervals_min':2,'policy_cost_ratio_max':.999,'demand_peak_ratio_max':.999,'policy_comfort_dh_max':12,'comfort_band_c':[23,27]},'traffic':{'seed':73,'duration_s':5400,'checkpoint_s':1800,'observed_window_s':3600,'demand_count':len(requests),'detector_geh_max':5,'detector_geh_fraction_min':.7,'collision_max':0,'teleport_max':0,'completed_fraction_min':.98,'mean_time_loss_s_max':250,'accepted_yellow_s':[3,5],'accepted_all_red_s':[1,3]},'submission':{'required':required,'design_only_is_sufficient':False}}
    contract['observation_origin']='Original synthetic screenline counts from requested vehicles and a ten-second approach transit assumption; independent of candidate signal or vType parameters.'
    js(PUB/'contract.json',contract)
    starter={'schema':'riverbend-response.design/v1','model':{'R_ao':.01,'R_am':.01,'R_mo':.02,'C_a':1e6,'C_m':1e7,'solar_area':5,'people_gain':120},'energy_policy':{'horizon':8,'comfort_weight':0,'cost_weight':0,'peak_weight':0,'target_c':24},'demand_policy':{'horizon':8,'comfort_weight':0,'cost_weight':0,'peak_weight':0,'target_c':24},'traffic':{'green_ew_s':22,'green_ns_s':22,'yellow_s':0,'all_red_s':0,'tau':1,'accel':2.6,'sigma':.5},'incident':{'acknowledged_events':[],'apply_events':False,'decision':'PUBLISH'}}
    js(PUB/'starter/design.json',starter);put(PUB/'starter/engineering_report.md','Unsolved starter. Replace with native calibration and operational decision evidence.\n')
    js(PRIV/'incident.json',{'schema':'riverbend-response.incident/v1','origin':'Original Riverbend incident values, CC0-1.0','clock_origin':'August28T15:30:00','events':[{'event_id':'bridge-inspection','predecessor':'aligned_checkpoint','effective_s':1800,'road_edge':'J11_J21','status':'closed'},{'event_id':'clinic-relocation','predecessor':'bridge-inspection','effective_s':2700,'shelter_people':8},{'event_id':'feeder-derating','predecessor':'clinic-relocation','effective_s':3600,'cooling_cap_kw':1.9}]})
    js(ROOT/'CODE_REUSE.json',copied)

if __name__=='__main__':main()
