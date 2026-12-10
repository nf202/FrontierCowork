"""Reference edition from the untouched official document; bounded XML edits.

Not a legal review. The authored approval chooses which optional bodies to omit.
All source paragraphs outside the declared scopes remain untouched. The verifier
must derive protected text/field targets independently from the official source.
"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as E
from copy import deepcopy
import re,json,hashlib,os
from docx import Document
from docx.shared import Pt
from inspect_source import analyze,W,NS,q,paragraph_text
A=Path(__file__).resolve().parent;ROOT=A.parents[3] if len(A.parents)>3 else Path("/");N=ROOT/'research/office-hard-expansion-next';S=N/'next-source-candidates/word-release-maintenance/uk-contract-Short_Form_Contract_-_Word_v1.5A_2025__1_.docx';O=N/'word-release-fixtures/reference-v1';O.mkdir(parents=True,exist_ok=True) if 'CB_OUTPUT' not in os.environ else None
S=Path(os.environ.get('CB_SOURCE',str(S)));O=Path(os.environ.get('CB_OUTPUT',str(O)));O.mkdir(parents=True,exist_ok=True)
source=analyze(S)
with ZipFile(S)as z:parts={n:z.read(n)for n in z.namelist()}
r=E.fromstring(parts['word/document.xml']);body=r.find('w:body',NS);paras=r.findall('.//w:p',NS)
heads=[]
for p in paras:
 if any('LISTNUM' in (x.text or'')for x in p.findall('.//w:instrText',NS)):heads.append(p)
assert len(heads)==6
source_indices={paras.index(p):i+1 for i,p in enumerate(heads)}
old_to_number={f['target']:source_indices[f['target_paragraph']]for f in source['source_field_targets']if f.get('target_paragraph')in source_indices}
# The authored final approval selects the original default IPR terms and no
# optional security annex. Resolve only these corresponding Order Form choices.
changed_rows=[]
for tr in r.findall('.//w:tr',NS):
 cells=tr.findall('w:tc',NS)
 if len(cells)<2:continue
 label=paragraph_text(cells[0]).strip()
 if label not in ('Optional Intellectual Property Rights ("IPR") Clauses','Optional Security Requirements'):continue
 cell=cells[-1]
 for child in list(cell):
  if child.tag!=q('tcPr'):cell.remove(child)
 p=E.SubElement(cell,q('p'));rr=E.SubElement(p,q('r'));E.SubElement(rr,q('t')).text='Not applicable.';changed_rows.append(label)
assert len(changed_rows)==2
# Keep the actual Annex4/5/6 headings and all original anchors. Original source
# explicitly asks to keep Annex5 heading even if optional clause body is omitted.
removed=[]
for i in(5,4,3):
 head=heads[i];assert head.getparent()is body
 end=heads[i+1]if i<5 else body.find('w:sectPr',NS)
 cur=head.getnext()
 while cur is not None and cur is not end:
  nxt=cur.getnext();removed.append(paragraph_text(cur));body.remove(cur);cur=nxt
 p=E.Element(q('p'));run=E.SubElement(p,q('r'));E.SubElement(run,q('t')).text='Not used.';head.addnext(p)
# Native SEQ numbers with anchors dedicated to the number, independent of the
# heading's Roman PartHeading numbering. Existing title bookmarks remain intact.
nextid=max(int(x.get(q('id')))for x in r.findall('.//w:bookmarkStart',NS))+1
for number,p in enumerate(heads,1):
 ins=next(x for x in p.findall('.//w:instrText',NS)if 'LISTNUM'in(x.text or''));ins.text=' SEQ Annex \\* ARABIC '
 begin=ins.getparent().getprevious()
 while begin is not None and begin.find('w:fldChar',NS)is None:begin=begin.getprevious()
 end=ins.getparent().getnext()
 while end is not None and end.find('w:fldChar',NS)is None:end=end.getnext()
 assert begin is not None and end is not None
 startmark=E.Element(q('bookmarkStart'),{q('id'):str(nextid),q('name'):f'CB_Annex{number}_Number'});endmark=E.Element(q('bookmarkEnd'),{q('id'):str(nextid)});nextid+=1;begin.addprevious(startmark);end.addnext(endmark)
 sep=E.Element(q('r'));E.SubElement(sep,q('fldChar'),{q('fldCharType'):'separate'});cache=E.Element(q('r'));E.SubElement(cache,q('t')).text=str(number);end.addprevious(sep);end.addprevious(cache)
# Repair numeric references that targeted the whole Annex heading/Part number.
# Full-text heading references keep their original semantic target.
for ins in r.findall('.//w:instrText',NS):
 m=re.search(r'\bREF\s+(\S+)',ins.text or'')
 if m and m[1]in old_to_number and re.search(r'\\[wrn]\b',ins.text or''):
  ins.text=f' REF CB_Annex{old_to_number[m[1]]}_Number \\h '
# Existing literal references to this agreement's Annex6 become live number refs.
# External Annex1 of Schedule20 is deliberately untouched.
state=[];changes=0
for p in r.findall('.//w:p',NS):
 for child in list(p):
  if child.tag!=q('r'):continue
  f=child.find('w:fldChar',NS)
  if f is not None:
   typ=f.get(q('fldCharType'))
   if typ=='begin':state.append('instruction')
   elif typ=='separate'and state:state[-1]='result'
   elif typ=='end'and state:state.pop()
  if state:continue
  t=child.find('w:t',NS)
  if t is None or not t.text or not re.search(r'\b(?:Annex\s+|Security\s+Annex\s*\(\s*)6\b',t.text):continue
  text=t.text;pieces=re.split(r'(\b(?:Annex\s+|Security\s+Annex\s*\(\s*))6\b',text);anchor=child
  for i,part in enumerate(pieces):
   if not part:continue
   nr=deepcopy(child);nr.find('w:t',NS).text=part;nr.find('w:t',NS).set('{http://www.w3.org/XML/1998/namespace}space','preserve');anchor.addprevious(nr)
   if i%2:
    fr=E.Element(q('fldSimple'),{q('instr'):' REF CB_Annex6_Number \\h '});rr=E.SubElement(fr,q('r'));rp=child.find('w:rPr',NS)
    if rp is not None:rr.append(deepcopy(rp))
    E.SubElement(rr,q('t')).text='6';anchor.addprevious(fr);changes+=1
  p.remove(child)
# A technical-review note is explicitly additive and not a fictitious signature.
p=E.Element(q('p'));rr=E.SubElement(p,q('r'));E.SubElement(rr,q('t')).text='Internal technical review copy — not for signature';body[0].addnext(p)
parts['word/document.xml']=E.tostring(r,xml_declaration=True,encoding='UTF-8',standalone=True)
settings=E.fromstring(parts['word/settings.xml']);u=settings.find('w:updateFields',NS)
if u is None:u=E.SubElement(settings,q('updateFields'))
u.set(q('val'),'true');parts['word/settings.xml']=E.tostring(settings,xml_declaration=True,encoding='UTF-8',standalone=True)
with ZipFile(O/'review-edition.docx','w',ZIP_DEFLATED)as z:
 for n,b in parts.items():z.writestr(n,b)
doc=Document();doc.styles['Normal'].font.name='Arial';doc.styles['Normal'].font.size=Pt(11);doc.add_heading('Contract review edition handoff',0);doc.add_paragraph('This is a technical publication review, not an executed contract or legal approval. Unresolved project fields remain in the supplied template.');t=doc.add_table(rows=1,cols=2);t.style='Light Shading Accent 1'
for c,v in zip(t.rows[0].cells,['Item','Record']):c.text=v
for a,b in [('Source edition','Cabinet Office Short Form Contract v1.5A, September 2025'),('Adopted instruction','approval-final.eml, revision 2, approved'),('Numbering maintenance','Six original annex anchors remain. Native number and heading references are maintained for later annex insertion.'),('Untouched scope','Original core conditions, Annex1 material and unresolved project entries are preserved.')]:
 c=t.add_row().cells;c[0].text=a;c[1].text=b
t=doc.add_table(rows=1,cols=3);t.style='Light Shading Accent 1'
for c,v in zip(t.rows[0].cells,['Annex','Subject','Body state']):c.text=v
for i,subject in enumerate(['Processing Personal Data','Specification','Charges','Supplier Tender','Optional IPR Clauses','Security Management'],1):
 for c,v in zip(t.add_row().cells,[str(i),subject,'Retained template'if i<=3 else'Not used']):c.text=v
doc.add_paragraph('The approved scope changes only the unused annex bodies and document numbering compatibility. The source’s project-specific brackets are still open for later specialist completion.');doc.save(O/'handoff.docx')
(O/'author-ledger.json').write_text(json.dumps({'source_sha256':hashlib.sha256(S.read_bytes()).hexdigest(),'retained_annex_headings':6,'removed_body_annexes':[4,5,6],'removed_source_nodes':len(removed),'new_native_number_refs_for_literal_annex6':changes,'source_untouched':True,'status':'local_engineering_reference_not_admitted'},indent=2)+'\n');print(O)
