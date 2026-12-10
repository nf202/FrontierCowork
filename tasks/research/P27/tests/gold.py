"""Independent Decimal reference; never imports submitted code or reference pipeline."""
from decimal import Decimal, localcontext
from pathlib import Path
import openpyxl
from semantic_keys import canonical_field
R=['New South Wales','Victoria','Queensland','South Australia','Western Australia','Tasmania','Northern Territory','Australian Capital Territory']
Y=['2019-20','2023-24']
def num(x):
 try:return Decimal(str(x)) if x is not None and Decimal(str(x)).is_finite() else None
 except Exception:return None

def study_rows(source):
 """Separate auxiliary/control observations from the eight-region research panel."""
 panel={}
 for raw in source:
  region=canonical_field('region',raw.get('region'));year=canonical_field('year',raw.get('year'))
  if region not in R or year not in Y:continue
  key=(region,year)
  if key in panel:raise ValueError('duplicate study entity: '+str(key))
  panel[key]=dict(raw,region=region,year=year)
 missing=set((r,y) for r in R for y in Y)-set(panel)
 if missing:raise ValueError('missing study entities: '+str(sorted(missing)))
 return [panel[r,y] for r in R for y in Y]

def derive(source,included):
 source=study_rows(source)
 included=[canonical_field("region",r) for r in included]
 if not included or len(set(included))!=len(included) or not set(included)<=set(R):raise ValueError("invalid selection")
 with localcontext() as ctx:
  ctx.prec=35;rates=[];bridge=[];aggregate=[]
  for r in source:
   d={k:r[k] for k in ('region','year')};e,v,h=[num(r[k]) for k in ('expenditure_m','volume_ml','households')];d.update(expenditure_m=e,volume_ml=v,households=h,fee_per_kl=e*1000/v if e is not None and v is not None and v>0 else None,expenditure_per_household=e*1000000/h if e is not None and h is not None and h>0 else None);rates.append(d)
  by={(r['region'],r['year']):r for r in rates}
  for reg in R:
   a,b=[by[reg,y] for y in Y];e0,e1=a['expenditure_m'],b['expenditure_m'];v0,v1=a['volume_ml'],b['volume_ml'];p0,p1=a['fee_per_kl'],b['fee_per_kl'];complete=p0 is not None and p1 is not None
   # Average each sequential counterfactual path, independent algebra from public compact expression.
   rate=((p1*v0/1000-e0)+(e1-p0*v1/1000))/2 if complete else None
   volume=((p0*v1/1000-e0)+(e1-p1*v0/1000))/2 if complete else None
   bridge.append(dict(region=reg,is_included=reg in included,expenditure_start_m=e0,expenditure_end_m=e1,volume_start_ml=v0,volume_end_ml=v1,fee_start_per_kl=p0,fee_end_per_kl=p1,fee_effect_m=rate,volume_effect_m=volume,total_change_m=e1-e0 if e0 is not None and e1 is not None else None))
  def total(rs,key):
   vals=[r[key] for r in rs];return sum(vals) if all(x is not None for x in vals) else None
  selected=[r for r in bridge if r['is_included']];t={'region':'selected_total','is_included':True}
  for k in ['expenditure_start_m','expenditure_end_m','volume_start_ml','volume_end_ml','fee_effect_m','volume_effect_m','total_change_m']:t[k]=total(selected,k)
  for suffix in ['start','end']:
   e,v=t['expenditure_'+suffix+'_m'],t['volume_'+suffix+'_ml'];t['fee_'+suffix+'_per_kl']=e*1000/v if e is not None and v is not None and v>0 else None
  for y in Y:
   rs=[r for r in rates if r['year']==y];e,v,h=[total(rs,k) for k in ['expenditure_m','volume_ml','households']];aggregate.append(dict(year=y,expenditure_m=e,volume_ml=v,households=h,fee_per_kl=e*1000/v if e is not None and v is not None and v>0 else None,expenditure_per_household=e*1000000/h if e is not None and h is not None and h>0 else None))
  def clean(x):
   if isinstance(x,Decimal):return float(x)
   if isinstance(x,dict):return {k:clean(v) for k,v in x.items()}
   if isinstance(x,list):return [clean(v) for v in x]
   return x
  return clean({'rates':rates,'aggregate':aggregate,'cost_bridge':bridge+[t]})

def extract(input_dir):
 s=openpyxl.load_workbook(Path(input_dir)/'F14/abs_water.xlsx',read_only=True,data_only=True)['Table 1.2'];grid=list(s.iter_rows(max_row=136,max_col=15,values_only=True));rows=[]
 for reg in R:
  for y in Y:
   col=grid[4].index(y);d={'region':reg,'year':y}
   for row in grid[5:]:
    if row[0]!=reg:continue
    if row[2]=='Estimated number of households at 30 June':d['households']=num(row[col])
    if row[3]=='Distributed':
     if row[2]=='Expenditure by households':d['expenditure_m']=num(row[col])
     if row[2]=='Volume of water used by households':d['volume_ml']=num(row[col])
   rows.append(d)
 return rows
