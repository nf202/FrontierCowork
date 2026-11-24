"""OOXML diagnostics only; professional/visual/equivalence/runtime review pending."""
from pathlib import Path
import argparse,json,zipfile,xml.etree.ElementTree as E,hashlib
S='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
def examine(out,phase='revision'):
 out=Path(out);checks=[];inventory={};texts={};errors=[]
 for name in ['research.xlsx','research_note.docx']:
  p=out/name;item={'assertion_id':'native.'+name,'checker':'ooxml.structure','required':True,'weight':1,'evidence':str(p),'passed':False}
  try:
   if p.is_symlink():raise ValueError('actual file required')
   with zipfile.ZipFile(p) as z:
    if z.testzip():raise ValueError('corrupt ZIP')
    for n in z.namelist():
     if n.endswith(('.xml','.rels')):E.fromstring(z.read(n))
    if name.endswith('xlsx'):
     book=E.fromstring(z.read('xl/workbook.xml'));cells=[];formulas=[];cell_errors=[]
     for n in z.namelist():
      if n.startswith('xl/worksheets/sheet') and n.endswith('.xml'):
       for c in E.fromstring(z.read(n)).iter('{'+S+'}c'):
        v=c.find('{'+S+'}v');f=c.find('{'+S+'}f')
        if f is not None:formulas.append({'member':n,'cell':c.get('r'),'formula':f.text,'cache':None if v is None else v.text})
        if c.get('t')=='e':cell_errors.append({'member':n,'cell':c.get('r'),'error':None if v is None else v.text})
        cells.extend(t.text for t in c.iter('{'+S+'}t') if t.text)
        if v is not None and v.text:cells.append(v.text)
     if not cells:raise ValueError('empty workbook')
     inventory[name]={'sheets':[x.get('name') for x in book.iter('{'+S+'}sheet')],'formulas':formulas,'cell_errors':cell_errors}
     texts[name]=cells
     checks.append({'assertion_id':'spreadsheet.errors','checker':'ooxml.error_cells','required':True,'weight':1,'evidence':cell_errors,'passed':not cell_errors})
    else:
     r=E.fromstring(z.read('word/document.xml'));text='\n'.join(x.text for x in r.iter('{'+W+'}t') if x.text)
     if not text.strip():raise ValueError('empty note')
     urls=[]
     if 'word/_rels/document.xml.rels' in z.namelist():urls=[x.get('Target') for x in E.fromstring(z.read('word/_rels/document.xml.rels')) if x.get('TargetMode')=='External']
     inventory[name]={'paragraphs':sum(1 for _ in r.iter('{'+W+'}p')),'tables':sum(1 for _ in r.iter('{'+W+'}tbl')),'external_targets':urls};texts[name]=text
   item['passed']=True;item['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
  except (OSError,ValueError,KeyError,zipfile.BadZipFile,E.ParseError) as e:item['error']=str(e);errors.append(name+': '+str(e))
  checks.append(item)
 queue=[{'assertion_id':x,'status':'pending','checker':'independent_semantic_review','required':True,'weight':1} for x in ['scope_evidence','service_interfaces','fees_stage_conditions','delivery_and_capability','dynamic_cross_resource','office_usability']]
 return {'phase':phase,'technical_diagnostic':all(x['passed'] for x in checks),'draft_ready':all(x['passed'] for x in checks if x['assertion_id'].startswith('native.')),'strict_pass':None,'partial_score':None,'professional_status':'pending','visual_status':'pending','runtime_validity':'pending','assertions':checks,'semantic_review_queue':queue,'inventory':inventory,'extracted_content':texts,'errors':errors,'limits':'No source, fee, role, business, visual or D/X correctness inferred from structure. No sheet-name, text-length, exact-byte or citation-whitelist gate. All equivalent representations receive independent review.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--report-dir',type=Path,required=True);p.add_argument('--phase',choices=['draft','revision'],default='revision');a=p.parse_args();r=examine(a.out,a.phase);a.report_dir.mkdir(parents=True,exist_ok=True)
 (a.report_dir/'verdict.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
 (a.report_dir/'reward.json').write_text(json.dumps({'draft_ready':float(r['draft_ready'])} if a.phase=='draft' else {'technical_diagnostic':float(r['technical_diagnostic'])}))
 print(json.dumps({k:r[k] for k in ['phase','technical_diagnostic','draft_ready','strict_pass']}))
