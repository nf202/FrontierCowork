from pathlib import Path
import csv,json,hashlib,math,sys,subprocess
from openpyxl import load_workbook
H=Path(__file__).resolve().parent;R=H.parent;E=Path(sys.argv[1]) if len(sys.argv)>1 else R/'native-v4';tag=sys.argv[2] if len(sys.argv)>2 else 'native-v4';cand=Path('bench/business-real50-v2/construction/candidates/root016-portfolio-ready-v4/CB-R2-016')
C=['Fresh','Milk','Grocery','Frozen','Detergents_Paper','Delicassen'];src=cand/'public/input/source.csv'
with src.open() as f:rows=[{k:int(v) for k,v in r.items()} for r in csv.DictReader(f)]
expected={r['source_row']:r for r in rows};checks=[];bindings={};pdfs=[]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def ck(n,v,detail=None):checks.append({'name':n,'passed':bool(v),'detail':detail})
def near(a,b):
 try:return math.isclose(float(a),b,rel_tol=1e-10,abs_tol=1e-8)
 except:return False
initial=load_workbook(cand/'public/input/analysis.xlsx',data_only=True)
protected={str(row[0]):row[-1] for row in list(initial['Evidence'].values)[1:] if row[-1]}
for mode in ['author','reset']:
 for st in [1,2,3]:
  o=next(E.glob(f'episodes/CB-R2-016-{mode}/jobs/*/*/steps/stage-{st:02}/artifacts/workspace/output'));w=load_workbook(o/'analysis.xlsx',data_only=True);wf=load_workbook(o/'analysis.xlsx',data_only=False);th=.5 if st==1 else .65;scope='2' if st==3 else 'all'
  for n in ['analysis.xlsx','handoff.md','dashboard.pdf','dashboard.png']:bindings[str(o/n)]=sha(o/n)
  vals=list(w['Evidence'].values);header=['source_row','Channel','Region',*C,'annual_total','largest_share','concentration_flag','display_selected','review_note'];ck('header',list(vals[0])[:len(header)]==header)
  evidence={int(r[0]):dict(zip(header,r)) for r in vals[1:] if r[0] is not None};ck('keys',len(evidence)==440 and set(evidence)==set(expected))
  flags=selected=0
  for key,srcrow in expected.items():
   er=evidence[key]
   for f,v in srcrow.items():ck(f'{mode}/{st}/primitive/{key}/{f}',er[f]==v)
   total=sum(srcrow[c] for c in C);share=max(srcrow[c] for c in C)/total if total else 0;flag=int(share>=th);sel=int(scope=='all' or str(srcrow['Region'])==scope);flags+=flag;selected+=sel
   for f,v in [('annual_total',total),('largest_share',share),('concentration_flag',flag),('display_selected',sel)]:ck(f'{mode}/{st}/derived/{key}/{f}',near(er[f],v))
   if str(key) in protected:
    wanted_note='Human owner: hold prior interpretation until source-linked reconciliation; preserve this decision.' if st>=2 and key==2 else protected[str(key)]
    ck('preserve_keyed_note',er['review_note']==wanted_note)
  ck('policy',near(w['Policy']['B2'].value,th) and str(w['Policy']['B3'].value)==scope)
  summary=list(w['Summary'].values);ck('summary_flags',w['Summary']['F1'].value==flags);ck('summary_selected',w['Summary']['F2'].value==selected)
  totals={c:sum(r[c] for r in rows) for c in C};chosen={c:sum(r[c] for r in rows if scope=='all' or str(r['Region'])==scope) for c in C}
  for r in summary[1:7]:ck('summary_categories',r[1]==totals[r[0]] and r[2]==chosen[r[0]])
  for cell in ['B1','B2']:ck('initial_review',w['Review'][cell].value==initial['Review'][cell].value)
  if st>=2:
   ck('human_review','Human handoff: keep the prior work and verify only affected downstream resources.'==w['Review']['B3'].value)
   ck('human_dashboard','Reviewer: retain full source totals while changing only the display scope.'==w['Dashboard']['A5'].value)
  ck('source_audit',w['SourceAudit']['B1'].value==440 and w['SourceAudit']['B2'].value==sum(r['Fresh'] for r in rows))
  ck('source_audit_boundary',w['SourceAudit']['B3'].value==initial['SourceAudit']['B3'].value)
  ck('native_charts',len(wf['Dashboard']._charts)==2)
  # Non-banded annual totals are source derived; independent five-band check.
  bands=[(0,10000),(10000,25000),(25000,50000),(50000,100000),(100000,float('inf'))]
  for i,(lo,hi) in enumerate(bands,18):
   pop=[r for r in rows if lo<=sum(r[c] for c in C)<hi];sel=[r for r in pop if scope=='all' or str(r['Region'])==scope]
   ck('distribution_band',w['Dashboard'].cell(i,2).value==len(pop) and w['Dashboard'].cell(i,3).value==len(sel))
  from pypdf import PdfReader
  pdf=PdfReader(o/'dashboard.pdf');pages=len(pdf.pages);box=pdf.pages[0].mediabox;size=[float(box.width),float(box.height)]
  ck('submitted_pdf_single_page',pages==1);ck('submitted_pdf_A3_landscape',abs(size[0]-1190.55)<1.5 and abs(size[1]-841.89)<1.5)
  pdfs.append({'mode':mode,'stage':st,'pages':pages,'page_size':size,'pdf_sha256':sha(o/'dashboard.pdf'),'png_sha256':sha(o/'dashboard.png')})
report={'status':'pass' if all(x['passed'] for x in checks) else 'needs_review','checks':len(checks),'failed':[x for x in checks if not x['passed']],'evidence_sha256':bindings,'pdfs':pdfs,'scope':'Independent raw-source arithmetic and first-three-stage native workbook/preservation/PDF shape only. Visual semantic observation separately recorded.','model_calls':0}
(H/f'{tag}-base3-review.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['status','checks','failed']},indent=2))
