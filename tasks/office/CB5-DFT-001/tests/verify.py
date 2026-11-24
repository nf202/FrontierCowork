"""Independent business policy + conformance to the disclosed public calculator."""
from pathlib import Path
import json,math,shutil,argparse,zipfile,traceback,gc
import openpyxl
from openpyxl.utils import get_column_letter
from docx import Document
from oracle import evaluate
from native_recalc import recalculate
from formula_normalizer import expression
from worksheet_tables import declared_regions,bounded_rows
ROOT=Path(__file__).parent;C=json.loads((ROOT/'case.json').read_text());HEAD=['Year','Vehicle cost GBP','Central bus grant GBP','Local bus funding GBP','Private bus funding GBP','Infrastructure cost GBP','Central infrastructure grant GBP','Local infrastructure funding GBP','Private infrastructure funding GBP']
ROWS=[20,21,27,31,36,37,76,80,85,86];OUTPUTS=['H'+str(i)for i in [*range(16,28),*range(30,40),42,43,44,45,47]]
def number(a,b,tol=.005):return isinstance(a,(int,float))and not isinstance(a,bool)and math.isfinite(a)and abs(float(a)-float(b))<=tol
def same(a,b):return ' '.join(str(a if a is not None else'').split())==' '.join(str(b if b is not None else'').split())
def normformula(x):return expression(x)
def source_year_columns():
 # The publisher year row defines the annual input grid; CZ has no year.
 with_years=openpyxl.load_workbook(ROOT/'model.xlsx',read_only=True,data_only=True)
 try:
  years=[(c.column,c.value)for c in with_years['I- User Proforma'][10]if type(c.value)is int and 1900<=c.value<=2200]
 finally:with_years.close()
 if not years or len({y for _,y in years})!=len(years):raise RuntimeError('trusted source year header invalid')
 return tuple(col for col,_ in years)
YEAR_COLUMNS=source_year_columns()
def input_values(truth):
 d={s:dict(v)for s,v in truth['inputs'].items()}
 for col in YEAR_COLUMNS:
  for row in ROWS:d['I- User Proforma'].setdefault(get_column_letter(col)+str(row),0)
 return d
def golden(truth,before):
 w=openpyxl.load_workbook(ROOT/'model.xlsx');vals=input_values(truth)
 for sn,cells in vals.items():
  for addr,v in cells.items():w[sn][addr]=float(v)if not isinstance(v,str)else v
 w.save(before)
def table_rows(w,sn,heads,regions=()):
 s=w[sn];raw_data=list(s.values);data=bounded_rows(raw_data,heads,regions,lambda x:str(x).strip());declared=data is not raw_data
 headers=[str(x).strip()for x in data[0]]
 # Public literal identities stay exact; helpers do not change their meaning.
 if any(headers.count(h)!=1 for h in heads):raise ValueError(sn+' unique public headers')
 positions=[headers.index(h) for h in heads]
 rows={}
 for raw in data[1:]:
  row=[raw[i] for i in positions]
  if all(v is None or str(v).strip()==''for v in row):
   if declared:continue
   break
  if row[0]is None:continue
  key=str(row[0]).strip()
  if key in rows:raise ValueError(sn+' duplicate ID')
  rows[key]=list(row[1:])
 return rows
def grade(output,logs):
 out=Path(output);logs=Path(logs);logs.mkdir(parents=True,exist_ok=True);checks=[]
 def rec(cid,sc,errors):checks.append({'criterion_id':cid,'scenario_id':sc,'passed':not errors,'detail':errors[:30]})
 try:
  for p in [None,*C['probes']]:evaluate(C,p)
  source=openpyxl.load_workbook(ROOT/'model.xlsx',read_only=True);names=source.sheetnames
 except Exception as exc:raise RuntimeError('trusted model/oracle preflight failed')from exc
 errs=[]
 if not all((out/name).is_file() for name in ['appraisal.xlsx','funding-brief.docx']):errs.append('required native output files')
 for name in ['appraisal.xlsx','funding-brief.docx']:
  try:
   with zipfile.ZipFile(out/name)as z:
    if any('vbaproject'in n.lower()or 'externallinks/'in n.lower()for n in z.namelist()):errs.append('macro/external link')
  except(FileNotFoundError,zipfile.BadZipFile):errs.append('missing/invalid '+name)
 rec('output_files','baseline',errs)
 if errs:return checks
 present=openpyxl.load_workbook(out/'appraisal.xlsx',read_only=True).sheetnames
 if any(sn not in present for sn in [*names,'ProcurementAudit','FundingBridge']):
  rec('model_conformance','baseline',['missing required original or authored native sheet']);return checks
 for p in [None,*C['probes']]:
  sc=p['id']if p else'baseline';d=logs/sc;d.mkdir(exist_ok=True);truth=evaluate(C,p);before=d/'submission-before.xlsx';after=d/'submission-after.xlsx';gb=d/'public-model-before.xlsx';ga=d/'public-model-after.xlsx'
  w=openpyxl.load_workbook(out/'appraisal.xlsx')
  if p:w[p['sheet']][p['cell']]=p['value']
  w.save(before);golden(truth,gb);recalculate(before,after,d/'submission-native');recalculate(gb,ga,d/'public-model-native')
  actual=openpyxl.load_workbook(after,data_only=True);af=openpyxl.load_workbook(after,data_only=False);expected=openpyxl.load_workbook(ga,data_only=True);ef=openpyxl.load_workbook(ga,data_only=False)
  errs=[];inputs=input_values(truth)
  for sn,cells in inputs.items():
   for addr,b in cells.items():
    a=actual[sn][addr].value
    if not(same(a,b)if isinstance(b,str)else number(a,b,1e-8)):errs.append(sn+'!'+addr)
  rec('drivers',sc,errs)
  data=table_rows(actual,'ProcurementAudit',['Record ID','Disposition']);rec('procurement',sc,[]if{k:str(v[0]).strip().lower()for k,v in data.items()}==truth['audit']else['complete approval audit'])
  errs=[];data=table_rows(actual,'FundingBridge',HEAD,declared_regions(out/'appraisal.xlsx','FundingBridge'))
  if set(data)!={'2026','2027'}:errs.append('complete funding years')
  for row in truth['bridge']:
   a=data.get(str(row[0]),[])
   if len(a)!=8 or not all(number(x,y)for x,y in zip(a,row[1:])):errs.append('funding bridge '+str(row[0]))
  for col in ['AD','AE']:
   for row in [27,36,85]:
    if af['I- User Proforma'][col+str(row)].data_type!='f':errs.append('live funding formula '+col+str(row))
  rec('funding_bridge',sc,errs)
  errs=[]
  if [name for name in actual.sheetnames if name in names]!=names:errs.append('original40 sheets/relative order')
  # Original public formula regions are normative; comparison is after the same native engine.
  # Input/description cells below are explicitly allowed authored edits.
  edits={sn:set(cells)for sn,cells in inputs.items()};edits['I- User Proforma'].update(['C36','C37','C85','C86'])
  for sn in names:
   for row in ef[sn]:
    for cell in row:
     if cell.value is None or cell.coordinate in edits.get(sn,set()):continue
     a=af[sn][cell.coordinate]
     if cell.data_type=='f':ok=a.data_type=='f'and normformula(a.value)==normformula(cell.value)
     elif isinstance(cell.value,(int,float)):ok=number(a.value,cell.value,1e-8)
     else:ok=same(a.value,cell.value)
     if not ok:errs.append('source model '+sn+'!'+cell.coordinate)
  for addr in OUTPUTS:
   b=expected['O- BCR & Dashboard'][addr].value;tol=1e-8 if addr=='H45'else max(.005,abs(float(b))*1e-9)
   if not number(actual['O- BCR & Dashboard'][addr].value,b,tol):errs.append('official output '+addr)
  rec('model_conformance',sc,errs)
  if p:rec('native_dependencies',sc,[x for item in checks if item['scenario_id']==sc and not item['passed']for x in item['detail']])
  if not p:base_truth=truth;base_outputs={k:expected['O- BCR & Dashboard'][addr].value for k,addr in zip(['PVB GBP','PVC GBP','NPV GBP','BCR'],['H42','H43','H44','H45'])}
  del actual,af,expected,ef,w;gc.collect()
 d=Document(out/'funding-brief.docx');tables=[[[c.text.strip()for c in r.cells]for r in t.rows]for t in d.tables];errs=[]
 def parsed(v):return float(v.replace(',','').replace('GBP','').replace('£','').strip().replace('(','-').replace(')',''))
 for heads,truth in [(HEAD,{str(r[0]):r[1:]for r in base_truth['bridge']}),(['Metric','Value'],{k:[v]for k,v in base_outputs.items()})]:
  matches=[t for t in tables if t and t[0]==heads]
  if len(matches)!=1:errs.append('one native table '+heads[0]);continue
  t=matches[0];rows={r[0]:r[1:]for r in t[1:]}
  if len(t)!=len(truth)+1 or set(rows)!=set(truth):errs.append('complete keyed Word rows')
  for key,values in truth.items():
   row=rows.get(key,[])
   if len(row)!=len(values):errs.append('missing Word row '+key);continue
   for a,b in zip(row,values):
    try:ok=number(parsed(a),b,.000000500001 if key=='BCR'else .005)
    except ValueError:ok=False
    if not ok:errs.append('Word value '+key)
 narrative_words=sum(len(p.text.split())for p in d.paragraphs)+sum(len(c.text.split())for t in d.tables if not t.rows or [c.text.strip()for c in t.rows[0].cells]not in[HEAD,['Metric','Value']]for row in t.rows for c in row.cells)
 if narrative_words<70:errs.append('explanation under70words')
 rec('word_summary','baseline',errs);return checks
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--output',default='/workspace/output');a.add_argument('--logs',default='/logs/verifier');args=a.parse_args();logs=Path(args.logs);logs.mkdir(parents=True,exist_ok=True)
 try:cs=grade(args.output,logs);result={'status':'scored','reward':int(all(x['passed']for x in cs)),'checks':cs}
 except(FileNotFoundError,KeyError,ValueError,zipfile.BadZipFile)as e:result={'status':'scored','reward':0,'checks':[{'criterion_id':'output_files','scenario_id':'baseline','passed':False,'detail':str(e)}]}
 except Exception as e:result={'status':'infrastructure_error','reward':None,'error':str(e)};(logs/'exception.log').write_text(traceback.format_exc())
 (logs/'machine_result.json').write_text(json.dumps(result,indent=2))
 if result['reward']is None:(logs/'reward.txt').unlink(missing_ok=True);raise SystemExit(2)
 (logs/'reward.txt').write_text(str(result['reward']));print(json.dumps(result))
