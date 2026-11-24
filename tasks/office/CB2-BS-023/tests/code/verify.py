"""Reusable verifier: exit 1 accepted, 0 rejected, 2 infrastructure (no reward)."""
from pathlib import Path
import sys,json,shutil,traceback,zipfile,argparse
import openpyxl
from native_helpers import native as recalculate
from ooxml import patch_cells
from oracle import verify, derive
from probes import make_probes
ROOT=Path(__file__).resolve().parents[1]

def structural(path):
 errors=[]
 w=openpyxl.load_workbook(path)
 fixture=json.loads((ROOT/'fixture.json').read_text())['records']
 if 'FinancialInputs' in w and 'Mapping' in w:
  from collections import Counter
  actual=Counter(tuple(w['FinancialInputs'].cell(r,c).value for c in range(1,5)) for r in range(3,59))
  fixed=Counter((r['id'],r['year'],r['segment'],r['amount']) for r in fixture)
  if actual!=fixed:errors.append('Baseline fictional records changed; restore initial fixture')
  actualmap=Counter(tuple(w['Mapping'].cell(r,c).value for c in range(1,4)) for r in range(3,59))
  fixedmap=Counter((r['id'],r['category'],r['year']) for r in fixture)
  if actualmap!=fixedmap:errors.append('Baseline mapping changed; restore initial mapping')
 if 'Report' in w and w['Report']['B35'].value!=2900000:errors.append('Baseline proposal must be 2900000')
 inv=json.loads((ROOT/'author-evidence/source-cell-inventory.json').read_text())
 if w.sheetnames[:5]!=list(inv):errors.append('Original five sheet identities/order missing')
 for sn,cells in inv.items():
  if sn not in w:continue
  for a,value in cells.items():
   if sn=='EBFA Form' and a=='A21':continue
   actual=w[sn][a].value
   if isinstance(value,str) and value.startswith('='):
    if not isinstance(actual,str) or not actual.startswith('='):errors.append(f'Missing source formula {sn}!{a}')
   elif actual!=value:errors.append(f'Changed source label/value {sn}!{a}')
 for sn in ['FinancialInputs','Mapping','Report','EBFA Form']:
  if sn not in w:errors.append('Missing '+sn);continue
  if w[sn].sheet_state!='visible' or w[sn].protection.sheet:errors.append('Not visible/editable: '+sn)
 if 'EBFA Form' in w:
  for a in ['C24','D24']:
   y=2013 if a=='C24' else 2014
   if str(y) not in str(w['EBFA Form'][a].value):errors.append('Wrong year label '+a)
  for r in [24,28,29,30,31,33,34,35,36,38,39,41,42]:
   if w['EBFA Form'].row_dimensions[r].hidden:errors.append('Hidden source completed row')
 for sn,r0,r1,c0,c1 in [('FinancialInputs',2,58,1,7),('Mapping',2,58,1,5),('Report',4,39,1,5),('EBFA Form',24,68,3,4)]:
  if sn not in w:continue
  ws=w[sn]
  for ri,dim in ws.row_dimensions.items():
   if r0<=ri<=r1 and(dim.hidden or dim.height==0):errors.append('Required row hidden: '+sn)
  for label,dim in ws.column_dimensions.items():
   lo=dim.min or openpyxl.utils.column_index_from_string(label);hi=dim.max or lo
   if lo<=c1 and hi>=c0 and(dim.hidden or dim.width==0):errors.append('Required columns hidden: '+sn)
 baseline=openpyxl.load_workbook(ROOT/'starter.xlsx')
 for sn,coords in [('FinancialInputs',[f'{c}2'for c in 'ABCDEFG']),('Mapping',[f'{c}2'for c in 'ABCDE']),('Report',[f'A{r}'for r in range(4,40)]+['B4','C4'])]:
  if sn in w:
   for addr in coords:
    if baseline[sn][addr].value not in(None,'')and w[sn][addr].value!=baseline[sn][addr].value:errors.append('Required public label changed: '+sn+'!'+addr)

 with zipfile.ZipFile(path) as z:
  if any('vbaProject' in n or 'externalLinks/' in n for n in z.namelist()):errors.append('Macro or external links')
 return errors

def run(path,evidence,stop_early=False):
 path=Path(path);evidence=Path(evidence);evidence.mkdir(parents=True,exist_ok=False)
 receipt={'submission':str(path),'states':[],'exit_code':None}
 def finish(code):
  receipt['exit_code']=code;receipt['reward']=None if code==2 else int(code==1)
  (evidence/'result.json').write_text(json.dumps(receipt,indent=2));return code
 try:
  if not path.is_file():
   receipt['submission_error']='Required report.xlsx is missing or not a regular file';return finish(0)
  try:
   errors=structural(path)
   if errors:receipt['structural_errors']=errors
   derive(path) # malformed input contract is a submission error, not infrastructure
  except (ValueError,KeyError,zipfile.BadZipFile,TypeError) as e:
   receipt['submission_error']=str(e);return finish(0)
  plans=[{'name':'baseline','patch':{},'parent':None}]+make_probes(path)
  success=not errors
  for plan in plans:
   name=plan['name'];folder=evidence/name;folder.mkdir()
   parent=evidence/plan['parent']/'after.xlsx' if plan['parent'] else path
   shutil.copyfile(parent,folder/'before.xlsx')
   (folder/'input-patch.json').write_text(json.dumps(plan,indent=2))
   patch_cells(folder/'before.xlsx',folder/'patched.xlsx',plan['patch'])
   try:recalculate(folder/'patched.xlsx',folder/'after.xlsx',folder/'native')
   except Exception as exc:receipt['infrastructure_error']=str(exc);return finish(2)
   try:result=verify(folder/'after.xlsx')
   except (ValueError,KeyError,TypeError) as exc:result={'passed':False,'errors':[str(exc)]}
   (folder/'oracle.json').write_text(json.dumps(result,indent=2))
   receipt['states'].append({'name':name,'passed':result['passed'],'checks':len(result.get('checks',[])),'errors':result['errors'][:10]})
   success=success and result['passed']
   print(name,result['passed'],flush=True)
   if stop_early and not result['passed']:break
  return finish(1 if success else 0)
 except Exception as exc:
  receipt['infrastructure_error']=str(exc);receipt['traceback']=traceback.format_exc();return finish(2)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('submission');p.add_argument('evidence');p.add_argument('--stop-early',action='store_true');a=p.parse_args()
 sys.exit(run(a.submission,a.evidence,a.stop_early))
