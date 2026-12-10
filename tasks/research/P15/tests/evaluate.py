"""Technical diagnostics only. No prose keyword grade and no hidden fixed-cell grade.
Independent adjudication must inspect formulas, scope, claims and replay.
"""
from pathlib import Path
import json,os,re,subprocess
from openpyxl import load_workbook
from docx import Document
out=Path(os.environ.get('OUT_DIR','/work/out'));log=Path(os.environ.get('VERIFIER_LOG_DIR','/logs/verifier'));log.mkdir(parents=True,exist_ok=True)
checks=[]
def add(k,p,o,e):checks.append(dict(assertion_id=k,passed=bool(p),observed=o,expected=e))
try:
 wf=load_workbook(out/'bridge.xlsx',data_only=False);wv=load_workbook(out/'bridge.xlsx',data_only=True)
 formulas=[f'{s.title}!{c.coordinate}' for s in wf for row in s for c in row if c.data_type=='f']
 errors=[f'{s.title}!{c.coordinate}: {c.value}' for s in wv for row in s for c in row if c.data_type=='e']
 add('editable_workbook',bool(wf.sheetnames),wf.sheetnames,'Openable native workbook; equivalent layouts accepted')
 add('calculation_structure',bool(formulas) and not errors,{'formula_count':len(formulas),'cached_errors':errors},'Linked native formulas without cached errors; dependencies assessed by native probe and review')
except Exception as e:wf=None;add('editable_workbook',False,type(e).__name__,'Openable native workbook')
try:
 d=Document(out/'research.docx');texts=[p.text for p in d.paragraphs]+[c.text for t in d.tables for r in t.rows for c in r.cells];text='\n'.join(texts)
 add('editable_report',bool(text.strip()),{'tables':len(d.tables),'paragraphs':len(d.paragraphs)},'Native readable report; content quality separately adjudicated')
 # Recognise ordinary A1 locators, including sheet names with spaces; no minimum citation count gate.
 cited=[];unresolved=[]
 if wf:
  for sn in wf.sheetnames:
   for m in re.finditer(re.escape(sn)+r"'?\s*!\s*\$?([A-Z]{1,3})\$?(\d+)",text):
    cell=m.group(1)+m.group(2);exists=(1<=int(m.group(2))<=wf[sn].max_row and 1<=wf[sn][cell].column<=wf[sn].max_column)
    (cited if exists else unresolved).append(sn+'!'+cell)
 add('real_cell_references',bool(cited) and not unresolved,{'resolved':sorted(set(cited)),'unresolved':sorted(set(unresolved))},'Real in-sheet locators, including deliberately blank current input cells; semantic correctness and equivalent styles require review')
except Exception as e:add('editable_report',False,type(e).__name__,'Openable native report')
try:
 import fitz
 pdf=fitz.open(out/'research.pdf');lens=[len(p.get_text().strip()) for p in pdf]
 add('readable_pdf',len(pdf)>0 and all(n>0 for n in lens),{'pages':len(pdf),'text_lengths':lens},'Readable PDF; clipping/consistency are visual and scientific review items')
except Exception as e:add('readable_pdf',False,type(e).__name__,'Openable PDF')
add('refresh_handoff',(out/'refresh.py').is_file() and (out/'handoff.md').is_file(),{'refresh':(out/'refresh.py').is_file(),'handoff':(out/'handoff.md').is_file()},'Local refresh entry and handoff; correctness requires actual controlled replay')
passed=all(x['passed'] for x in checks)
result=dict(status='pending_independent_business_and_visual_review',technical_diagnostic=int(passed),technical_partial_score=sum(x['passed'] for x in checks)/max(1,len(checks)),strict_pass=None,assertions=checks,scientific={'status':'pending','score':None},visual={'status':'pending','score':None},replay={'status':'required_in_independent_review','contract':'2016-17 Financial Review Capital DEL current input=4000 GBPm and blank; native recalc/reopen and refresh; inspect direction, amounts, uncertainty and protected originals'},limitations='Diagnostics do not certify financial claims. Native and controlled replay evidence must accompany rubric review. No fixed layout, wording, unit, row order, or uniquely identified new-investment rate is an acceptance target.')
(log/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');(log/'reward.json').write_text(json.dumps({'technical_diagnostic':int(passed)})+'\n')
print(json.dumps({'technical_diagnostic':int(passed),'strict_pass':None,'failed':[x['assertion_id'] for x in checks if not x['passed']]}))
