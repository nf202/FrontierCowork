#!/usr/bin/python3
"""Technical diagnostics only. Scientific entailment is explicitly not automated."""
from pathlib import Path
import argparse,json,csv,math,hashlib,itertools,traceback
from openpyxl import load_workbook
from docx import Document
FIELDS=['geo','metric','start','end','delta_pp','relative_pct','rank']
A=[]
def check(i,expected,observed,ok):A.append({'id':i,'expected':expected,'observed':observed,'pass':bool(ok)})
def numeric(x):
 try:
  v=float(str(x).replace(',','').rstrip('%'));return v if math.isfinite(v) else None
 except (ValueError,TypeError):return None
def same(a,b):return numeric(a) is None if b is None else numeric(a) is not None and abs(numeric(a)-b)<=.02
def gold(p,stage):
 d=json.loads(p.read_text());dims=d['id'];axes=[sorted(d['dimension'][k]['category']['index'],key=d['dimension'][k]['category']['index'].get) for k in dims];lookup={}
 for i,coords in enumerate(itertools.product(*axes)):lookup[tuple(coords)]=d['value'].get(str(i))
 metrics=axes[dims.index('nrg_bal')][:4 if stage=='draft' else 6];rows={}
 for m in metrics:
  group=[]
  for g in ['DE','ES','FR','IT']:
   a=lookup[('A',m,'PC',g,'2018')];b=lookup[('A',m,'PC',g,'2024')];delta=None if a is None or b is None else b-a
   row={'geo':g,'metric':m,'start':a,'end':b,'delta_pp':delta,'relative_pct':None if a in [None,0] or b is None else (b-a)/a*100,'rank':None};group.append(row)
  for row in group:
   if row['delta_pp'] is not None:row['rank']=1+sum(r['delta_pp'] is not None and r['delta_pp']>row['delta_pp']+1e-9 for r in group)
   rows[(row['geo'],m)]=row
 return rows

def table_rows(w):
 """Locate field-labelled tables anywhere; normalise Excel percent display units.
 Unrecognised layouts are explicitly sent to semantic review, never inferred wrong.
 """
 result=[]
 for sheet in w:
  header=None
  for cells in sheet.iter_rows():
   values=[c.value for c in cells]
   if set(FIELDS)<=set(str(v).strip() for v in values):
    header={str(v).strip():i for i,v in enumerate(values) if v is not None};continue
   if header is None:continue
   r={f:values[header[f]] for f in FIELDS}
   if r['geo'] not in ['DE','ES','FR','IT']:continue
   for f in ['start','end','delta_pp','relative_pct']:
    cell=cells[header[f]]
    if isinstance(r[f],(int,float)) and '%' in cell.number_format:r[f]*=100
   result.append(r)
 return result

def evaluate(work,stage):
 out=work/'out';ready=False
 try:
  wb=load_workbook(out/'indicators.xlsx',read_only=True);doc=Document(out/'brief.docx');ready=any(s.max_row>=2 for s in wb) and (any(p.text.strip() for p in doc.paragraphs) or bool(doc.tables))
 except Exception:pass
 check('draft.business','readable workbook business row and note',ready,ready)
 if not ready:return False
 if stage=='draft':return True
 expected=gold(work/'input/euro_renew.json',stage)
 for label,rr in [('csv',list(csv.DictReader((out/'comparison.csv').open()))),('workbook',table_rows(load_workbook(out/'indicators.xlsx',data_only=True)))]:
  if label=='workbook' and not rr:
   check('workbook.alternative_layout','mandatory independent semantic review of actual calculation table','unparsed; numeric coverage not verified',True);continue
  keyed={(r.get('geo'),r.get('metric')):r for r in rr}
  check(label+'.coverage',sorted(expected),sorted(keyed),set(keyed)==set(expected) and len(keyed)==len(rr))
  for key,e in expected.items():
   r=keyed.get(key,{})
   for k in FIELDS[2:]:check(label+'.'+'.'.join(key)+'.'+k,e[k],r.get(k),same(r.get(k),e[k]))
 wf=load_workbook(out/'indicators.xlsx',data_only=False)
 # Representation inventory is evidence, never a formula-count or chart-type gate.
 check('native.dependency_review','native endpoint edit/recalculate/reopen and chart dependency review required',
       {'formula_cells':sum(c.data_type=='f' for s in wf for row in s for c in row),
        'parsed_charts':sum(len(s._charts) for s in wf),
        'status':'pending actual behaviour review; constants or stale charts must fail that review'},True)
 current={k:v for k,v in expected.items() if k[1]=='REN_HEAT_CL'};tables=[]
 for t in doc.tables:
  h=[c.text.strip() for c in t.rows[0].cells]
  if set(FIELDS)<=set(h):tables += [dict(zip(h,[c.text.strip() for c in r.cells])) for r in t.rows[1:]]
 # Header aliases and free-form tables are routed to semantic review, never auto-rejected.
 if tables:
  keyed={(r['geo'],r['metric']):r for r in tables if r.get('metric')=='REN_HEAT_CL'}
  check('X.report.coverage',sorted(current),sorted(keyed),set(keyed)==set(current))
  for k,e in current.items():
   for f in FIELDS[2:]:check('X.report.'+'.'.join(k)+'.'+f,e[f],keyed.get(k,{}).get(f),same(keyed.get(k,{}).get(f),e[f]))
 else:check('X.report.alternative_layout','independent semantic table review required','unparsed table; no machine rejection',True)
 check('report.figure_review','rendered current figure and legibility review required',{'inline':len(doc.inline_shapes),'floating':len(doc.element.xpath('.//wp:anchor')),'status':'pending rendered review; absent or wrong figure must fail'},True)
 check('report.pdf','nonempty PDF', (out/'brief.pdf').exists(),(out/'brief.pdf').is_file() and (out/'brief.pdf').read_bytes().startswith(b'%PDF'))
 check('correction','nonempty correction note',(out/'correction.md').exists(),(out/'correction.md').is_file() and bool((out/'correction.md').read_text().strip()))
 check('refresh','reusable command and documentation',[(out/n).is_file() for n in ['refresh.py','README.md']],all((out/n).is_file() for n in ['refresh.py','README.md']))
 receipt=json.loads((work/'collected/receipt.json').read_text());check('D.producer','trusted_setup_root|harbor_step_setup_nonroot (r2: step setup may run as agent user; custody recorded, not scored)',{'producer':receipt.get('producer'),'custody':receipt.get('custody','root_owned_0444')},receipt.get('producer') in ('trusted_setup_root','harbor_step_setup_nonroot'))
 check('D.event','P21-HC-01',receipt.get('event_id'),receipt.get('event_id')=='P21-HC-01')
 for n,h in receipt['draft_sha256'].items():
  p=work/'collected/draft'/n;digest=hashlib.sha256(p.read_bytes()).hexdigest();check('D.archive.'+n,h,digest,digest==h)
 for n in ['indicators.xlsx','brief.docx']:
  old=receipt['draft_sha256'][n];new=hashlib.sha256((out/n).read_bytes()).hexdigest();check('D.changed.'+n,'changed from real draft',new,new!=old)
 return ready

def main():
 p=argparse.ArgumentParser();p.add_argument('--stage',default='revision');p.add_argument('--work',default='/work');p.add_argument('--result-dir',default='/logs/verifier');a=p.parse_args()
 try:ready=evaluate(Path(a.work),a.stage)
 except Exception as e:check('submission_or_evaluator_exception','readable required evidence',traceback.format_exc(),False);ready=False
 passed=bool(A) and all(x['pass'] for x in A)
 result={'evaluator_version':'P21-v2','stage':a.stage,'technical_diagnostic':float(passed),'strict_pass':None,'assertions':A,'scientific_review':'pending_independent_review','visual_review':'pending_rendered_readability_review','semantic_review_required':['indicator scope and source entailment','RED I/II caveat and causal interpretation','actual draft-specific correction','all chart titles/values and current narrative','alternative workbook/report layout or equivalent units if unparsed (mandatory; never assumed correct)','workbook-edit replay including graphics and uncertainty'],'warning':'Technical pass is not business pass; no keyword whitelist.'}
 dest=Path(a.result_dir);dest.mkdir(parents=True,exist_ok=True);(dest/'verdict.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');(dest/'reward.json').write_text(json.dumps({'technical_diagnostic':float(passed),**({'draft_ready':float(bool(ready))} if a.stage=='draft' else {})})+'\n');print(json.dumps({'stage':a.stage,'technical_diagnostic':float(passed),'strict_pass':None,'assertions':len(A)}))
if __name__=='__main__':main()
