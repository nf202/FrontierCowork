#!/usr/bin/env python3
"""Mechanical diagnostics ONLY. Independent professional/native/visual gates stay pending.
Does not launch submitted code; runner must isolate and supervise optional replay commands.
"""
import argparse,csv,json,math,zipfile,xml.etree.ElementTree as E
from pathlib import Path
import independent_core as gold

N={'o':'urn:oasis:names:tc:opendocument:xmlns:office:1.0','t':'urn:oasis:names:tc:opendocument:xmlns:table:1.0'}
T='{'+N['t']+'}';O='{'+N['o']+'}'
def native(path):
 with zipfile.ZipFile(path) as z:
  if z.testzip():raise ValueError('damaged zip')
  for n in z.namelist():
   if n.endswith('.xml'):E.fromstring(z.read(n))
  return E.fromstring(z.read('content.xml'))
def semantic_table(root,name):
 tab=next(t for t in root.findall('.//t:table',N) if t.get(T+'name')==name)
 # Normal ODF save can alter style/repetition serialization; compare expanded logical content.
 rows=[]
 for row in tab.findall('t:table-row',N):
  vals=[]
  for c in row:
   if c.tag not in [T+'table-cell',T+'covered-table-cell']:continue
   s=(' '.join(''.join(c.itertext()).split()),c.get(O+'value'),c.get(T+'formula'))
   rep=int(c.get(T+'number-columns-repeated','1'))
   if s==('',None,None):
    if rep>1000:continue
   vals.extend([s]*min(rep,1000))
  while vals and vals[-1]==('',None,None):vals.pop()
  if vals:rows.extend([vals]*min(int(row.get(T+'number-rows-repeated','1')),1000))
 return rows

def diagnose(inp,out,stage):
 assertions=[];queue=[]
 def add(id,ok,expected,observed):assertions.append(dict(assertion_id=id,passed=ok,expected=expected,observed=observed,required=True))
 for f in ['category_results.csv','industry_decomposition.csv','reconciliation.csv','scope_audit.csv','source_column_audit.csv','evidence.csv','analysis.py','run_manifest.json']:
  add('file.'+f,(out/f).is_file(),'present', 'present' if (out/f).is_file() else 'missing')
 add('file.native_workbook',any((out/f).is_file() for f in ['research.ods','research.xlsx']),'editable ODS/XLSX','found' if any((out/f).is_file() for f in ['research.ods','research.xlsx']) else 'missing')
 add('file.native_report',any((out/f).is_file() for f in ['report.odt','report.docx']),'editable ODT/DOCX','found' if any((out/f).is_file() for f in ['report.odt','report.docx']) else 'missing')
 add('file.figure',any((out/f).is_file() for f in ['figure.svg','figure.png']),'figure','found' if any((out/f).is_file() for f in ['figure.svg','figure.png']) else 'missing')
 if not all(x['passed'] for x in assertions):return result(assertions,queue)
 try:
  for f in ['research.ods','report.odt']:
   if (out/f).is_file():native(out/f)
  for f in ['research.xlsx','report.docx']:
   if (out/f).is_file():
    with zipfile.ZipFile(out/f) as z:
     for n in z.namelist():
      if n.endswith('.xml'):E.fromstring(z.read(n))
  add('native.zip_xml',True,'well formed packages','XML parsed; not proof of Office reopening')
 except Exception as ex:add('native.zip_xml',False,'well formed packages',str(ex))
 if (out/'research.ods').exists():
  try:
   # This is a diagnostic; equivalent relayout or conversion goes to review, never hidden byte veto.
   same=semantic_table(native(inp/'waste.ods'),'Notes')==semantic_table(native(out/'research.ods'),'Notes')
   if not same:queue.append('Notes semantic preservation requires review (relayout/conversion allowed)')
  except Exception as ex:queue.append('Notes location changed: review equivalent supplied source linkage: '+str(ex))
 try:eng,uk,cats,cr,ir,rr,selected,ss,col=gold.compute(inp)
 except Exception as ex:return {'status':'infrastructure_incomplete','strict_pass':None,'technical_pass':None,'error':str(ex)}
 expected=[('category_results.csv',cr,['ewc_code','geography']),('industry_decomposition.csv',ir,['ewc_code','geography','nace_code']),('reconciliation.csv',rr,['year','nace_code','geography']),('source_column_audit.csv',gold.source_column_rows(eng,uk,cats),['year','geography','ewc_code']),('scope_audit.csv',gold.scope_rows(),['year'])]
 for f,rows,keys in expected:
  try:
   actual=list(csv.DictReader((out/f).open()));index={tuple(r[k] for k in keys):r for r in actual}
   expkeys={tuple(str(r[k]) for k in keys) for r in rows};add(f+'.keys',len(index)==len(actual) and set(index)==expkeys,sorted(expkeys),sorted(index))
   failures=[];numeric=0
   for exp in rows:
    key=tuple(str(exp[k]) for k in keys);got=index.get(key)
    if got is None:continue
    for k,v in exp.items():
     if k in keys or k in ['reason','nace_description','ewc_description']:continue
     if k=='status':
      if not got.get(k):failures.append([key,k,'nonempty status',got.get(k)])
      elif got[k]!=v:queue.append(f'{f} {key} status {got[k]} vs {v}: adjudicate semantics')
      continue
     if v is None:
      if got.get(k,'')!='':failures.append([key,k,None,got.get(k)])
     elif isinstance(v,bool):
      if got.get(k,'').lower() not in (str(v).lower(),'1' if v else '0'):failures.append([key,k,v,got.get(k)])
     elif isinstance(v,(float,int)):
      numeric+=1
      try:x=float(got[k]);ok=math.isfinite(x) and abs(x-v)<= (0.01 if k.endswith('_t') else 1e-5 if 'residual_pp' in k else 1e-6)
      except (KeyError,TypeError,ValueError):ok=False
      if not ok:failures.append([key,k,v,got.get(k)])
     elif k in ['aggregate_direction','standardized_direction','joint_status']:
      if got.get(k)!=v:queue.append(f'{f} {key} {k}: {got.get(k)} needs semantic review against {v}')
   add(f+'.values',not failures,{'numeric_count':numeric,'tolerances':'legacy unchanged'},failures[:30] if failures else 'numeric/null/boolean fields agree')
  except Exception as ex:add(f+'.parse',False,'parseable documented interface',str(ex))
 # New comparisons deliberately conditional; defensible refusal is professional review, not failure.
 if stage=='revision':
  if (out/'latest_comparison.csv').exists():
   try:
    exp=independent_latest(inp,selected);got=list(csv.DictReader((out/'latest_comparison.csv').open()));bad=[]
    for r in got:
     key=r['ewc_code'];er=exp.get(key)
     if r.get('geography')!='England' or r.get('start_year')!='2020' or r.get('end_year')!='2024':bad.append([key,'scope mismatch'])
     if er:
      for k,v in er.items():
       if v is None:
        if r.get(k,'')!='':bad.append([key,k,'expected unknown'])
       else:
        try:ok=abs(float(r[k])-v)<=(0.01 if k.endswith('_t') else 1e-6)
        except (ValueError,KeyError):ok=False
        if not ok:bad.append([key,k,v,r.get(k)])
    add('latest.supplied_values',not bad,'same native England endpoint values',bad or 'agree')
   except Exception as ex:add('latest.parse',False,'valid comparison',str(ex))
  else:queue.append('No latest numeric CSV: review justified refusal or equivalent native worksheet; not automatic failure')
 queue += ['Professional claim/evidence/action ledger review, including any equivalent embedded ledger','Actual draft-to-final response with trusted event receipt','Native application reopen/recalculate; editable formulas and source value preservation','Visual review of actual rendered charts and report; no byte-change requirement','Cross-resource propagation under supervised native-value and missingness changes']
 return result(assertions,queue)

def independent_latest(inp,contrast):
 # Independent Decimal path: ODS XML only; not imported from candidate solution.
 from decimal import Decimal
 import re
 root=native(inp/'waste.ods');tab=next(t for t in root.findall('.//t:table',N) if t.get(T+'name')=='Waste_Gen_Eng_2010_to_2024');data={}
 for row in tab.findall('t:table-row',N):
  cc=[]
  for c in row:
   if c.tag in [T+'table-cell',T+'covered-table-cell']:cc += [c]*min(int(c.get(T+'number-columns-repeated','1')),max(0,22-len(cc)))
  if len(cc)<22:continue
  txt=lambda c:' '.join(''.join(c.itertext()).split());m=re.fullmatch(r'(2020|2024)(?:\([a-z]\))?',txt(cc[0]))
  if not m or txt(cc[3])!='Total' or txt(cc[1])=='Total':continue
  vv=[]
  for c in cc[4:21]:
   try:v=Decimal(c.get(O+'value'))
   except Exception:v=None
   if v is not None and (not v.is_finite() or v<0 or txt(c)=='z'):v=None
   vv.append(v)
  data[int(m.group(1)),txt(cc[1])]=vv
 ret={}
 for c in ['10.1']+([contrast] if contrast else []):
  d={}
  for y in [2020,2024]:
   leaves=[v for (yy,cc),vs in data.items() if yy==y for v in vs];vs=data[y,c]
   mass=sum(vs) if all(v is not None for v in vs) else None;total=sum(leaves) if all(v is not None for v in leaves) else None
   d['mass_'+str(y)+'_t']=mass;d['total_'+str(y)+'_t']=total;d['share_'+str(y)+'_pct']=100*mass/total if mass is not None and total is not None and total>0 else None
  d['change_pp']=d['share_2024_pct']-d['share_2020_pct'] if d['share_2024_pct'] is not None and d['share_2020_pct'] is not None else None
  ret[c]={k:float(v) if v is not None else None for k,v in d.items()}
 return ret

def result(assertions,queue):
 return {'status':'offline_mechanical_diagnostic','technical_pass':all(x['passed'] for x in assertions),'strict_pass':None,'partial_score':sum(x['passed'] for x in assertions)/len(assertions),'assertions':assertions,'independent_review_queue':queue,'native_application_execution':'pending','professional_visual_decision':'pending'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--input-dir',required=True);p.add_argument('--output-dir',required=True);p.add_argument('--stage',choices=['draft','revision'],default='revision');p.add_argument('--result',required=True);a=p.parse_args();r=diagnose(Path(a.input_dir),Path(a.output_dir),a.stage);Path(a.result).parent.mkdir(parents=True,exist_ok=True);Path(a.result).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:r.get(k) for k in ['status','technical_pass','strict_pass']}))
