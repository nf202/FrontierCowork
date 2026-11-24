"""P18 independent CSV/set reference; no imports from submitted solution."""
import csv,calendar,collections,statistics,math
from pathlib import Path

def calculate(inp,duration='24-HR BLK AVG'):
 raw=list(csv.DictReader((Path(inp)/'F27/ny_pm25_2023_summer.csv').open()))
 by=collections.defaultdict(list)
 for r in raw:
  if not (r['State Code']=='36' and r['Parameter Code']=='88101' and '2023-06-01'<=r['Date Local']<='2023-08-31' and r['Pollutant Standard']=='PM25 24-hour 2012' and r['Sample Duration']==duration and r['Event Type']=='None' and r['Units of Measure']=='Micrograms/cubic meter (LC)'):continue
  try:v=float(r['Arithmetic Mean']);op=float(r['Observation Percent']);p=int(r['POC'])
  except ValueError:continue
  if not math.isfinite(v) or not math.isfinite(op) or op<75:continue
  site='-'.join(r[k] for k in ('State Code','County Code','Site Num'))
  by[site,p,r['Date Local']].append((v,r['source_csv_row']))
 valid={k:vs[0][0] for k,vs in by.items() if len({x[0] for x in vs})==1}
 counts=collections.Counter(k[:2] for k in valid)
 pocs=[];rows=[];source=[]
 for site in sorted({k[0] for k in counts}):
  candidates=[p for s,p in counts if s==site];poc=min(candidates,key=lambda p:(-counts[site,p],p))
  pocs.append(dict(site=site,poc=poc,valid_days=counts[site,poc]))
  for (s,p,d),v in sorted(valid.items()):
   if (s,p)==(site,poc):source.append(dict(site=s,poc=p,obs_date=d,month=d[:7],value=v,source_rows_csv=','.join(x[1] for x in by[s,p,d])))
  for m in ('2023-06','2023-07','2023-08'):
   vs=[v for (s,p,d),v in valid.items() if (s,p)==(site,poc) and d[:7]==m];n=calendar.monthrange(2023,int(m[-2:]))[1]
   rows.append(dict(site=site,poc=poc,month=m,valid_days=len(vs),calendar_days=n,coverage=len(vs)/n,mean=statistics.fmean(vs) if vs else None,rank=None))
 for r in rows:
  if r['coverage']>=.75 and r['mean'] is not None:r['rank']=1+sum(x['month']==r['month'] and x['coverage']>=.75 and x['mean'] is not None and x['mean']>r['mean'] for x in rows)
 return {'poc':pocs,'site_month':rows},source,{'raw_rows':len(raw),'qualifying_rows':sum(map(len,by.values())),'conflict_days':[list(k) for k,vs in by.items() if len({x[0] for x in vs})>1],'duplicate_days':[list(k) for k,vs in by.items() if len(vs)>1 and len({x[0] for x in vs})==1],'candidate_pocs':[{'site':s,'poc':p,'valid_days':n} for (s,p),n in sorted(counts.items())]}

def scenario(rows,threshold,excluded):
 out=[]
 for r in rows:
  eligible=r['coverage']>=threshold and r['site']!=excluded and r['mean'] is not None
  out.append({**{k:r[k] for k in ('site','month','coverage','mean')},'eligible':eligible,'rank':None,'plotted_mean':r['mean'] if eligible else None})
 for r in out:
  if r['eligible']:r['rank']=1+sum(x['month']==r['month'] and x['eligible'] and x['mean']>r['mean'] for x in out)
 return {'scenario_summary':out}
