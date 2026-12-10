"""Independent source-derived preservation and field-relationship checks.

No reference-answer document or author bookmarks are consumed. Field names and
run boundaries are not grading keys. The original source supplies protected text
and the semantic target of each retained cross-reference.
"""
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as ET
import re,hashlib,posixpath
from urllib.parse import unquote
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';NS={'w':W}
def q(s):return '{'+W+'}'+s
SUBJECTS=['Processing Personal Data','Specification','Charges','Supplier Tender','Optional IPR Clauses','Security Management']
def norm(s):return ' '.join(str(s).replace('\u00a0',' ').split())
def plain(n):return ''.join(n.xpath('.//w:t/text()',namespaces=NS))
def subject(s):
 s=norm(s)
 for i,v in list(enumerate(SUBJECTS,1))+[(2,'Service specification')]:
  if re.fullmatch(r'\[?Annex\s*\d*\s*[-–—]\s*'+re.escape(v)+r'\]?(?:\s*\(Optional\))?',s,re.I):return i
 return None

def load(path):
 with ZipFile(path)as z:return {n:z.read(n)for n in z.namelist()}
def parse(parts):return ET.fromstring(parts['word/document.xml'])
def headings(root):
 body=root.find('w:body',NS);found={}
 for p in body.findall('w:p',NS):
  i=subject(plain(p))
  # Distinguish actual annex headings from body references and TOC entries.
  if i and len(norm(plain(p)))<100 and not p.findall('.//w:hyperlink',NS):
   found.setdefault(i,[]).append(p)
 return {i:ps[-1]for i,ps in found.items()}

def bookmarks(root):
 active={};out={};field_depth=0;field_stack=[]
 for n in root.iter():
  if n.tag==q('fldChar'):
   kind=n.get(q('fldCharType'))
   if kind=='begin':
    field_depth+=1;field_stack.append({'instruction':'','owners':list(active.values())})
   elif kind=='end':
    field_depth=max(0,field_depth-1)
    if field_stack:
     completed=field_stack.pop()
     for owner in completed['owners']:
      if any(owner is current for current in active.values()):owner['range_fields'].append(completed['instruction'])
  if n.tag==q('instrText')and field_stack:field_stack[-1]['instruction']+=n.text or''
  if n.tag==q('fldSimple'):
   for owner in active.values():owner['range_fields'].append(n.get(q('instr'),''))
  if n.tag==q('bookmarkStart'):
   p=next((x for x in n.iterancestors()if x.tag==q('p')),None)
   r={'name':n.get(q('name')),'text':'','literal':'','paragraph':p,'range_fields':[]};active[n.get(q('id'))]=r;out[r['name']]=r
  elif n.tag==q('bookmarkEnd'):active.pop(n.get(q('id')),None)
  elif n.tag==q('t'):
   for r in active.values():
    r['text']+=n.text or''
    if not field_depth and not any(x.tag==q('fldSimple')for x in n.iterancestors()):r['literal']+=n.text or''
 return out

def skipped_nodes(root,source=False):
 h=headings(root);skip=set(h.values());choices=[];bodies={}
 for i in(4,5,6):
  if i not in h:continue
  n=h[i].getnext();nodes=[]
  while n is not None and n not in h.values()and n.tag!=q('sectPr'):
   nodes.append(n);skip.add(n);n=n.getnext()
  bodies[i]=nodes
 for tr in root.findall('.//w:tr',NS):
  cs=tr.findall('w:tc',NS)
  if len(cs)>=2 and norm(plain(cs[0]))in('Optional Intellectual Property Rights ("IPR") Clauses','Optional Security Requirements'):
   skip.add(cs[-1]);choices.append(cs[-1])
 for p in root.find('w:body',NS):
  if p.tag!=q('p'):continue
  label=norm(plain(p))
  if label=='Index':break
  if label!='Short Form Contract for the Supply of Goods and/or Services':skip.add(p)
 return h,skip,bodies,choices

def signature(info,numeric=False):
 p=info.get('paragraph');s=subject(plain(p))if p is not None else None
 if s:
  # A number-only bookmark may enclose a live SEQ with no cached w:t.
  # Detect the actual completed field range, never its name or parent heading.
  commands=[x.strip().split()[0].upper()if x.strip()else''for x in info.get('range_fields',[])]
  number_field_only=not norm(info.get('literal',''))and len(commands)==1 and commands[0]in('SEQ','LISTNUM')
  return 'ANNEX'+('NUM'if numeric or number_field_only or re.fullmatch(r'\d+',norm(info['text']))else'TITLE')+str(s)
 return ('NUMBER:'if numeric else'TEXT:')+hashlib.sha256(norm(info.get('literal',info['text'])).encode()).hexdigest()[:24]

def stream(root):
 h,skip,bodies,choices=skipped_nodes(root);bms=bookmarks(root);out=[];stack=[];refs=[];errors=[]
 def field(instr,cached):
  words=instr.split();cmd=words[0].upper()if words else''
  if cmd=='TOC':return ''
  if cmd in('REF','PAGEREF'):
   if len(words)<2:errors.append('Malformed reference');return '<MALFORMED>'
   target=words[1].strip('"');info=bms.get(target)
   if info is None:errors.append('Missing reference target '+target);return '<MISSING>'
   sig=signature(info,bool(re.search(r'\\[nwr]\b',instr)))
   refs.append({'signature':sig,'instruction':instr,'cached':cached,'target':target})
   return ' ⟦'+sig+'⟧ '
  return ' ⟦'+cmd+'⟧ '
 def visit(n):
  if n in skip:return
  if n.tag==q('fldSimple'):
   v=field(n.get(q('instr'),''),plain(n))
   if not stack:out.append(v)
   return
  if n.tag==q('fldChar'):
   typ=n.get(q('fldCharType'))
   if typ=='begin':stack.append({'instruction':'','cached':'','stage':'instruction'})
   elif typ=='separate'and stack:stack[-1]['stage']='result'
   elif typ=='end'and stack:
    f=stack.pop()
    if not stack:out.append(field(f['instruction'],f['cached']))
   return
  if n.tag==q('instrText'):
   if stack:stack[-1]['instruction']+=n.text or''
   return
  if n.tag==q('t'):
   if stack:
    if stack[-1]['stage']=='result':stack[-1]['cached']+=n.text or''
   else:out.append(n.text or'')
   return
  for c in n:visit(c)
  if n.tag in(q('p'),q('tc'))and not stack:out.append(' ')
 visit(root.find('w:body',NS))
 text=''.join(out)
 # Literal Annex6 references belong to this document. A live replacement must
 # produce the same semantic marker; external Annex1 of Schedule20 is untouched.
 text=re.sub(r'\bAnnex\s+6\b','Annex ⟦ANNEXNUM6⟧',text)
 # The retained staff-vetting guidance also names this SAME internal annex as
 # Security Annex (6). Preserve parentheses but maintain its numeric target.
 text=re.sub(r'\b(Security\s+Annex\s*\()\s*6\s*(\))',r'\1⟦ANNEXNUM6⟧\2',text)
 text=norm(text)
 if stack:errors.append('Unclosed field')
 return {'text':text,'refs':refs,'errors':errors,'headings':h,'bodies':bodies,'choices':choices}

def preservation(source_path,answer_path):
 s=stream(parse(load(source_path)));a=stream(parse(load(answer_path)))
 # Whitespace around a live field is not a substantive content change.
 canonical=lambda x:re.sub(r'\s*([⟦⟧])\s*',r'\1',x)
 return {'equal':canonical(s['text'])==canonical(a['text']),'source':s,'answer':a}

def used_furniture_parts(parts):
 """Resolve active section furniture through relationships, never filenames.

 Missing references inherit the previous section's matching type. First/even
 variants contribute only when their native section/document option enables
 them. Orphan parts and inactive variants cannot supply visible evidence.
 """
 relns='http://schemas.openxmlformats.org/package/2006/relationships'
 office='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
 relroot=ET.fromstring(parts.get('word/_rels/document.xml.rels',b'<Relationships/>'))
 rels={n.get('Id'):n for n in relroot.findall('{'+relns+'}Relationship')}
 enabled=lambda n:n is not None and n.get(q('val'),'true').lower()not in('false','0','off')
 settings=ET.fromstring(parts.get('word/settings.xml',b'<settings/>'))
 even=enabled(settings.find('w:evenAndOddHeaders',NS));inherited={};badrefs=set();used=[];errors=[]
 for section in parse(parts).findall('.//w:sectPr',NS):
  for kind in('header','footer'):
   for ref in section.findall('w:'+kind+'Reference',NS):
    typ=ref.get(q('type'),'default');rel=rels.get(ref.get('{'+office+'}id'))
    name=None
    if rel is not None and rel.get('Type')==office+'/'+kind and rel.get('TargetMode','Internal')!='External':
     target=unquote(rel.get('Target',''))
     name=posixpath.normpath(target.lstrip('/')if target.startswith('/')else posixpath.join('word',target))
     if name not in parts or name.startswith('../'):name=None
    if name is None:badrefs.add((kind,typ))
    else:badrefs.discard((kind,typ))
    inherited[(kind,typ)]=name
  active=['default']+(['even']if even else[])+(['first']if enabled(section.find('w:titlePg',NS))else[])
  for kind in('header','footer'):
   for typ in active:
    name=inherited.get((kind,typ))
    if(kind,typ)in badrefs:errors.append('Invalid active relationship '+kind+'/'+typ)
    if name and(kind,name)not in used:used.append((kind,name))
 return used,errors

def furniture(parts):
 """Visible header/footer literal text and native page field kinds, ID-free."""
 used,errors=used_furniture_parts(parts)
 out={'header':[],'footer':[],'page_fields':set(),'errors':errors}
 for kind,name in used:
  root=ET.fromstring(parts[name]);stack=[];text=[]
  for n in root.iter():
   if n.tag==q('fldChar'):
    typ=n.get(q('fldCharType'))
    if typ=='begin':stack.append('')
    elif typ=='end'and stack:
     code=stack.pop().strip().split()
     if code and code[0].upper()in('PAGE','NUMPAGES'):out['page_fields'].add(code[0].upper())
   elif n.tag==q('instrText')and stack:stack[-1]+=n.text or''
   elif n.tag==q('fldSimple'):
    code=n.get(q('instr'),'').strip().split()
    if code and code[0].upper()in('PAGE','NUMPAGES'):out['page_fields'].add(code[0].upper())
   elif n.tag==q('t')and not stack and not any(x.tag==q('fldSimple')for x in n.iterancestors()):text.append(n.text or'')
   elif n.tag==q('p')and text:text.append(' ')
  value=norm(''.join(text))
  if value:out[kind].append(value)
 return out

def furniture_preserved(source,answer):
 expected=furniture(load(source));actual=furniture(load(answer))
 # Part IDs and duplicate first/even/default footer serializations may differ.
 preserved=not actual['errors'] and all(any(value in candidate for candidate in actual[kind])for kind in('header','footer')for value in expected[kind])
 return preserved,not actual['errors'] and expected['page_fields']<=actual['page_fields']
