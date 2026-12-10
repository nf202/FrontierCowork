"""Publicly declared edits to temporary DOCX copies; no submission code runs."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from copy import deepcopy
from lxml import etree as ET
import re
from word_semantics import load,parse,headings,q,NS,plain

def replace_text(p,old,new):
 ts=p.findall('.//w:t',NS);text=''.join(t.text or''for t in ts)
 matches=list(re.finditer(re.escape(old),text,re.I));assert len(matches)==1
 a,b=matches[0].span();pos=0;inserted=False
 for t in ts:
  value=t.text or'';start=pos;pos+=len(value)
  if pos<=a or start>=b:continue
  before=value[:max(0,a-start)];after=value[max(0,b-start):]
  t.text=before+(new if not inserted else'')+after;inserted=True
  t.set('{http://www.w3.org/XML/1998/namespace}space','preserve')

def make(source,out,scenario):
 parts=load(source);root=parse(parts);h=headings(root)
 if set(h)!=set(range(1,7)):raise ValueError('Six source annex headings cannot be identified')
 if scenario=='insert_annex':
  p=deepcopy(h[2])
  for n in list(p.iter()):
   if n.tag in(q('bookmarkStart'),q('bookmarkEnd')):n.getparent().remove(n)
  replace_text(p,'Specification','Editorial review notes');h[3].addprevious(p)
  note=ET.Element(q('p'));r=ET.SubElement(note,q('r'));ET.SubElement(r,q('t')).text='Non-operative editorial review notes.';p.addnext(note)
 elif scenario=='rename_annex':replace_text(h[2],'Specification','Service specification')
 elif scenario!='baseline':raise ValueError(scenario)
 parts['word/document.xml']=ET.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True)
 with ZipFile(out,'w',ZIP_DEFLATED)as z:
  for name,b in parts.items():z.writestr(name,b)
 return Path(out)
