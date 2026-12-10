"""Deterministic business oracle and native continuation checks, isolated from solver."""
from pathlib import Path
from collections import defaultdict,Counter
from decimal import Decimal
from contextlib import nullcontext
import argparse,json,math,tempfile,zipfile
import openpyxl
from native_recalc import recalculate
from ooxml import patch_cells
HERE=Path(__file__).resolve().parent
# r2: native budget. Each recalculation starts a fresh LibreOffice profile; the first one also pays the cold start of
# the verifier container. A warm-up on a one-cell workbook absorbs that cost, and the per-call budget scales with the
# uncompressed package size (r2 office CB2-FUND-001). Timeouts remain infrastructure errors, never model failures.
WARMUP_TIMEOUT=180
def native_budget(path):
 with zipfile.ZipFile(path)as z:mb=sum(i.file_size for i in z.infolist())/1e6
 return int(min(240,max(120,120+40*mb)))
def warm_up(logs):
 with tempfile.TemporaryDirectory(prefix='cb-warmup-')as td:
  src=Path(td)/'warmup.xlsx';wb=openpyxl.Workbook();wb.active['A1']=1;wb.active['A2']='=A1+1';wb.save(src)
  recalculate(src,Path(td)/'warmup-recalculated.xlsx',logs/'native'/'warm-up',timeout=WARMUP_TIMEOUT)
METRICS=['base_total_gbp','current_total_gbp','matched_change_gbp','added_gbp','removed_gbp','net_change_gbp','added_count','removed_count','changed_count','unchanged_count','not_in_either_count','input_error_count','state']

def canon(v):
 if isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and int(v)==v:return str(int(v))
 return str(v).strip()if v is not None else ''
def blank(v):return v is None or v==''
def numeric(v):return isinstance(v,(int,float,Decimal))and not isinstance(v,bool)and math.isfinite(float(v))
def equal(a,b):
 if b is None:return blank(a)
 if isinstance(b,Decimal):return numeric(a)and abs(Decimal(str(a))-b)<=Decimal('0.01')
 if isinstance(b,int):return numeric(a)and a==b
 return a==b
def records(ws):
 result=[]
 for i,row in enumerate(ws.iter_rows(min_row=2,max_col=7,values_only=True),2):
  if any(not blank(x)for x in row):result.append((i,list(row)))
 return result
def calculate(rows,ids,base,current):
 groups=defaultdict(list)
 for row in rows:
  if not blank(row[0]):groups[(canon(row[0]),canon(row[1]))].append(row)
 output={};totals={k:Decimal(0)for k in METRICS[:6]};counts=Counter()
 for urn in ids:
  a,b=groups[(base,urn)],groups[(current,urn)]
  err=len(a)>1 or len(b)>1 or any(not numeric(r[4]) for r in a+b)
  av=Decimal(str(a[0][4]))if a and not err else None
  bv=Decimal(str(b[0][4]))if b and not err else None
  if err:status='input_error';delta=None
  else:
   delta=(bv or Decimal(0))-(av or Decimal(0))
   status='not_in_either'if not a and not b else'added'if not a else'removed'if not b else'unchanged'if abs(delta)<Decimal('.005')else'changed'
   totals['base_total_gbp']+=av or Decimal(0);totals['current_total_gbp']+=bv or Decimal(0)
   totals['net_change_gbp']+=delta
   if status=='added':totals['added_gbp']+=bv
   elif status=='removed':totals['removed_gbp']+=av
   elif a and b:totals['matched_change_gbp']+=delta
  counts[status]+=1
  output[urn]=[av,bv,status,delta,len(a),len(b)]
 if counts['input_error']:totals={k:None for k in totals}
 else:assert totals['net_change_gbp']==totals['matched_change_gbp']+totals['added_gbp']-totals['removed_gbp']
 totals.update({k+'_count':counts[k]for k in ['added','removed','changed','unchanged','not_in_either','input_error']})
 totals['state']='input_error'if counts['input_error']else'ready'
 return output,totals

def verify_values(path,expect,metrics,union):
 w=openpyxl.load_workbook(path,data_only=True);errors=[]
 found={}
 for row in w['Compare'].iter_rows(min_row=7,max_col=8,values_only=True):
  if blank(row[0]):continue
  urn=canon(row[0])
  if urn in found:errors.append('duplicate Compare URN '+urn)
  found[urn]=row
 if set(found)!=set(union):errors.append('Compare does not preserve complete URN union')
 for urn,row in found.items():
  if urn not in expect:continue
  for j,(actual,target)in enumerate(zip(row[2:8],expect[urn]),3):
   if not equal(actual,target):errors.append(f'{urn} column {j}: {actual!r} != {str(target)!r}')
 got={}
 for a,b in w['Summary'].iter_rows(min_row=2,max_col=2,values_only=True):
  if a in METRICS:
   if a in got:errors.append('duplicate summary metric '+a)
   got[a]=b
 for k,v in metrics.items():
  if k not in got or not equal(got[k],v):errors.append(f'metric {k}: {got.get(k)!r} != {str(v)!r}')
 w.close();return errors

def initial_structure(path,fixture,output):
 with zipfile.ZipFile(path)as z:
  if sum(i.file_size for i in z.infolist())>80_000_000:raise ValueError('oversized submitted workbook')
  if any('vbaProject' in n or n.startswith('xl/externalLinks/')for n in z.namelist()):raise ValueError('macros/external links not supported')
 w=openpyxl.load_workbook(path,data_only=True);errors=[]
 for sn in ['Records','Compare','Summary']:
  if sn not in w:raise ValueError('missing required sheet '+sn)
  if w[sn].sheet_state!='visible' or w[sn].protection.sheet:errors.append('required sheet not visible/editable '+sn)
  width={'Records':7,'Compare':8,'Summary':2}[sn]
  for key,dim in w[sn].column_dimensions.items():
   start=dim.min or openpyxl.utils.cell.column_index_from_string(key)
   if (dim.hidden or dim.width==0) and start<=width:errors.append('required input/output column hidden '+sn)
  for rn,dim in w[sn].row_dimensions.items():
   if (dim.hidden or dim.height==0) and any(not blank(w[sn].cell(rn,c).value)for c in range(1,width+1)):errors.append('required input/output row hidden '+sn)
 if [w['Records'].cell(1,c).value for c in range(1,8)]!=['Snapshot','URN','LA_Code','School','Allocation_GBP','Source_File','Source_Row']:errors.append('Records interface headers')
 if [w['Compare'].cell(6,c).value for c in range(1,9)]!=['URN','School','Base_GBP','Current_GBP','Status','Delta_GBP','Base_Rows','Current_Rows']:errors.append('Compare interface headers')
 if [w['Summary'].cell(1,c).value for c in range(1,3)]!=['Metric','Value']:errors.append('Summary interface headers')
 if w['Compare']['B2'].value!='2025-06' or w['Compare']['B3'].value!='2026-03':errors.append('initial selected snapshots')
 rows=records(w['Records']);expected={(r[0],r[1]):r for r in fixture['rows']};seen=set();loc={}
 for rownum,r in rows:
  key=(canon(r[0]),canon(r[1]));loc[key]=rownum
  if key in seen:errors.append('duplicate original source record')
  seen.add(key)
  if key not in expected:errors.append('extra original source record');continue
  e=expected[key]
  if not numeric(r[4])or abs(Decimal(str(r[4]))-Decimal(str(e[4])))>Decimal('.00001'):errors.append('source allocation changed '+str(key))
  if any(canon(r[i])!=canon(e[i])for i in [0,1,2,3,5,6]):errors.append('source/provenance changed '+str(key))
 if seen!=set(expected):errors.append('original source row set incomplete')
 names=defaultdict(set)
 for r in fixture['rows']:names[r[1]].add(r[3])
 for row in w['Compare'].iter_rows(min_row=7,max_col=2,values_only=True):
  if not blank(row[0])and row[1]not in names[canon(row[0])]:errors.append('school name not in source '+canon(row[0]))
 attr=(output/'ATTRIBUTION.md').read_text()
 if not all(x in attr for x in ['Department for Education','Open Government Licence','version/3','Adaptation']):errors.append('attribution missing')
 w.close();return errors,rows,loc

def grade(output,logs):
 p=output/'funding.xlsx';fixture=json.loads((HERE/'fixture.json').read_text());states=[]
 if not p.exists():return {'status':'scored','machine_passed':False,'errors':['missing funding.xlsx'],'states':[],'final_reward':0}
 try:
  # Reject malformed/unsupported packages before starting the native engine.
  with zipfile.ZipFile(p)as z:
   if sum(i.file_size for i in z.infolist())>80_000_000:raise ValueError('oversized submitted workbook')
   if any('vbaProject'in n or n.startswith('xl/externalLinks/')for n in z.namelist()):raise ValueError('macros/external links not supported')
  check=openpyxl.load_workbook(p,data_only=False)
  if any(x not in check for x in ['Records','Compare','Summary']):raise ValueError('missing required sheets')
  check.close()
 except (ValueError,KeyError,OSError,TypeError,zipfile.BadZipFile)as e:return {'status':'scored','machine_passed':False,'errors':[str(e)],'states':[],'final_reward':0}
 initial=logs/'initial-recalculated.xlsx'
 warm_up(logs);budget=native_budget(p)
 recalculate(p,initial,logs/'native'/'initial-load',timeout=budget)
 try:errors,rows,loc=initial_structure(initial,fixture,output)
 except (ValueError,KeyError,OSError,TypeError,zipfile.BadZipFile)as e:return {'status':'scored','machine_passed':False,'errors':[str(e)],'states':[],'final_reward':0}
 if errors:return {'status':'scored','machine_passed':False,'errors':errors[:30],'states':[],'final_reward':0}
 # Each native state starts from the same submitted bytes, never solver resampling.
 data=[r for _,r in rows];lookup={i:j for j,(i,r)in enumerate(rows)}
 key=next(k for k in loc if k[0]=='2026-03' and numeric(data[lookup[loc[k]]][4]) and data[lookup[loc[k]]][4]>0)
 target=loc[key];empty=max(i for i,r in rows)+1
 scenarios=[('initial',{},'2025-06','2026-03',None),('earlier_versions',{'Compare':{'B2':'2025-03','B3':'2025-09'}},'2025-03','2025-09',None),('same_version',{'Compare':{'B2':'2025-12','B3':'2025-12'}},'2025-12','2025-12',None),('zero_allocation',{'Records':{'E'+str(target):0}},'2025-06','2026-03',('amount',0)),('missing_allocation',{'Records':{'E'+str(target):None}},'2025-06','2026-03',('amount',None)),('duplicate_key',{'Records':{chr(65+c)+str(empty):v for c,v in enumerate(data[lookup[target]])}},'2025-06','2026-03',('duplicate',None))]
 with nullcontext(logs/'native-states')as td:
  td.mkdir(parents=True,exist_ok=True)
  for name,patches,base,current,change in scenarios:
   actual=[r[:]for r in data]
   if change:
    if change[0]=='amount':actual[lookup[target]][4]=change[1]
    else:actual.append(actual[lookup[target]][:])
   expected,metrics=calculate(actual,fixture['union'],base,current)
   trial=td/(name+'.xlsx');patch_cells(p,trial,patches)
   native=initial if name=='initial'else td/(name+'-native.xlsx')
   if name!='initial':recalculate(trial,native,logs/'native'/name,timeout=budget)
   try:fail=verify_values(native,expected,metrics,fixture['union'])
   except (ValueError,KeyError,TypeError)as e:fail=[str(e)]
   states.append({'state':name,'passed':not fail,'errors':fail[:15]});errors.extend(name+': '+x for x in fail[:15])
 return {'status':'scored','machine_passed':not errors,'errors':errors[:60],'states':states,'final_reward':int(not errors),'scope':'Deterministic record integrity, membership, amounts, bridge and six native calculation states; no semantic or GUI performance claim.'}

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);ap.add_argument('--logs',required=True);a=ap.parse_args();logs=Path(a.logs);logs.mkdir(parents=True,exist_ok=True)
 try:r=grade(Path(a.output),logs)
 except (RuntimeError,OSError)as e:
  r={'status':'infrastructure_error','error':str(e),'final_reward':None};(logs/'machine_result.json').write_text(json.dumps(r,indent=2));print(json.dumps(r));raise SystemExit(2)
 (logs/'machine_result.json').write_text(json.dumps(r,indent=2));(logs/'reward.txt').write_text(str(r['final_reward']));print(json.dumps(r))
