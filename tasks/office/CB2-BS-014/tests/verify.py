"""Offline verifier and persisted native probe runner. CLI exit: pass=1,bad=0,infra=2."""
from pathlib import Path
import argparse,json,shutil,traceback,zipfile
import openpyxl
from native_helpers import native as recalculate
from ooxml import patch_cells
from oracle import verify,raw,key_locations,COMPANIES,METRICS,actual_records
from fidelity import source_fidelity,drawings
STATES=['initial','baseline_23_24','baseline_19_20','bournemouth_edit','observed_population','dyaa_only','valid_zero','zero_denominator','missing_input','nonnumeric_input','negative_input','duplicate_metric','restored','unsupported_selector','selector_restored','normalized_keys','unknown_company','company_restored','unknown_metric','metric_restored','wrong_unit','unit_restored','duplicate_company','company_duplicate_restored','fleet_zero_population','fleet_population_restored']
def dump(p,x):p.write_text(json.dumps(x,indent=2,default=str))
def locate(w,s,c,m):
 rows,cols=key_locations(w[s],c,m)
 if len(rows)!=1 or len(cols)!=1:raise ValueError('Probe key ambiguous: '+str((s,c,m)))
 return w[s].cell(rows[0],cols[0]).coordinate

def mutations(name,current,pristine):
 w=openpyxl.load_workbook(current,data_only=True);original=openpyxl.load_workbook(pristine,data_only=True);patch={}
 def set_(s,c,m,value=None,delta=None):
  addr=locate(w,s,c,m);old=w[s][addr].value
  patch.setdefault(s,{})[addr]=old+delta if delta is not None else value
 def restore_all():
  # Restore every supported band cell from the pristine *submission*; no gold values.
  for sn in ['19-20','23-24','24-25 OT','24-25 OTDYAA']:
   end=21 if sn=='19-20' else 20
   patch[sn]={original[sn].cell(r,c).coordinate:original[sn].cell(r,c).value for r in range(1,81) for c in range(1,end+1)}
  patch['Controls']={'B2':'19-20'}
 if name=='baseline_23_24':patch={'Controls':{'B2':'23-24'}}
 elif name in ['baseline_19_20','selector_restored']:patch={'Controls':{'B2':'19-20'}}
 elif name=='bournemouth_edit':
  for m,d in [('Leakage',7),('Measured consumption',10),('Unmeasured consumption',5),('Measured population',20),('Unmeasured population',10)]:set_('19-20','Bournemouth Water',m,delta=d)
 elif name=='observed_population':set_('24-25 OT',COMPANIES[0],'Measured population',delta=250)
 elif name=='dyaa_only':
  for m,d in [('Leakage',3),('DI',30),('Measured consumption',15)]:set_('24-25 OTDYAA',COMPANIES[0],m,delta=d)
 elif name=='valid_zero':set_('24-25 OT',COMPANIES[1],'Leakage',value=0)
 elif name=='zero_denominator':
  set_('19-20',COMPANIES[0],'DI',value=0)
  for m in ['Measured population','Unmeasured population']:set_('24-25 OT',COMPANIES[0],m,value=0)
 elif name=='missing_input':
  set_('24-25 OT',COMPANIES[2],'Leakage',value=None)
  set_('19-20','Bournemouth Water','Measured consumption',value=None)
 elif name=='nonnumeric_input':set_('24-25 OT',COMPANIES[3],'Unmeasured consumption',value='not supplied')
 elif name=='negative_input':set_('24-25 OT',COMPANIES[4],'DI',value=-1)
 elif name=='duplicate_metric':patch={'24-25 OT':{'A80':'Total leakage (Ml/d)','B80':'Ml/d'}}
 elif name in ['restored','company_restored','metric_restored','unit_restored','company_duplicate_restored','fleet_population_restored']:restore_all()
 elif name=='unsupported_selector':patch={'Controls':{'B2':'20-21'}}
 elif name=='normalized_keys':
  sn='24-25 OT';rows,cols=key_locations(w[sn],COMPANIES[0],'Measured consumption')
  patch={sn:{w[sn].cell(1,cols[0]).coordinate:'  AFFINITY\t WATER\u00a0 ',w[sn].cell(rows[0],1).coordinate:' \tMEASURED  HOUSEHOLD -\nCONSUMPTION  ',w[sn].cell(rows[0],2).coordinate:' ML/D '}}
 elif name=='unknown_company':
  rows,cols=key_locations(w['24-25 OT'],COMPANIES[0],'DI');patch={'24-25 OT':{w['24-25 OT'].cell(1,cols[0]).coordinate:'Unrecognized company'}}
 elif name=='unknown_metric':
  rows,cols=key_locations(w['24-25 OT'],COMPANIES[0],'Measured consumption');patch={'24-25 OT':{w['24-25 OT'].cell(rows[0],1).coordinate:'Unknown component'}}
 elif name=='duplicate_company':
  rows,cols=key_locations(w['24-25 OT'],COMPANIES[1],'DI');patch={'24-25 OT':{w['24-25 OT'].cell(1,cols[0]).coordinate:COMPANIES[0]}}
 elif name=='fleet_zero_population':
  for co in COMPANIES:
   for m in ['Measured population','Unmeasured population']:set_('24-25 OT',co,m,value=0)
 elif name=='wrong_unit':
  rows,cols=key_locations(w['24-25 OT'],COMPANIES[0],'Measured population');patch={'24-25 OT':{w['24-25 OT'].cell(rows[0],2).coordinate:'Ml/d'}}
 return patch

def changed(before,after):
 try:
  a=actual_records(openpyxl.load_workbook(before,data_only=True));b=actual_records(openpyxl.load_workbook(after,data_only=True))
  return [list(k) for k in a if k in b and a[k]!=b[k]]
 except (ValueError,KeyError):return []
def run(submission,source,evidence,keep_going=False):
 submission=Path(submission);source=Path(source);evidence=Path(evidence);evidence.mkdir(parents=True,exist_ok=True)
 states=[]
 def finish(status,**extra):
  result={'status':status,'reward':1 if status=='pass' else 0 if status=='bad_submission' else None,'states':states,**extra}
  dump(evidence/'result.json',result)
  reward=evidence/'reward.txt'
  if status=='infrastructure_failure':reward.unlink(missing_ok=True)
  else:reward.write_text(str(result['reward'])+'\n')
  return result
 try:
  if not submission.is_file():return finish('bad_submission',reason='Missing report.xlsx')
  try:
   with zipfile.ZipFile(submission) as z:
    names=z.namelist()
    if any('vbaProject' in n or '/externalLinks/' in n for n in names):return finish('bad_submission',reason='Macros or external links')
    for n in names:
     if n.endswith('.rels') and b'TargetMode="External"' in z.read(n):return finish('bad_submission',reason='External relationship')
   incoming=openpyxl.load_workbook(submission,data_only=False)
   if 'Controls' not in incoming or 'Report' not in incoming:return finish('bad_submission',reason='Missing Controls or Report')
   try:actual_records(openpyxl.load_workbook(submission,data_only=True))
   except ValueError as exc:
    if 'hidden' in str(exc):return finish('bad_submission',reason=str(exc))
    # Formula-produced headers without supplied caches are checked after native calculation.
  except (zipfile.BadZipFile,ValueError,KeyError) as exc:return finish('bad_submission',reason='Invalid workbook: '+str(exc))
  recalculate(source,evidence/'source-native.xlsx',evidence/'source-native-logs')
  current=submission
  for name in STATES:
   folder=evidence/name;folder.mkdir()
   patch={} if name=='initial' else mutations(name,current,submission)
   dump(folder/'input-patch.json',patch)
   shutil.copyfile(current,folder/'before.xlsx')
   patch_cells(current,folder/'input.xlsx',patch)
   recalculate(folder/'input.xlsx',folder/'after.xlsx',folder/'native-logs')
   result=verify(folder/'after.xlsx')
   if name=='initial':
    if openpyxl.load_workbook(folder/'after.xlsx',data_only=True)['Controls']['B2'].value!='19-20':
     result['pass']=False;result['issues'].append('Initial baseline selector altered')
    structural=openpyxl.load_workbook(folder/'after.xlsx',data_only=False)
    required_validation={'Controls':['B2'],**{sn:['D2'] for sn in ['19-20','23-24','24-25 OT','24-25 OTDYAA']}}
    for sn,addresses in required_validation.items():
     if sn not in structural:continue
     for address in addresses:
      if not any(address in dv.sqref for dv in structural[sn].data_validations.dataValidation):
       result['pass']=False;result['issues'].append(sn+'!'+address+': missing declared input validation')
    fidelity=source_fidelity(evidence/'source-native.xlsx',folder/'after.xlsx');dump(folder/'fidelity.json',fidelity)
    # Also compare source drawing text before/after native conversion itself.
    if drawings(source)!=drawings(evidence/'source-native.xlsx'):raise RuntimeError('Native engine changed original drawing text')
    result['fidelity_pass']=fidelity['pass'];result['pass'] &= fidelity['pass']
    result['issues'].extend(fidelity['issues'])
   result['changed_output_keys']=changed(folder/'before.xlsx',folder/'after.xlsx')
   if name=='dyaa_only':
    leakage=[k for k in result['changed_output_keys'] if not (k[2] in ['Dry-year','Dry-year minus observed'])]
    result['unrelated_fields_changed']=leakage
    if leakage:result['pass']=False;result['issues'].append('DYAA-only edit changed unrelated output fields')
   dump(folder/'result.json',result)
   states.append({'name':name,'pass':result['pass'],'issues':result['issues'][:20],'changed_fields':len(result['changed_output_keys'])})
   current=folder/'after.xlsx'
   if not result['pass'] and not keep_going:break
   if 'Controls' not in openpyxl.load_workbook(current,read_only=True).sheetnames:break
  return finish('pass' if all(s['pass'] for s in states) and len(states)==len(STATES) else 'bad_submission')
 except Exception as exc:
  (evidence/'exception.txt').write_text(traceback.format_exc())
  return finish('infrastructure_failure',reason=repr(exc))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('submission',nargs='?',default='/workspace/output/report.xlsx');p.add_argument('--source',default=str(Path(__file__).with_name('original.xlsx')));p.add_argument('--evidence',default='/logs/verifier/audit');p.add_argument('--keep-going',action='store_true');args=p.parse_args()
 result=run(args.submission,args.source,args.evidence,args.keep_going)
 print(json.dumps(result,indent=2));raise SystemExit({'pass':1,'bad_submission':0,'infrastructure_failure':2}[result['status']])
