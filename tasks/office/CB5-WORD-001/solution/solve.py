"""Private author controls. No verifier or oracle is imported."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as ET
from copy import deepcopy
import os,subprocess,sys,re,shutil
HERE=Path(__file__).parent;OUT=Path(os.environ.get('CB_OUTPUT','/workspace/output'));SRC=Path(os.environ.get('CB_SOURCE',str(HERE/'source.docx')));OUT.mkdir(parents=True,exist_ok=True)
subprocess.run([sys.executable,str(HERE/'build_reference.py')],check=True,env={**os.environ,'CB_SOURCE':str(SRC),'CB_OUTPUT':str(OUT)})
control=os.environ.get('CB_CONTROL','reference');file=OUT/'review-edition.docx'
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';NS={'w':W};q=lambda s:'{'+W+'}'+s
with ZipFile(file)as z:parts={n:z.read(n)for n in z.namelist()}
r=ET.fromstring(parts['word/document.xml']);body=r.find('w:body',NS)
plain=lambda n:''.join(n.xpath('.//w:t/text()',namespaces=NS))
def head(subject):return [p for p in body.findall('w:p',NS)if subject in plain(p)and len(plain(p))<100][-1]
def write():
 parts['word/document.xml']=ET.tostring(r,xml_declaration=True,encoding='UTF-8',standalone=True)
 with ZipFile(file,'w',ZIP_DEFLATED)as z:
  for n,b in parts.items():z.writestr(n,b)
def replace_all_fields(n):
 # Remove field instructions/markers but retain visible cache as static text.
 for x in list(n.iter()):
  if x.tag in(q('instrText'),q('fldChar')):x.getparent().remove(x)
  elif x.tag==q('fldSimple'):
   par=x.getparent();i=par.index(x)
   for ch in list(x):par.insert(i,deepcopy(ch));i+=1
   par.remove(x)
if control=='missing_output':(OUT/'handoff.docx').unlink()
elif control=='dangling_reference':
 n=next(n for n in r.findall('.//w:instrText',NS)if (n.text or'').strip().startswith('REF '));n.text=' REF DefinitelyMissingAnchor \\h ';write()
elif control=='unchanged':shutil.copyfile(SRC,file)
elif control=='equivalent_valid':
 # Different bookmark identifiers, text-run segmentation and handoff columns.
 names={n.get(q('name')):'Alias_'+str(i)for i,n in enumerate(r.findall('.//w:bookmarkStart',NS))}
 for n in r.iter():
  if n.tag==q('bookmarkStart'):n.set(q('name'),names[n.get(q('name'))])
  for att in(q('anchor'),q('instr')):
   val=n.get(att)
   if val:
    for old,new in names.items():val=re.sub(r'(?<!\w)'+re.escape(old)+r'(?!\w)',new,val)
    n.set(att,val)
  if n.tag==q('instrText')and n.text:
   for old,new in names.items():n.text=re.sub(r'(?<!\w)'+re.escape(old)+r'(?!\w)',new,n.text)
 for t in list(r.findall('.//w:t',NS)):
  if t.text and len(t.text)>16 and t.getparent().tag==q('r'):
   run=t.getparent();v=t.text;new=deepcopy(run);k=len(v)//2;t.text=v[:k];new.find('w:t',NS).text=v[k:];t.set('{http://www.w3.org/XML/1998/namespace}space','preserve');new.find('w:t',NS).set('{http://www.w3.org/XML/1998/namespace}space','preserve');run.addnext(new)
 from docx import Document
 h=Document(OUT/'handoff.docx');tab=h.tables[-1]
 for row in tab.rows:
  cells=row.cells;vals=[c.text for c in cells]
  for c,v in zip(cells,[vals[2],vals[0],vals[1]]):c.text=v
 h.save(OUT/'handoff.docx');write()
elif control in('frontmatter_helper_valid','helper_masks_missing_reference'):
 notice=next(p for p in body.findall('w:p',NS)if 'Internal technical review copy'in plain(p))
 run=ET.SubElement(notice,q('r'));ET.SubElement(run,q('t')).text=' — Specification is Annex '
 f=ET.SubElement(notice,q('fldSimple'),{q('instr'):' REF CB_Annex2_Number \\h '});run=ET.SubElement(f,q('r'));ET.SubElement(run,q('t')).text='2'
 if control=='helper_masks_missing_reference':
  # The added helper cannot excuse losing an original protected live REF.
  original=next(n for n in r.findall('.//w:fldSimple',NS)if n is not f and n.get(q('instr'),'').strip().startswith('REF '))
  f.set(q('instr'),original.get(q('instr')));f.find('.//w:t',NS).text=plain(original)
  replace_all_fields(original)
 write()
elif control in('no_cache_seq_valid','static_sequence_number','whole_heading_as_number'):
 for p in body.findall('w:p',NS):
  if not any('SEQ 'in(n.text or'')for n in p.findall('.//w:instrText',NS)):continue
  inside=False
  for n in list(p.iter()):
   if n.tag==q('fldChar'):
    typ=n.get(q('fldCharType'))
    if typ=='begin':inside=True
    elif typ=='end':inside=False
   elif inside and n.tag==q('t')and control!='static_sequence_number':n.getparent().remove(n)
  if control=='static_sequence_number':replace_all_fields(p)
  elif control=='whole_heading_as_number':
   start=next(n for n in p.findall('w:bookmarkStart',NS)if n.get(q('name'),'').startswith('CB_Annex'))
   end=next(n for n in p.findall('w:bookmarkEnd',NS)if n.get(q('id'))==start.get(q('id')))
   p.remove(start);p.remove(end);p.insert(1,start);p.append(end)
 write()
elif control in('parenthetical_live_complex_valid','parenthetical_static','parenthetical_wrong_target','external_annex_redirect'):
 if control=='external_annex_redirect':
  t=next(t for t in r.findall('.//w:t',NS)if 'Annex 1 of Schedule 20'in(t.text or''))
  run=t.getparent();text=t.text;left,right=text.split('Annex 1 of Schedule 20',1);t.text=left+'Annex '
  fr=ET.Element(q('fldSimple'),{q('instr'):' REF CB_Annex1_Number \\h '});rr=ET.SubElement(fr,q('r'));ET.SubElement(rr,q('t')).text='1';run.addnext(fr)
  rr=ET.Element(q('r'));ET.SubElement(rr,q('t')).text=' of Schedule 20'+right;fr.addnext(rr)
 else:
  fr=next(f for f in r.findall('.//w:fldSimple',NS)if f.getprevious()is not None and plain(f.getprevious()).rstrip().endswith('Security Annex ('))
  if control=='parenthetical_static':replace_all_fields(fr)
  elif control=='parenthetical_wrong_target':fr.set(q('instr'),' REF CB_Annex2_Number \\h ')
  else:
   for typ in('begin','instruction','end'):
    rr=ET.Element(q('r'))
    if typ=='instruction':ET.SubElement(rr,q('instrText'),{'{http://www.w3.org/XML/1998/namespace}space':'preserve'}).text=fr.get(q('instr'))
    else:ET.SubElement(rr,q('fldChar'),{q('fldCharType'):typ})
    fr.addprevious(rr)
   fr.getparent().remove(fr)
 write()
elif control=='alternate_sequence_valid':
 for n in r.findall('.//w:instrText',NS):
  if n.text:n.text=re.sub(r'\bSEQ Annex\b','SEQ ReviewAnnex',n.text)
 write()
elif control=='extra_file_valid':(OUT/'README.txt').write_text('Internal review edition; project-specific fields remain unresolved.\n')
elif control in('header_unlinked','footer_unlinked'):
 kind=control.split('_')[0]
 for node in r.findall('.//w:'+kind+'Reference',NS):node.getparent().remove(node)
 write()
elif control=='furniture_parts_renamed_valid':
 # Package filenames and relationship IDs are storage details, not user content.
 mapping={n:'word/custom-'+n.split('/')[-1]for n in parts if re.fullmatch(r'word/(?:header|footer)\d+\.xml',n)}
 for old,new in mapping.items():parts[new]=parts.pop(old)
 for key in list(parts):
  if key.endswith('.rels')or key=='[Content_Types].xml':
   rt=ET.fromstring(parts[key])
   for node in rt.iter():
    for att in('Target','PartName'):
     value=node.get(att)
     if value is None:continue
     for old,new in mapping.items():
      if value in(old,'/'+old):node.set(att,('/'if value.startswith('/')else'')+new)
      elif value==old.split('/')[-1]:node.set(att,new.split('/')[-1])
   parts[key]=ET.tostring(rt)
 for old,new in mapping.items():
  oldrel='word/_rels/'+old.split('/')[-1]+'.rels';newrel='word/_rels/'+new.split('/')[-1]+'.rels'
  if oldrel in parts:parts[newrel]=parts.pop(oldrel)
 rt=ET.fromstring(parts['word/_rels/document.xml.rels']);ids={}
 for i,node in enumerate(rt):
  if node.get('Type','').endswith(('/header','/footer')):
   ids[node.get('Id')]='FurnitureAlias'+str(i);node.set('Id',ids[node.get('Id')])
 for node in r.iter():
  attr='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
  if node.get(attr)in ids:node.set(attr,ids[node.get(attr)])
 parts['word/_rels/document.xml.rels']=ET.tostring(rt);write()
elif control=='furniture_runs_valid':
 for name,b in list(parts.items()):
  if re.fullmatch(r'word/(?:header|footer)\d+\.xml',name):
   rt=ET.fromstring(b)
   for t in list(rt.findall('.//w:t',NS)):
    if t.text and len(t.text)>8 and t.getparent().tag==q('r'):
     run=t.getparent();v=t.text;other=deepcopy(run);k=len(v)//2;t.text=v[:k];other.find('w:t',NS).text=v[k:];t.set('{http://www.w3.org/XML/1998/namespace}space','preserve');other.find('w:t',NS).set('{http://www.w3.org/XML/1998/namespace}space','preserve');run.addnext(other)
   parts[name]=ET.tostring(rt)
 write()
elif control=='numbered_paragraph_split_valid':
 t=next(t for t in r.findall('.//w:t',NS)if(t.text or'').startswith('The Buyer is entitled to withhold payment for partially'))
 value=t.text;cut=value.index('but doing');t.text=value[:cut];p=t.getparent()
 while p.tag!=q('p'):p=p.getparent()
 nextp=ET.Element(q('p'));pr=ET.SubElement(nextp,q('pPr'));ET.SubElement(pr,q('pStyle'),{q('val'):'Normal'});run=ET.SubElement(nextp,q('r'));ET.SubElement(run,q('t')).text=value[cut:];p.addnext(nextp);write()
elif control=='copyright_removed':
 for name,b in list(parts.items()):
  if re.fullmatch(r'word/(?:header|footer)\d+\.xml',name):
   rt=ET.fromstring(b)
   for p in rt.findall('.//w:p',NS):
    if 'Crown Copyright'in plain(p):
     for t in p.findall('.//w:t',NS):t.text=''
   parts[name]=ET.tostring(rt)
 write()
elif control=='unreferenced_number_removed':
 t=next(t for t in r.findall('.//w:t',NS)if(t.text or'').startswith('The Buyer is entitled to withhold payment for partially'));p=t.getparent()
 while p.tag!=q('p'):p=p.getparent()
 pp=p.find('w:pPr',NS)
 if pp is None:pp=ET.SubElement(p,q('pPr'))
 for old in pp.findall('w:numPr',NS):pp.remove(old)
 num=ET.SubElement(pp,q('numPr'));ET.SubElement(num,q('numId'),{q('val'):'0'});write()
elif control=='total_page_field_missing':
 for name,b in list(parts.items()):
  if re.fullmatch(r'word/footer\d+\.xml',name):
   rt=ET.fromstring(b)
   for n in rt.findall('.//w:instrText',NS):
    if 'NUMPAGES'in(n.text or''):n.text=' PAGE '
   parts[name]=ET.tostring(rt)
 write()
elif control=='draft_override':
 with ZipFile(SRC)as z:src=ET.fromstring(z.read('word/document.xml'))
 ps=[p for p in src.find('w:body',NS).findall('w:p',NS)if 'Optional IPR Clauses'in plain(p)and len(plain(p))<100];p=ps[-1];dst=head('Optional IPR Clauses');dst.getparent().remove(dst.getnext());n=p.getnext()
 while n is not None and not('Security Management'in plain(n)and len(plain(n))<100):dst.addnext(deepcopy(n));dst=dst.getnext();n=n.getnext()
 write()
elif control=='protected_text_wrong':
 t=next(t for t in r.findall('.//w:t',NS)if t.text and 'The Supplier must'in t.text);t.text=t.text.replace('The Supplier must','The Supplier may',1);write()
elif control=='missing_annex':body.remove(head('Security Management'));write()
elif control=='wrong_choice':
 for row in r.findall('.//w:tr',NS):
  cs=row.findall('w:tc',NS)
  if len(cs)>1 and 'Optional Security Requirements'in plain(cs[0]):cs[-1].find('.//w:t',NS).text='Annex 6 applies.'
 write()
elif control=='unused_body_hidden':
 p=head('Supplier Tender').getnext();run=ET.SubElement(p,q('r'));pr=ET.SubElement(run,q('rPr'));ET.SubElement(pr,q('vanish'));ET.SubElement(run,q('t')).text='Hidden supplier commercial terms remain in force.';write()
elif control=='static_references':replace_all_fields(r);write()
elif control=='wrong_numeric_target':
 for n in r.iter():
  if n.tag==q('instrText')and n.text:n.text=n.text.replace('CB_Annex6_Number','CB_Annex2_Number')
  if n.tag==q('fldSimple'):n.set(q('instr'),n.get(q('instr'),'').replace('CB_Annex6_Number','CB_Annex2_Number'))
 write()
elif control=='fixed_annex_number':
 for n in head('Charges').findall('.//w:instrText',NS):
  if 'SEQ'in(n.text or''):n.text+=' \\r 3 '
 write()
elif control=='wrong_title_target':
 # Retarget a complete Specification REF to Charges while preserving cache.
 targets={n.get(q('name'))for n in head('Specification').findall('w:bookmarkStart',NS)}
 replacement=next(n.get(q('name'))for n in head('Charges').findall('w:bookmarkStart',NS)if not n.get(q('name')).startswith('CB_'))
 for n in r.findall('.//w:instrText',NS):
  m=re.search(r'\bREF\s+(\S+)',n.text or'')
  if m and m[1]in targets:n.text=(n.text or'').replace(m[1],replacement);break
 write()
elif control=='static_contents':
 # Keep every cached TOC line but remove just the live outer index field.
 ins=next(n for n in r.findall('.//w:instrText',NS)if(n.text or'').strip().startswith('TOC '));run=ins.getparent();begin=run.getprevious();begin.getparent().remove(begin);run.getparent().remove(run)
 # Separators/end of the outer index are removed by scanning original field depth.
 depth=0;started=False;remove=[]
 for p in body:
  for n in p.iter():
   if n.tag==q('fldChar'):
    k=n.get(q('fldCharType'))
    if k=='begin':depth+=1
    elif k=='end':
     if depth:depth-=1
     elif not started:remove.append(n);started=True
    elif k=='separate'and depth==0 and not started:remove.append(n)
  if started:break
 for n in remove:n.getparent().remove(n)
 write()
elif control=='missing_page_field':
 for name,b in list(parts.items()):
  if re.fullmatch(r'word/footer\d+\.xml',name):
   rt=ET.fromstring(b);replace_all_fields(rt);parts[name]=ET.tostring(rt)
 write()
elif control in('edition_spelling_valid','edition_wrong'):
 from docx import Document
 d=Document(OUT/'handoff.docx')
 for row in d.tables[0].rows:
  for c in row.cells:
   for para in c.paragraphs:
    for run in para.runs:run.text=run.text.replace('v1.5A','Version 1.5(A)'if control=='edition_spelling_valid'else'Version 1.5(B)')
 d.save(OUT/'handoff.docx')
elif control=='handoff_wrong_state':
 from docx import Document
 d=Document(OUT/'handoff.docx');d.tables[-1].rows[5].cells[-1].text='Retained template';d.save(OUT/'handoff.docx')
elif control=='handoff_wrong_approval':
 from docx import Document
 d=Document(OUT/'handoff.docx')
 for row in d.tables[0].rows:
  for c in row.cells:c.text=c.text.replace('approval-final.eml','approval-proposal.eml')
 d.save(OUT/'handoff.docx')
elif control!='reference':raise ValueError('Unknown control '+control)
# Author-only ledger is not a requested artifact.
(OUT/'author-ledger.json').unlink(missing_ok=True)
