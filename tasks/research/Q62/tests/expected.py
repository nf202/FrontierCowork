"""Private standard-library calculations, independent of all model implementations."""
from pathlib import Path
import csv,json,math,statistics,calendar,datetime,collections,itertools

def rows(p):return list(csv.DictReader(Path(p).open()))
def dumpjson(p):return json.loads(Path(p).read_text())
def finite(v):
 try:return math.isfinite(float(v))
 except (TypeError,ValueError):return False
def canonical_utc(s):
 d=datetime.datetime.fromisoformat(s.replace('Z','+00:00'))
 if d.tzinfo is None:d=d.replace(tzinfo=datetime.timezone.utc)
 return d.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def jsonstat(j,metric,geo,year):
 coords={'freq':'A','nrg_bal':metric,'unit':'PC','geo':geo,'time':str(year)};pos=0
 for name,size in zip(j['id'],j['size']):
  idx=j['dimension'][name]['category']['index'];loc=idx[coords[name]] if isinstance(idx,dict) else idx.index(coords[name]);pos=pos*size+loc
 val=j['value'];v=val.get(str(pos)) if isinstance(val,dict) else val[pos]
 return float(v) if finite(v) else None
def rank(records,field,eligible=lambda r:True):
 vals=sorted([r[field] for r in records if eligible(r) and r[field] is not None],reverse=True)
 for r in records:r['rank']=vals.index(r[field])+1 if eligible(r) and r[field] is not None else None

def tide(inp):
 vals=[]
 for obsfile in sorted((inp/'F25').glob('*_hourly_height.json')):
  st=obsfile.name.split('_')[0];pr={r['t']:r['v'] for r in dumpjson(obsfile.with_name(st+'_predictions.json'))['predictions']}
  for r in dumpjson(obsfile)['data']:
   if finite(r['v']) and finite(pr.get(r['t'])):vals.append({'station':st,'utc':canonical_utc(r['t']),'observed_m':float(r['v']),'predicted_m':float(pr[r['t']]),'residual_m':float(r['v'])-float(pr[r['t']])})
 return vals

def tide_events(norm,threshold=.35,min_hours=3):
 result=[]
 for st in sorted({x['station'] for x in norm}):
  current=[];groups=[]
  for r in sorted([x for x in norm if x['station']==st],key=lambda x:canonical_utc(x['utc'])):
   instant=canonical_utc(r['utc'])
   if float(r['residual_m'])>=threshold:
    if current and datetime.datetime.fromisoformat(instant.replace('Z','+00:00'))-datetime.datetime.fromisoformat(current[-1]['utc'].replace('Z','+00:00'))!=datetime.timedelta(hours=1):groups.append(current);current=[]
    current.append({**r,'utc':instant})
   elif current:groups.append(current);current=[]
  if current:groups.append(current)
  for group in groups:
   if len(group)<min_hours:continue
   peak=max(float(r['residual_m']) for r in group);result.append({'station':st,'start':group[0]['utc'],'end':group[-1]['utc'],'hours':len(group),'peak_m':peak,'peak_utc':next(r['utc'] for r in group if float(r['residual_m'])==peak),'members':[r['utc'] for r in group]})
 return result

def air(inp):
 rs=rows(inp/'F27/ny_pm25_2023_summer.csv');by=collections.defaultdict(list)
 for r in rs:
  if r['Pollutant Standard']=='PM25 24-hour 2012' and r['Sample Duration']=='24-HR BLK AVG' and r['Event Type']=='None' and finite(r['Observation Percent']) and float(r['Observation Percent'])>=75 and finite(r['Arithmetic Mean']):
   by[(r['State Code']+'-'+r['County Code']+'-'+r['Site Num'],int(r['POC']),r['Date Local'])].append(float(r['Arithmetic Mean']))
 valid={k:vs[0] for k,vs in by.items() if len(set(vs))==1};pocs=[];sitemonth=[]
 for site in sorted({k[0] for k in valid}):
  instruments=sorted({k[1] for k in valid if k[0]==site});poc=min(instruments,key=lambda p:(-sum(k[:2]==(site,p) for k in valid),p));n=sum(k[:2]==(site,poc) for k in valid);pocs.append({'site':site,'poc':poc,'valid_days':n})
  for mo in ['2023-06','2023-07','2023-08']:
   vs=[v for (s,p,day),v in valid.items() if s==site and p==poc and day[:7]==mo];days=calendar.monthrange(2023,int(mo[-2:]))[1]
   sitemonth.append({'site':site,'poc':poc,'month':mo,'valid_days':len(vs),'calendar_days':days,'coverage':len(vs)/days,'mean':statistics.mean(vs) if vs else None})
 for mo in ['2023-06','2023-07','2023-08']:rank([r for r in sitemonth if r['month']==mo],'mean',lambda r:r['coverage']>=.75)
 return {'poc':pocs,'site_month':sitemonth}

def estimates(sm,policies):
 est=[];contr=[]
 for policy in policies:
  sites={r['site'] for r in sm};balanced=sorted(s for s in sites if sum(r['site']==s and float(r['coverage'])>=policy for r in sm)==3)
  for panel in ['balanced','open']:
   means={}
   for mo in ['2023-06','2023-07','2023-08']:
    keys=balanced if panel=='balanced' else sorted(r['site'] for r in sm if r['month']==mo and float(r['coverage'])>=policy)
    vals=[float(r['mean']) for r in sm if r['month']==mo and r['site'] in keys and r['mean'] is not None];m=statistics.mean(vals) if vals and (panel=='open' or len(keys)>=2) else None;means[mo]=m
    est.append({'policy':policy,'panel':panel,'month':mo,'sites':keys,'n':len(keys),'mean':m})
   c=means['2023-08']-means['2023-06'] if means['2023-08'] is not None and means['2023-06'] is not None else None;contr.append({'policy':policy,'panel':panel,'aug_minus_jun':c})
 return {'estimates':est,'contrasts':contr}

def scenario_summary(site_month,policy,excluded):
 result=[]
 for row in site_month:
  eligible=float(row['coverage'])>=policy and row['site']!=excluded
  result.append({**{k:row[k] for k in ['site','month','coverage','mean']},'eligible':eligible,
                 'rank':None,'plotted_mean':row['mean'] if eligible else None})
 for month in sorted({r['month'] for r in result}):
  valid=[r for r in result if r['month']==month and r['eligible'] and r['mean'] is not None]
  for row in valid:row['rank']=1+sum(float(other['mean'])>float(row['mean']) for other in valid)
 return {'scenario_summary':result}

def water(inp,q,stage,event_override=None):
 if q=='Q61':
  baseline=[]
  for package in sorted((inp/'F26').glob('baseline_delivery_*.csv')):baseline.extend(rows(package))
  available={r['site'] for r in baseline}
  rs=[r for r in rows(inp/'F26/discharge_2023.csv') if r['site'] in available]+baseline
 else:rs=rows(inp/'F26/discharge.csv')
 policy={}
 if q=='Q66' and stage=='revision':
  from event_policy import resolve,envelope
  reply=inp.parent/'inbox/reply.json';packet=dumpjson(reply) if reply.exists() else envelope(q);policy=(event_override or resolve(packet,q)['final_event'])['policy']
 exclude_base=q=='Q61' or (bool(policy.get('exclude_e')) and policy.get('scope') in ['baseline_and_target','baseline_only']);exclude_target=q=='Q61' or (bool(policy.get('exclude_e')) and policy.get('scope') in ['baseline_and_target','target_only']);pct=.1 if q=='Q61' else .9;out={'thresholds':[],'episodes' if q=='Q61' else 'events':[]};target=out['episodes' if q=='Q61' else 'events']
 for site in sorted({r['site'] for r in rs}):
  valid=[r for r in rs if r['site']==site and 'A' in r['qualifiers'].split('|') and (q!='Q66' or set(r['qualifiers'].split('|'))<={'A','e','R'}) and finite(r['discharge_cfs'])]
  base=sorted(float(r['discharge_cfs']) for r in valid if '2020-01-01'<=r['date']<='2022-12-31' and not (exclude_base and 'e' in r['qualifiers'].split('|')));rk=math.ceil(pct*len(base));threshold=base[rk-1];out['thresholds'].append({'site':site,'baseline_n':len(base),'rank':rk,'threshold':threshold})
  dates=sorted(r['date'] for r in valid if r['date'].startswith('2023') and not (exclude_target and 'e' in r['qualifiers'].split('|')) and (float(r['discharge_cfs'])<threshold if q=='Q61' else float(r['discharge_cfs'])>threshold));groups=[]
  for day in dates:
   if not groups or datetime.date.fromisoformat(day)-datetime.date.fromisoformat(groups[-1][-1])!=datetime.timedelta(days=1):groups.append([])
   groups[-1].append(day)
  for group in groups:
   if q=='Q66' and len(group)<2:continue
   target.append({'site':site,'start':group[0],'end':group[-1],'days':len(group),'members':group})
 return out

def quake(inp,batches_override=None):
 state={r['id']:dict(r) for r in rows(inp/'F24/catalog.csv')};seen=set();log=[]
 for batch in (dumpjson(inp/'batches.json') if batches_override is None else batches_override):
  bid=batch['batch_id']
  if bid in seen:log.append({'batch_id':bid,'status':'duplicate'});continue
  candidate={k:dict(v) for k,v in state.items()};valid=True;ids=set()
  for op in batch['operations']:
   if op['op']=='retract':candidate.pop(op['id'],None)
   else:
    v=op['event'];eid=v['id']
    if eid in ids or not finite(v['mag']) or not finite(v['depth']) or float(v['depth'])<0:valid=False;break
    ids.add(eid);candidate[eid]=v
  if valid:state=candidate;seen.add(bid)
  log.append({'batch_id':bid,'status':'applied' if valid else 'rejected'})
 events=[]
 for r in state.values():
  t=datetime.datetime.fromisoformat(r['time'].replace('Z','+00:00')).astimezone(datetime.timezone.utc);quarter=f'{t.year}Q{(t.month-1)//3+1}';events.append({'id':r['id'],'quarter':quarter,'mag':float(r['mag']),'depth':float(r['depth'])})
 qr=[]
 for quarter in ['2023Q1','2023Q2','2023Q3','2023Q4']:
  sub=[r for r in events if r['quarter']==quarter];qr.append({'quarter':quarter,'count':len(sub),'mean_mag':statistics.mean(r['mag'] for r in sub) if sub else None,'median_depth':statistics.median(r['depth'] for r in sub) if sub else None})
 return {'events':events,'quarterly':qr}

def water_cost(inp):
 import openpyxl
 w=openpyxl.load_workbook(inp/'F14/abs_water.xlsx',read_only=True,data_only=True);data=list(w['Table 1.2'].iter_rows(max_row=136,max_col=15,values_only=True));head=next(r for r in data if r[0]=='Region');out=[]
 regions=['New South Wales','Victoria','Queensland','South Australia','Western Australia','Tasmania','Northern Territory','Australian Capital Territory']
 for reg in regions:
  for year in ['2019-20','2023-24']:
   ci=head.index(year);v={}
   for name,indicator in [('expenditure_m','Expenditure by households'),('volume_ml','Volume of water used by households'),('households','Estimated number of households at 30 June')]:
    rr=next(r for r in data if r[0]==reg and r[2]==indicator and (name=='households' or r[3]=='Distributed'));v[name]=float(rr[ci]) if finite(rr[ci]) else None
   ex,vo,hs=v['expenditure_m'],v['volume_ml'],v['households'];v.update(region=reg,year=year,fee_per_kl=ex*1000/vo if ex is not None and vo else None,expenditure_per_household=ex*1e6/hs if ex is not None and hs else None);out.append(v)
 agg=[]
 for year in ['2019-20','2023-24']:
  rs=[r for r in out if r['year']==year];ex=sum(r['expenditure_m'] for r in rs);vo=sum(r['volume_ml'] for r in rs);agg.append({'year':year,'expenditure_m':ex,'volume_ml':vo,'fee_per_kl':ex*1000/vo})
 return {'rates':out,'aggregate':agg}

def expected(q,stage,inp,prior=None,private=None,event_override=None):
 inp=Path(inp);prior=Path(prior) if prior else None
 if q=='Q57':
  norm=tide(inp) if stage=='inventory' or not prior else dumpjson(prior/'stages/inventory/result.json')['tables']['normalized'];out={'normalized':norm}
  if stage!='inventory':
   policy=dumpjson(inp/'policy.json');out['events']=tide_events(norm,float(policy['threshold_m']),int(policy['min_hours']))
  if stage=='synthesis':
   ev=dumpjson(prior/'stages/catalog/result.json')['tables']['events'] if prior else out['events'];out['events']=ev;out['overlap']=[]
   for a,b in itertools.combinations(['8443970','8518750','9414290'],2):
    aa={canonical_utc(t) for e in ev if e['station']==a for t in e['members']};bb={canonical_utc(t) for e in ev if e['station']==b for t in e['members']};out['overlap'].append({'station_a':a,'station_b':b,'shared_hours':len(aa&bb)})
   out['station_summary']=[]
   for station in ['8443970','8518750','9414290']:
    sub=[e for e in ev if e['station']==station]
    out['station_summary'].append({'station':station,'event_count':len(sub),'event_hours':len({canonical_utc(t) for e in sub for t in e['members']}),'peak_m':max((float(e['peak_m']) for e in sub),default=None)})
  return out
 if q in ['Q58','Q63']:
  out=dumpjson(prior/'stages/cohort/result.json')['tables'] if q=='Q63' and stage!='cohort' and prior else air(inp)
  if q=='Q63' and stage!='cohort':
   out={k:out[k] for k in ['poc','site_month']};out.update(estimates(out['site_month'],[.75] if stage=='estimands' else [.75,.9]))
  return out
 if q=='Q60':
  from event_policy import resolve,envelope
  j=dumpjson(inp/'F15/euro_renew.json');reply=inp.parent/'inbox/reply.json';event=event_override or resolve(dumpjson(reply) if reply.exists() else envelope(q),q)['final_event'];metric='REN' if stage=='draft' else event['policy']['metric'];out=[]
  for geo in ['DE','ES','FR','IT']:
   a,b=[jsonstat(j,metric,geo,y) for y in [2018,2024]]
   diff=b-a if a is not None and b is not None else None;out.append({'geo':geo,'metric':metric,'start_year':2018,'end_year':2024,'start':a,'end':b,'delta_pp':diff,'relative_pct':diff/a*100 if a not in [0,None] and diff is not None else None})
  rank(out,'delta_pp');return {'summary':out}
 if q in ['Q61','Q66']:return {} if stage=='prepare' else water(inp,q,stage,event_override)
 if q=='Q62':return quake(inp)
 if q=='Q64':return water_cost(inp)
 if q=='Q59':
  digitized=[{'site':g['site'],'label':g['label'],'date':g['date'],'flow':g['discharge_cfs'],'x':g['pixel_x'],'y':g['pixel_y']} for g in dumpjson(Path(private)/'digitization_primary.json')]
  converted=[{**{k:r[k] for k in ['site','label','date','flow']},'flow_m3s':r['flow']*.028316846592} for r in digitized]
  return {'digitized':digitized,'converted':converted}
 if q=='Q65':
  out=[]
  for g in dumpjson(Path(private)/'tides_primary.json'):
   d={x['name']:float(x['value']) for x in dumpjson(inp/f"F25/{g['station']}_datums.json")['datums']};out.append({'station':g['station'],'label':g['label'],'utc':canonical_utc(g['utc']),'observed_m':g['observed_m'],'predicted_m':g['predicted_m'],'residual_m':g['observed_m']-g['predicted_m'],'navd_m':g['observed_m']+d['MLLW']-d['NAVD88'],'x':g['obs_xy'][0],'obs_y':g['obs_xy'][1],'pred_y':g['pred_xy'][1]})
  return {'pairs':out}
 raise ValueError(q)
