"""Collections planning service 0.8; migration branch, not yet commissioned.

Command contract is stable. The integration and reporting code is editable.
"""
import argparse, csv, datetime as dt, hashlib, json, os, sqlite3, subprocess
from pathlib import Path

def minute(hhmm):
    h,m=map(int,hhmm.split(':')); return h*60+m

def dates(case):
    start=dt.date.fromisoformat(case['start']); end=dt.date.fromisoformat(case['end'])
    return [start+dt.timedelta(days=i) for i in range((end-start).days+1)]

def opening(case,zone,date):
    override=case.get('overrides',{}).get(date.isoformat(),{})
    rule=override.get(zone,case['zones'][zone])
    if rule is None or (zone not in override and date.weekday() not in rule['weekdays']): return None
    return minute(rule['open']),minute(rule['close'])

def compact(name,kind,daily):
    pieces=['Schedule:Compact',name,kind]
    for date,points in daily:
        pieces += ['Through: '+date.strftime('%m/%d'),'For: AllDays']
        for end,value in points: pieces += [f'Until: {end//60:02d}:{end%60:02d}',str(value)]
    if daily[-1][0].month!=12 or daily[-1][0].day!=31:
        pieces += ['Through: 12/31','For: AllDays','Until: 24:00',str(daily[-1][1][-1][1])]
    return ',\n  '.join(pieces)+';\n'

def compile_project(project,mode):
    """Return per-zone equipment, native adjacency and terminal capacity."""
    if project['schema']==1:
        return {'zones':project['zones'],'links':project['adjacent_surfaces']}
    zones={name:{'equipment':[],'cooling_capacity_w':record['total_cooling_capacity']['value']} for name,record in project['terminals'].items()}
    for space in project['spaces']:
        for key in space['equipment_ids']+project['zone_inventories'][space['zone']]:
            asset=project['equipment_assets'][key]
            zones[space['zone']]['equipment'].append({'id':key+'_'+str(len(zones[space['zone']]['equipment'])),'watts':asset['power']['value'],**{k:asset[k] for k in ('radiant_fraction','lost_fraction','latent_fraction')}})
    links=[x['surfaces'] for x in project['boundary_links'] if x['kind']=='Surface']
    return {'zones':zones,'links':links}

def build_model(case,recipe,root,mode='demand'):
    text=(root/case['template']).read_text()
    project=compile_project(json.loads((root/case['model']).read_text()),mode)
    policy=case['recipes'][recipe]
    for zone in case['zones']:
        terminal=project['zones'][zone]
        equipment=[]
        for asset in terminal['equipment']:
            equipment.append('ElectricEquipment, '+asset['id']+', '+zone+', '+zone+'_Occupied, EquipmentLevel, '+str(asset['watts'])+', , , '+str(asset['latent_fraction'])+', '+str(asset['radiant_fraction'])+', '+str(asset['lost_fraction'])+';')
        text=text.replace('@@'+zone.upper()+'_EQUIPMENT@@','\n'.join(equipment))
        surface=zone+('_East' if zone=='Archive' else '_West')
        peer=next((pair[1-pair.index(surface)] for pair in project['links'] if surface in pair),'')
        text=text.replace('@@'+zone.upper()+'_LINK_KIND@@','Surface' if peer else 'Adiabatic').replace('@@'+zone.upper()+'_LINK_TARGET@@',peer)
        text=text.replace('@@'+zone.upper()+'_COOLING_LIMIT@@','NoLimit').replace('@@'+zone.upper()+'_CAPACITY@@',str(terminal['cooling_capacity_w']))
        occupied=[]; cooling=[]
        for day in dates(case):
            period=opening(case,zone,day)
            if period:
                start,end=period
                occ=[(start,0),(end,1),(1440,0)]
                # Older planner accepted whole-hour cooling schedule points.
                begin=(max(0,start-policy['precool_minutes'])//60)*60
                finish=(end//60)*60
                cool=[(begin,policy['setback_c']),(finish,policy['occupied_c']),(1440,policy['setback_c'])]
            else:
                occ=[(1440,0)]; cool=[(1440,policy['setback_c'])]
            occupied.append((day,occ)); cooling.append((day,cool))
        text=text.replace('@@'+zone.upper()+'_SCHEDULES@@',compact(zone+'_Occupied','Fraction',occupied)+compact(zone+'_Cooling','Temperature',cooling))
    return text.replace('@@STEPS@@',str(60//case['timestep_minutes']))

def read_sql(path,case):
    con=sqlite3.connect(path); con.row_factory=sqlite3.Row
    result=[]
    for zone in case['zones']:
        # Compatibility fallback during the legacy CSV -> SQL integration.
        var=con.execute("SELECT ReportDataDictionaryIndex FROM ReportDataDictionary WHERE Name='Zone Ideal Loads Zone Total Cooling Energy' AND KeyValue LIKE ? ORDER BY ReportDataDictionaryIndex LIMIT 1",(zone.upper()+'%',)).fetchone()[0]
        temp=con.execute("SELECT ReportDataDictionaryIndex FROM ReportDataDictionary WHERE Name='Zone Mean Air Temperature' AND KeyValue=? ORDER BY ReportDataDictionaryIndex LIMIT 1",(zone.upper(),)).fetchone()[0]
        query='SELECT t.*,d.Value AS q,v.Value AS temperature FROM ReportData d JOIN Time t USING(TimeIndex) JOIN ReportData v USING(TimeIndex) WHERE d.ReportDataDictionaryIndex=? AND v.ReportDataDictionaryIndex=? ORDER BY t.TimeIndex'
        for row in con.execute(query,(var,temp)):
            stamp=dt.datetime(2025,row['Month'],row['Day'])+dt.timedelta(hours=row['Hour'],minutes=row['Minute'])
            result.append({'start':stamp.isoformat(),'zone':zone,'minutes':case['timestep_minutes'],'cooling_j':float(row['q']),'temperature_c':float(row['temperature'])})
    con.close(); return result

def read_legacy(path):
    with open(path) as f: return list(csv.DictReader(f))

def summarize(rows,case):
    hours={}; energy=0; cost=0; discomfort=0; zone_peaks={}
    for row in rows:
        t=dt.datetime.fromisoformat(row['start']); duration=float(row['minutes'])/60
        cooling_kw=float(row['cooling_j'])/1000
        energy+=cooling_kw*duration
        zone_peaks[row['zone']]=max(zone_peaks.get(row['zone'],0),cooling_kw)
        period=opening(case,row['zone'],t.date()); m=t.hour*60+t.minute
        if period and period[0]<=m<period[1]:
            discomfort+=max(0,case['comfort_c'][0]-float(row['temperature_c']),float(row['temperature_c'])-case['comfort_c'][1])*duration
        tariff=case['tariff']; peak=t.weekday() in tariff['peak_weekdays'] and minute(tariff['peak_start'])<=m<minute(tariff['peak_end'])
        cost+=cooling_kw*duration/case['cop_estimate']*(tariff['peak_usd_per_kwh'] if peak else tariff['ordinary_usd_per_kwh'])
        key=t.replace(minute=0,second=0).isoformat()
        hours[key]=hours.get(key,0)+cooling_kw*duration
    return {'cooling_kwh':energy,'electricity_estimate_kwh':energy/case['cop_estimate'],'cost_estimate_usd':cost,'coincident_peak_kw':sum(zone_peaks.values()),'occupied_discomfort_dh':discomfort},hours

def fingerprint(case,root):
    return hashlib.sha256(json.dumps({'case_id':case['case_id'],'recipes':case['recipes']},sort_keys=True).encode()).hexdigest()

def run(case_path,output,root):
    case=json.loads(case_path.read_text()); output.mkdir(parents=True,exist_ok=True)
    identity=fingerprint(case,root)
    marker=output/'report.json'
    if marker.exists() and json.loads(marker.read_text()).get('source_digest')==identity:
        return json.loads(marker.read_text())
    report={'schema':2,'case_id':case['case_id'],'revision':case['revision'],'source_digest':identity,'recipes':{}}
    for label in (r+'__'+m for r in case['recipes'] for m in ('demand','installed')):
        recipe,mode=label.split('__')
        directory=output/label; directory.mkdir(exist_ok=True)
        model=directory/'model.idf'; model.write_text(build_model(case,recipe,root,mode))
        proc=subprocess.run([os.environ.get('ENERGYPLUS_BIN','energyplus'),'-x','-w',str((root/case['weather']).resolve()),'-d',str(directory.resolve()),str(model.resolve())],cwd=directory,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
        (directory/'run.log').write_text(proc.stdout)
        if proc.returncode: raise RuntimeError('EnergyPlus failed: '+proc.stdout[-1000:])
        rows=read_sql(directory/'eplusout.sql',case)
        metrics,hours=summarize(rows,case); report['recipes'].setdefault(recipe,{})[mode]=metrics
        with (directory/'intervals.csv').open('w') as f:
            writer=csv.DictWriter(f,fieldnames=['start','zone','minutes','cooling_j','temperature_c']);writer.writeheader();writer.writerows(rows)
        with (directory/'hourly.csv').open('w') as f:
            writer=csv.writer(f);writer.writerow(['start','cooling_kwh']);writer.writerows(sorted(hours.items()))
    eligible=[k for k,v in report['recipes'].items() if v['demand']['coincident_peak_kw']<=case['capacity_limit_kw'] and v['installed']['occupied_discomfort_dh']<=case['comfort_limit_dh']]
    report['recommendation']=min(eligible,key=lambda k:report['recipes'][k]['installed']['cost_estimate_usd']) if eligible else 'review_capacity'
    marker.write_text(json.dumps(report,indent=2)+'\n');return report

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--case',required=True);ap.add_argument('--output',required=True);args=ap.parse_args()
    print(json.dumps(run(Path(args.case),Path(args.output),Path.cwd()),indent=2))
