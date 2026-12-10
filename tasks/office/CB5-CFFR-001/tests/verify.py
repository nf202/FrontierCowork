from pathlib import Path
import json,math,re,datetime,zipfile,argparse,traceback,collections
import openpyxl
from openpyxl.formula.tokenizer import Tokenizer
from openpyxl.utils.datetime import to_excel
from docx import Document
from oracle import evaluate
from xml_cells import edit
from native_recalc import recalculate
from worksheet_tables import declared_regions,bounded_rows
R=Path(__file__).parent;C=json.loads((R/'case-private.json').read_text());COLS=['AA','AB','AC','AD','AE','AF','AG','AH','AI','AJ','AK','AL']
MAPPING={'auc':('Investing Inputs',278),'building':('Investing Inputs',229),'equipment':('Investing Inputs',243),'ahfs':('Investing Inputs',288),'asset_debtor':('Investing Inputs',159),'retention':('Investing Inputs',298),'grant_liability':('BS Forecasts',155),'restricted_cash':('BS Forecasts',86),'unrestricted_cash':('Fin Stat',212),'total_cash':('Fin Stat',217),'investing_cash':('Fin Stat',195),'operating_cash':('Fin Stat',180),'surplus':('Fin Stat',56),'sale_cash':('Fin Stat',183),'retention_change':('Fin Stat',190),'grant_cash':('Fin Stat',192)}
def norm(v):return ' '.join(str(v if v is not None else '').split()).casefold()
def number(v):
 if isinstance(v,bool):return None
 if isinstance(v,str):
  v=v.strip().replace(',','');v=re.sub(r'(?i)(GBP|£)','',v).strip()
  if v.startswith('(')and v.endswith(')'):v='-'+v[1:-1]
 try:n=float(v);return n if math.isfinite(n)else None
 except(TypeError,ValueError):return None
def same(a,e,tol=.00001):return number(a)is not None and abs(number(a)-float(e))<=tol

def formula(v):
 v=v if isinstance(v,str)else getattr(v,'text','');v=re.sub(r'^=\s+','=',v.strip())
 try:
  toks=Tokenizer(v).items
  return ''.join(t.value.upper()if t.type=='FUNC'and t.subtype=='OPEN'else t.value for t in toks)
 except Exception:return v

def table(rows,heads,regions=()):
 bounded=bounded_rows(rows,heads,regions,norm);declared=bounded is not rows;rows=bounded
 # Locate by unique semantic headers, not a fixed row or leading-column demand.
 found=[]
 for ri,row in enumerate(rows):
  h=[norm(x)for x in row]
  if all(h.count(norm(x))==1 for x in heads):found.append((ri,[h.index(norm(x))for x in heads]))
 if len(found)!=1:raise ValueError('one unique native table: '+str(heads))
 ri,ix=found[0];out=[]
 for row in rows[ri+1:]:
  raw_headers=set(map(norm,row))
  if any(set(map(norm,h))<=raw_headers and list(h)!=list(heads)for h in [['Record ID','Decision'],['Month','AUC','Buildings','Equipment','Retentions','Unrestricted cash'],['Metric','GBP000']]):break
  r=[row[i]if i<len(row)else None for i in ix]
  if all(v in ('',None)for v in r):
   if declared:continue
   break
  if r[0]in('',None):continue
  if norm(r[0])in ['record id','month','metric']and norm(r[0])!=norm(heads[0]):break
  if all(v in ('',None)for v in r[1:]):continue # one-column note, not a data record
  out.append(r)
 return out

def month(v):
 if isinstance(v,(datetime.datetime,datetime.date)):return v.strftime('%Y-%m')
 t=str(v).strip()
 for fmt in ['%Y-%m','%Y-%m-%d','%b %Y','%B %Y']:
  try:return datetime.datetime.strptime(t,fmt).strftime('%Y-%m')
  except ValueError:pass
 return t

def metric(v):
 s=norm(v)
 # Unit suffix is orthogonal to the public business-label aliases.
 s=re.sub(r"\s*(?:gbp\s*000|£000)$",'',s).strip()
 s=s.replace('closing','year-end').replace('year end','year-end').replace('minimum monthly','minimum').replace('land & buildings','land and buildings').replace('capital grant liability','deferred capital grant').replace('asset sale cash receipts','asset sale receipts')
 if s=='year-end cash (unrestricted)':s='year-end unrestricted cash'
 return s

def grade(output,logs):
 output,logs=Path(output),Path(logs);logs.mkdir(parents=True,exist_ok=True);checks=[]
 def rec(cid,sc,errors):checks.append({'criterion_id':cid,'scenario_id':sc,'passed':not errors,'detail':errors})
 for f in ['capital-return.xlsx','board-note.docx']:
  try:
   with zipfile.ZipFile(output/f)as z:
    if any('vbaproject'in x.lower()or'externalLinks/'in x for x in z.namelist()):raise ValueError('macro or external link')
  except (FileNotFoundError,zipfile.BadZipFile,ValueError)as e:rec('output_structure','baseline',[f+': '+str(e)]);return checks
 rec('output_structure','baseline',[])
 w=openpyxl.load_workbook(output/'capital-return.xlsx',data_only=False);source=json.loads((R/'source-contract.json').read_text());err=[]
 if [s for s in w.sheetnames if s in source['sheets']]!=source['sheets']:err.append('source sheet relative order or missing source sheet')
 if err:rec('source_preservation','baseline',err);return checks
 for sn,entries in source['formulas'].items():
  for a,f in entries.items():
   if formula(w[sn][a].value)!=formula(f):err.append({'sheet':sn,'cell':a,'reason':'source formula changed'})
 for sn,entries in source['labels'].items():
  for a,v in entries.items():
   if norm(w[sn][a].value)!=norm(v):err.append({'sheet':sn,'cell':a,'reason':'source label changed'})
 rec('source_preservation','baseline',err);del w
 for sc in C['scenarios']:
  truth=evaluate(C,sc);d=logs/sc;d.mkdir(exist_ok=True);ch={}
  if sc!='baseline':
   for cell,key in C['controls'].items():
    if key in C['scenarios'][sc]:
     value=C['scenarios'][sc][key];ch[cell]=to_excel(datetime.datetime.fromisoformat(value))if key=='completion'else value
  edit(output/'capital-return.xlsx',d/'before.xlsx',{'User Template':ch});recalculate(d/'before.xlsx',d/'after.xlsx',d/'native');v=openpyxl.load_workbook(d/'after.xlsx',data_only=True)
  err=[]
  for col,row in zip(COLS,truth['monthly']):
   for k,(sn,r)in MAPPING.items():
    a=v[sn][col+str(r)].value
    if not same(a,row[k]):err.append({'sheet':sn,'cell':col+str(r),'field':k,'actual':a,'expected':str(row[k])})
  rec('capital_accounting',sc,err)
  err=[]
  for sn,entries in source['closed_inputs'].items():
   for a,e in entries.items():
    if not same(v[sn][a].value,e):err.append({'sheet':sn,'cell':a,'actual':v[sn][a].value,'expected':e})
  for cell,key in C['controls'].items():
   e={**C,**C['scenarios'][sc]}[key];a=v['User Template'][cell].value
   if key=='completion':ok=isinstance(a,(datetime.datetime,datetime.date))and a.strftime('%Y-%m-%d')==e or same(a,to_excel(datetime.datetime.fromisoformat(e)))
   else:ok=same(a,e)
   if not ok:err.append({'control':cell,'actual':str(a),'expected':e})
  rec('closed_actuals_and_controls',sc,err)
  rows=list(v['User Template'].values)
  try:
   audit=table(rows,['Record ID','Decision']);got={str(a):norm(b)for a,b in audit};aliases={'included':'accepted','replaced':'superseded','not approved':'draft','cancelled':'withdrawn'};err=[]
   if len(got)!=len(audit)or set(got)!=set(truth['audit']):err.append('unique complete evidence IDs')
   for k,e in truth['audit'].items():
    if aliases.get(got.get(k),got.get(k))!=e:err.append({'record':k,'actual':got.get(k),'expected':e})
  except(ValueError,IndexError,TypeError)as e:err=[str(e)]
  rec('evidence_selection',sc,err)
  try:
   result=table(rows,['Month','AUC','Buildings','Equipment','Retentions','Unrestricted cash'],declared_regions(output/'capital-return.xlsx','User Template'));got={month(r[0]):r[1:]for r in result};err=[]
   if len(got)!=len(result)or set(got)!=set(C['months']):err.append('unique complete months')
   for r in truth['monthly']:
    a=got.get(r['month'],[])
    for i,k in enumerate(['auc','building','equipment','retention','unrestricted_cash']):
     if i>=len(a)or not same(a[i],r[k]):err.append({'month':r['month'],'field':k,'actual':a[i]if i<len(a)else None,'expected':str(r[k])})
  except(ValueError,IndexError,TypeError)as e:err=[str(e)]
  rec('monthly_handoff',sc,err)
  if sc!='baseline':rec('native_continuation',sc,[{'criterion':x['criterion_id'],'errors':x['detail']}for x in checks if x['scenario_id']==sc and not x['passed']])
 try:
  doc=Document(output/'board-note.docx');ts=[[[c.text for c in row.cells]for row in t.rows]for t in doc.tables];found=[]
  for t in ts:
   try:
    canonical=[[('GBP000'if norm(c)in ['£000','gbp 000']else c)for c in row]for row in t]
    found.append(table(canonical,['Metric','GBP000']))
   except ValueError:pass
  if len(found)!=1:raise ValueError('one native Metric/GBP000 table')
  got={metric(k):a for k,a in found[0]};truth=evaluate(C);err=[]
  if len(got)!=len(found[0]):err.append('duplicate metric')
  for k,e in truth['summary'].items():
   if not same(got.get(metric(k)),e,tol=.00050001):err.append({'metric':k,'actual':got.get(metric(k)),'expected':str(e)})
  rec('word_handoff','baseline',err)
 except (ValueError,KeyError,TypeError,IndexError,zipfile.BadZipFile)as e:rec('word_handoff','baseline',[str(e)])
 return checks
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--output',default='/workspace/output');ap.add_argument('--logs',default='/logs/verifier');a=ap.parse_args();l=Path(a.logs);l.mkdir(parents=True,exist_ok=True)
 try:
  checks=grade(a.output,l);reward=int(all(x['passed']for x in checks));obj={'status':'scored','reward':reward,'final_reward':reward,'checks':checks}
 except (FileNotFoundError,ValueError,KeyError,TypeError,IndexError,zipfile.BadZipFile)as e:obj={'status':'scored','reward':0,'final_reward':0,'checks':[{'criterion_id':'output_structure','scenario_id':'baseline','passed':False,'detail':[str(e)]}]}
 except Exception as e:obj={'status':'infrastructure_error','reward':None,'final_reward':None,'error':str(e)};(l/'exception.log').write_text(traceback.format_exc())
 (l/'machine_result.json').write_text(json.dumps(obj,indent=2,default=str)+'\n')
 if obj['reward']is None:raise SystemExit(2)
 (l/'reward.txt').write_text(str(obj['reward']));print(obj['status'],obj['reward'])
