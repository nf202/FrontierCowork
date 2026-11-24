"""Independent live-source Decimal model. No reference workbook or builder imports.
The named keys below are the public task contract, not worksheet coordinates.
"""
from decimal import Decimal, localcontext
from pathlib import Path
import re, json, math, warnings
import openpyxl
warnings.filterwarnings('ignore', message='DrawingML support is incomplete')
COMPANIES=['Affinity Water','Anglian Water Services','Bristol Water','Cambridge Water','Essex & Suffolk Water','Northumbrian Water','Portsmouth Water Ltd','Severn Trent Water Ltd','South East Water','South Staffordshire Water Plc','South West Water Ltd','Southern Water','Sutton & East Surrey Water','Thames Water','United Utilities','Wessex Water','Yorkshire Water']
METRICS={
 'DI':('Distribution input','Ml/d'),
 'Leakage':('Total leakage (Ml/d)','Ml/d'),
 'Measured consumption':('Measured household - consumption','Ml/d'),
 'Unmeasured consumption':('Unmeasured household - consumption','Ml/d'),
 'Measured population':('Measured household - population','000s'),
 'Unmeasured population':('Unmeasured household - population','000s')}
SCENARIO_SHEETS={'Observed':'24-25 OT','Dry-year':'24-25 OTDYAA'}
HOUSEHOLD=['Measured consumption','Unmeasured consumption','Measured population','Unmeasured population']
HEADERS=['Section','Company','Scenario','Metric','Unit','Value','Status','Coverage']
def norm(v):
 return re.sub(' +',' ',str(v if v is not None else '').translate(str.maketrans({'\t':' ','\r':' ','\n':' ','\u00a0':' ','\x01':' '}))).strip(' ').lower()
def number(v):
 if isinstance(v,bool) or not isinstance(v,(int,float,Decimal)):return None
 try:
  d=Decimal(str(v))
  return d if d.is_finite() and d>=0 else None
 except Exception:return None

def key_locations(ws,company,metric):
 # Supported key band is fixed, but company and metric positions are not keys.
 end=21 if ws.title=='19-20' else 20
 cols=[c for c in range(4,end+1) if norm(ws.cell(1,c).value)==norm(company)]
 rows=[r for r in range(2,81) if norm(ws.cell(r,1).value)==norm(METRICS[metric][0])]
 return rows,cols

def raw(ws,company,metric):
 rows,cols=key_locations(ws,company,metric)
 if len(rows)!=1 or len(cols)!=1:return (None,'REVIEW')
 r,c=rows[0],cols[0]
 if norm(ws.cell(r,2).value)!=norm(METRICS[metric][1]):return (None,'REVIEW')
 n=number(ws.cell(r,c).value)
 return (n,'OK' if n is not None else 'UNAVAILABLE')
def combine(items, operation, denominator=None):
 if any(s=='REVIEW' for _,s in items):return None,'REVIEW'
 if any(s!='OK' for _,s in items):return None,'UNAVAILABLE'
 vals=[v for v,_ in items]
 if denominator is not None and denominator(vals)<=0:return None,'ZERO_DENOMINATOR'
 return operation(vals),'OK'

def expected(wb):
 baseline=wb['Controls']['B2'].value
 selector='OK' if baseline in ('19-20','23-24') else 'REVIEW'
 records={};scenarios={}
 def add(sec,co,sc,m,u,result,count=None):records[(sec,co,sc,m)]={'unit':u,'value':result[0],'status':result[1],'coverage':count}
 with localcontext() as ctx:
  ctx.prec=40
  for sc in ['Baseline','Observed','Dry-year']:
   sn=baseline if sc=='Baseline' else SCENARIO_SHEETS[sc]
   for co in COMPANIES:
    values={}
    for m,(_,u) in METRICS.items():
     if sc=='Baseline' and selector!='OK':item=(None,'REVIEW')
     else:
      parts=[raw(wb[sn],co,m)]
      if sn=='19-20' and co=='South West Water Ltd':parts.append(raw(wb[sn],'Bournemouth Water',m))
      item=combine(parts,sum)
     values[m]=item;add('Scenario',co,sc,m,u,item)
    values['Household PCC']=combine([values[m] for m in HOUSEHOLD],lambda x:Decimal(1000)*(x[0]+x[1])/(x[2]+x[3]),lambda x:x[2]+x[3])
    values['Leakage share']=combine([values['Leakage'],values['DI']],lambda x:x[0]/x[1],lambda x:x[1])
    add('Scenario',co,sc,'Household PCC','litres/person/day',values['Household PCC'])
    add('Scenario',co,sc,'Leakage share','%',values['Leakage share'])
    scenarios[co,sc]=values
  for co in COMPANIES:
   for m in ['Leakage','DI','Household PCC']:
    u='litres/person/day' if m=='Household PCC' else 'Ml/d'
    b,o,d=[scenarios[co,sc][m] for sc in ['Baseline','Observed','Dry-year']]
    add('Change',co,'Observed minus baseline',m+' absolute',u,combine([o,b],lambda x:x[0]-x[1]))
    add('Change',co,'Observed minus baseline',m+' percent','%',combine([o,b],lambda x:(x[0]-x[1])/x[1],lambda x:x[1]))
    add('Change',co,'Dry-year minus observed',m+' absolute',u,combine([d,o],lambda x:x[0]-x[1]))
  for sc in ['Baseline','Observed','Dry-year']:
   for m in ['Leakage','DI','Household PCC']:
    deps=HOUSEHOLD if m=='Household PCC' else [m]
    groups=[[scenarios[co,sc][k] for k in deps] for co in COMPANIES]
    available=sum(all(s=='OK' for _,s in group) for group in groups)
    if available<17:item=(None,'INCOMPLETE')
    else:
     totals=[sum(group[i][0] for group in groups) for i in range(len(deps))]
     if m=='Household PCC':item=combine([(t,'OK') for t in totals],lambda x:1000*(x[0]+x[1])/(x[2]+x[3]),lambda x:x[2]+x[3])
     else:item=(totals[0],'OK')
    add('Summary','All companies',sc,m,'litres/person/day' if m=='Household PCC' else 'Ml/d',item,available)
 return selector,records

def actual_records(wb):
 if 'Report' not in wb.sheetnames:raise ValueError('Report sheet is missing')
 ws=wb['Report'];headers=None;headerrow=None
 for row in ws.iter_rows():
  vals={c.value:c.column for c in row if isinstance(c.value,str)}
  if all(h in vals for h in HEADERS):headers={h:vals[h] for h in HEADERS};headerrow=row[0].row;break
 if headers is None:raise ValueError('Required public output table headers not found')
 if ws.sheet_state!='visible':raise ValueError('Report is hidden')
 if ws.row_dimensions[headerrow].hidden or ws.row_dimensions[headerrow].height==0:raise ValueError('Report header is hidden')
 for col in headers.values():
  for dim in ws.column_dimensions.values():
   if (dim.hidden or dim.width==0) and (dim.min or openpyxl.utils.column_index_from_string(dim.index))<=col<=(dim.max or openpyxl.utils.column_index_from_string(dim.index)):raise ValueError('Required report column hidden')
 records={}
 for r in range(headerrow+1,ws.max_row+1):
  vals=[ws.cell(r,headers[h]).value for h in HEADERS]
  if vals[0] not in ['Scenario','Change','Summary']:continue
  key=tuple(vals[:4])
  if key in records:raise ValueError('Duplicate output key: '+str(key))
  if ws.row_dimensions[r].hidden or ws.row_dimensions[r].height==0:raise ValueError('Required report row hidden')
  records[key]={'unit':vals[4],'value':vals[5],'status':vals[6],'coverage':vals[7]}
 return records

def near(a,b):
 try:
  if isinstance(a,bool) or not isinstance(a,(int,float,Decimal)):return False
  a=Decimal(str(a));b=Decimal(str(b))
  return a.is_finite() and abs(a-b)<=max(Decimal('0.00000001'),abs(b)*Decimal('0.000000001'))
 except Exception:return False

def verify(path):
 wb=openpyxl.load_workbook(path,data_only=True)
 issues=[]
 try:
  selector,want=expected(wb);got=actual_records(wb)
  form=openpyxl.load_workbook(path,data_only=False)
  for sn,r0,r1,c0,c1 in [('Controls',2,3,2,2),('19-20',1,80,1,21),('23-24',1,80,1,20),('24-25 OT',1,80,1,20),('24-25 OTDYAA',1,80,1,20)]:
   ws=form[sn]
   if ws.sheet_state!='visible' or ws.protection.sheet:issues.append('Required source/selector not visible/editable: '+sn)
   for ri,dim in ws.row_dimensions.items():
    if r0<=ri<=r1 and(dim.hidden or dim.height==0):issues.append('Required source/selector row hidden: '+sn)
   for label,dim in ws.column_dimensions.items():
    lo=dim.min or openpyxl.utils.column_index_from_string(label);hi=dim.max or lo
    if lo<=c1 and hi>=c0 and(dim.hidden or dim.width==0):issues.append('Required source/selector column hidden: '+sn)

  if wb['Controls']['B3'].value!=selector:issues.append('Controls B3 selector status mismatch')
  if set(want)!=set(got):issues.append('Missing/extra output records: '+str([len(set(want)-set(got)),len(set(got)-set(want))]))
  for k,e in want.items():
   if k not in got:continue
   a=got[k]
   for field in ['unit','status','coverage']:
    if a[field]!=e[field]:issues.append(f'{k}: {field}: got {a[field]!r}; expected {e[field]!r}')
   if e['value'] is None:
    if a['value'] not in (None,''):issues.append(f'{k}: unavailable value must be blank, got {a["value"]!r}')
   elif not near(a['value'],e['value']):issues.append(f'{k}: value: got {a["value"]!r}; expected {e["value"]}')
  return {'pass':not issues,'records_expected':len(want),'records_actual':len(got),'issues':issues,'expected':[{'key':list(k),**v,'value':str(v['value']) if v['value'] is not None else None} for k,v in want.items()]}
 except (KeyError,ValueError,TypeError) as e:return {'pass':False,'issues':[str(e)]}
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('workbook');p.add_argument('--result',required=True);a=p.parse_args()
 result=verify(a.workbook);Path(a.result).write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='expected'}));raise SystemExit(0 if result['pass'] else 1)
