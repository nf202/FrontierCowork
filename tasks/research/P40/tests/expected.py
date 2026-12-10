"""Private independent daily-loop oracle; no SQL/reference-solution imports."""
from pathlib import Path
from collections import defaultdict
from datetime import date,timedelta
from decimal import Decimal,InvalidOperation
import json,math,calendar
SITES=['01646500','05586100','09380000']
def expected(inp,include=0):
    doc=json.loads((inp/'F26/discharge_2020_2023.json').read_text());index=defaultdict(list)
    for s in doc['value']['timeSeries']:
        site=s['sourceInfo']['siteCode'][0]['value']
        if site not in SITES:continue
        sentinel=Decimal(str(s['variable'].get('noDataValue',-999999)))
        for group in s['values']:
            for r in group['value']:
                try:day=date.fromisoformat(r['dateTime'][:10])
                except (ValueError,TypeError,KeyError):continue
                try:
                    v=Decimal(r['value'])
                    if not v.is_finite() or v==sentinel:v=None
                except (InvalidOperation,ValueError,TypeError,KeyError):v=None
                index[(site,day)].append((v,r.get('qualifiers',[])))
    daily=[];monthly=[];annual=[]
    for site in SITES:
        for wy in [2021,2022,2023]:
            year_values=[];month_means=[];month_stats=[]
            for month in range(1,13):
                year=wy-1 if month>=10 else wy;days=calendar.monthrange(year,month)[1];values=[];estimated=0
                for daynum in range(1,days+1):
                    day=date(year,month,daynum);raw=index.get((site,day),[]);e=any('e' in q for v,q in raw)
                    if not raw:status='missing'
                    elif len(raw)!=1:status='duplicate'
                    elif raw[0][0] is None:status='invalid_value'
                    elif 'A' not in raw[0][1]:status='unapproved'
                    elif e and not include:status='estimated_excluded'
                    else:status='valid'
                    valid=raw[0][0] if status=='valid' else None
                    finite=[v for v,q in raw if v is not None]
                    daily.append({'site':site,'date':day.isoformat(),'water_year':wy,'month':month,'source_count':len(raw),'raw_cfs':float(max(finite)) if finite else None,'estimated':int(e),'status':status,'flow_cfs':float(valid) if valid is not None else None})
                    if valid is not None:values.append(valid);estimated+=int(e)
                mean=sum(values)/len(values) if values else None;n=len(values);year_values.extend(values)
                if mean is not None:month_means.append(mean)
                r={'site':site,'water_year':wy,'month':month,'valid_days':n,'natural_days':days,'mean_cfs':float(mean) if mean is not None else None,'sum_cfs':float(sum(values)),'coverage':n/days,'comparable':int(Decimal(n)/days>=Decimal('.9')),'estimated_days':estimated};monthly.append(r);month_stats.append(r)
            annual.append({'site':site,'water_year':wy,'valid_days':len(year_values),'natural_days':sum(r['natural_days'] for r in month_stats),'day_weighted_mean_cfs':float(sum(year_values)/len(year_values)) if year_values else None,'equal_month_mean_cfs':float(sum(month_means)/len(month_means)) if month_means else None,'observed_volume_ft3':float(sum(year_values)*86400),'coverage':len(year_values)/sum(r['natural_days'] for r in month_stats),'low_coverage_months':sum(not r['comparable'] for r in month_stats),'estimated_days':sum(r['estimated_days'] for r in month_stats)})
    return {'daily':daily,'monthly':monthly,'annual':annual}
KEYS={'daily':('site','date'),'monthly':('site','water_year','month'),'annual':('site','water_year')}
def compare(actual,wanted,table,fields=None):
    def key(r):return tuple(str(r[k]) if k in ['site','date'] else str(int(float(r[k]))) for k in KEYS[table])
    index={key(r):r for r in actual};target={key(r):r for r in wanted};errors=[]
    if len(index)!=len(actual):errors.append('duplicate keys')
    if set(index)!=set(target):errors.append('key set differs')
    for k,r in target.items():
        a=index.get(k,{})
        for field,v in r.items():
            if fields is not None and field not in fields:continue
            x=a.get(field)
            if v is None:ok=x is None or x==''
            elif isinstance(v,(int,float)):
                try:ok=math.isfinite(float(x)) and (float(x)==v if isinstance(v,int) else math.isclose(float(x),v,abs_tol=1e-6,rel_tol=1e-9))
                except (ValueError,TypeError):ok=False
            else:ok=str(v)==str(x)
            if not ok:errors.append(f'{k}:{field} {x!r} != {v!r}')
    return errors
def mutate(inp,kind):
    p=inp/'F26/discharge_2020_2023.json';d=json.loads(p.read_text())
    for s in d['value']['timeSeries']:
        site=s['sourceInfo']['siteCode'][0]['value'];rows=s['values'][0]['value']
        if kind=='missing_week' and site=='09380000':rows[:]=[r for r in rows if not '2022-07-01'<=r['dateTime'][:10]<='2022-07-07']
        if kind=='empty_year' and site=='01646500':
            for r in rows:
                if '2022-10-01'<=r['dateTime'][:10]<='2023-09-30':r['qualifiers']=['P']
        if kind=='edge_controls':
            if site=='05586100':
                for r in rows:
                    if r['dateTime'].startswith('2022-02'):r['qualifiers']=['P']
                r=next(r for r in rows if r['dateTime'].startswith('2022-07-15'));rows.append(dict(r))
            if site=='01646500':
                for r in rows:
                    stamp=r['dateTime'][:10]
                    if stamp=='2021-06-01':r['value']='-125';r['qualifiers']=['A','R']
                    if stamp=='2021-06-02':r['value']='NaN'
                    if stamp=='2021-06-03':r['value']='-999999'
                    if stamp in ['2020-02-29','2023-10-01']:r['value']='999999999'
            if site=='09380000':
                for r in rows:
                    if '2022-08-01'<=r['dateTime'][:10]<='2022-08-10':r['qualifiers']=['A','e'];r['value']='15001'
            rows.reverse()
    p.write_text(json.dumps(d));return {'kind':'constructed_control','mutation':kind,'convenience_csv':'unchanged, JSON authoritative'}
