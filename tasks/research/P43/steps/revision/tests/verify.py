"""Bounded technical diagnostics; business/visual acceptance is separate semantic review.
Unsupported representations remain undecided, never automatic pass or technical rejection.
"""
import csv,json,datetime,statistics,math,zipfile,argparse
from pathlib import Path
from decimal import Decimal, InvalidOperation
from openpyxl import load_workbook
from docx import Document
class UnsupportedRepresentation(Exception):pass
METRICS=['n','closed','open','unknown','closed_share','duration_n','mean_days','median_days']
def files(out):
 book=next((out/n for n in ['response_analysis.xlsx','response_analysis.ods'] if (out/n).is_file()),None)
 report=next((out/n for n in ['process_report.docx','process_report.odt'] if (out/n).is_file()),None)
 return book,report
def readable(out):
 book,report=files(out)
 if not book or not report:return False
 if book.suffix=='.xlsx':
  w=load_workbook(book,read_only=True);ok=any(any(v is not None for v in row) for s in w for row in s.iter_rows(values_only=True));w.close()
 else:
  with zipfile.ZipFile(book) as z:ok=b'table:table' in z.read('content.xml')
 if report.suffix=='.docx':
  d=Document(report);ok=ok and (any(p.text.strip() for p in d.paragraphs) or bool(d.tables))
 else:
  with zipfile.ZipFile(report) as z:ok=ok and b'text:' in z.read('content.xml')
 return bool(ok)
def expected(inp,revision):
 source=list(csv.DictReader((inp/'official/requests_2024jan.csv').open()));ids={};bad=set()
 for p in [source]+([list(csv.DictReader((inp/'update/resend.csv').open()))] if revision else []):
  for r in p:
   key=r['service_request_id']
   if key in ids and ids[key]!=r:bad.add(key)
   else:ids[key]=r
 rows=[r for k,r in ids.items() if k not in bad]
 if revision:
  e=json.loads((inp/'update/scope_change.json').read_text());rows=[r for r in rows if r['service_name'] in e['new_scope']['service_name_in'] and r['service_subtype'] not in e['new_scope']['service_subtype_not_in']]
 n=len(rows);c=sum(r['status_description']=='Closed' for r in rows);o=sum(r['status_description']=='Open' for r in rows);ds=[]
 for r in rows:
  if r['status_description']=='Closed' and r['closed_date']:
   try:v=(datetime.date.fromisoformat(r['closed_date'][:10])-datetime.date.fromisoformat(r['requested_datetime'][:10])).days
   except ValueError:continue
   if v>=0:ds.append(v)
 return dict(zip(METRICS,[n,c,o,n-c-o,c/n if n else None,len(ds),statistics.mean(ds) if ds else None,statistics.median(ds) if ds else None]))
def norm(v):return str(v or '').strip().lower().replace(' ','_').replace('-','_')
def extract(out):
 book,_=files(out)
 if book.suffix!='.xlsx':raise UnsupportedRepresentation('Native editable alternative workbook requires semantic metric review')
 w=load_workbook(book,data_only=True);result={}
 if (out/'bindings.json').exists():
  try:
   b=json.loads((out/'bindings.json').read_text())['metrics']
   for k in METRICS:
    x=b[k];result[k]=(w[x['sheet']][x['cell']].value,x.get('unit',''))
  except (KeyError,TypeError,ValueError) as e:raise UnsupportedRepresentation('Bindings cannot be resolved: '+str(e))
 else:
  # A workbook can contain current totals, historical totals, and many subgroup
  # tables with the same headers. Do not guess which is current from sheet order.
  raise UnsupportedRepresentation('No explicit current-total binding: semantic review must locate current totals and distinguish history/subgroups; no layout is required')

 w.close()
 return result

def numeric(k,v,unit):
 # Explicit semantics take precedence; an unknown unit is not silently ignored.
 unit=norm(unit)
 aliases={'%':'percent','percentage':'percent','pct':'percent','proportion':'fraction','ratio':'fraction','day':'days','calendar_day':'days','calendar_days':'days','week':'weeks','hour':'hours'}
 unit=aliases.get(unit,unit)
 text=str(v).strip();has_percent=text.endswith('%')
 if has_percent:
  if k!='closed_share' or unit not in ['', 'percent']:
   raise UnsupportedRepresentation(k+': percent text conflicts with quantity/unit; semantic review required')
  text=text[:-1].strip();unit='percent'
 try:
  dec=Decimal(text)
 except (InvalidOperation,ValueError):
  raise UnsupportedRepresentation(k+': numeric expression requires semantic interpretation')
 if not dec.is_finite():return float('nan'),0
 value=float(dec)
 if k=='closed_share':
  if unit not in ['', 'percent','fraction']:raise UnsupportedRepresentation('Unrecognized share unit')
  if unit=='percent' or (not unit and value>1):value/=100
  return value,.00501
 if k in ['mean_days','median_days']:
  if unit not in ['', 'days','weeks','hours']:raise UnsupportedRepresentation('Unrecognized equivalent duration unit')
  scale={'weeks':7,'hours':1/24}.get(unit,1)
  # Decimal exponent handles decimal and scientific notation identically.
  # Native numeric cells use their stored precision; explicit text retains its quantum.
  quantum=float(Decimal(1).scaleb(dec.as_tuple().exponent))
  return value*scale,max(.051,quantum*.5*scale+1e-8)
 if unit not in ['', 'cases','count','ids']:raise UnsupportedRepresentation('Unrecognized count unit')
 return value,1e-8

def verify(inp,out,revision=False,draft=False):
 r={'technical_diagnostic':None,'strict_pass':None,'semantic_review_required':True,'professional_score':None,'visual_score':None,'errors':[]}
 try:
  ready=readable(out)
  if draft:r.update(draft_ready=int(ready),technical_diagnostic=int(ready),scope='readability trigger only; wrong draft allowed');return r
  if not ready:r.update(technical_diagnostic=0,errors=['missing/unreadable editable workbook or independent report']);return r
  if not (out/'process_report.pdf').is_file():r.update(technical_diagnostic=0,errors=['missing report export']);return r
  expected_values=expected(inp,revision);actual=extract(out)
  for k,(v,unit) in actual.items():
   e=expected_values[k]
   if e is None:
    if v not in [None,'','NA','N/A']:r['errors'].append(k+': undefined denominator represented as value')
    continue
   v,tol=numeric(k,v,unit)
   if not math.isfinite(v) or abs(v-e)>tol:r['errors'].append(f'{k}: observed {v}, expected {e}')
  r['technical_diagnostic']=int(not r['errors']);r['scope']='core aggregate arithmetic only; source rows, grouping, report, figure, event claims and Office usability require semantic review'
 except UnsupportedRepresentation as e:r.update(representation_status='UnsupportedRepresentation',review_reason=str(e),technical_diagnostic=None)
 except (OSError,zipfile.BadZipFile,ValueError,KeyError) as e:r.update(technical_diagnostic=0,errors=[type(e).__name__+': '+str(e)])
 return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--revision',action='store_true');p.add_argument('--draft',action='store_true');p.add_argument('--result',type=Path,default=Path('/logs/verifier/reward.json'));a=p.parse_args();r=verify(a.input,a.out,a.revision,a.draft);a.result.parent.mkdir(parents=True,exist_ok=True);a.result.write_text(json.dumps(r,indent=2));print(json.dumps(r))
