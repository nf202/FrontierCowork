"""Independent checks derived from the original source and public approval.

The reference builder is not imported. Engine baseline evidence refers to the
untouched original source, not a solved output. Scores never execute agent code.
"""
from collections import Counter,defaultdict
from pathlib import Path
from lxml import etree as ET
import json,re
from word_semantics import *

def samewords(s):return re.sub(r'[^\w]+','',norm(s).casefold())
def same_numbered_blocks(actual,expected):
 if not isinstance(actual,list)or not isinstance(expected,list):return False
 # Field boundaries and run splitting may move whitespace, never labels or text.
 def canonical(rows):return [(r['label'],re.sub(r'\s+','',r['literal']))for r in rows]
 return canonical(actual)==canonical(expected)
def source_edition_present(text):
 # Official source/guidance use v1.5A and Version 1.5(A) for the same edition.
 return bool(re.search(r'(?<![\w.])(?:v(?:ersion)?\s*)?1\s*\.\s*5\s*(?:a|\(\s*a\s*\))(?![\w.])',text,re.I))

def baseline(source,answer,handoff):
 checks={};details={};p=preservation(source,answer);a=p['answer'];r=parse(load(answer))
 checks['R1.protected_content']=p['equal'];checks['R1.annex_scope']=set(a['headings'])==set(range(1,7))
 checks['R1.optional_bodies']=set(a['bodies'])=={4,5,6}and all(samewords(' '.join(plain(n)for n in ns))in('notused','notapplicable','na')for ns in a['bodies'].values())
 checks['R1.order_choices']=len(a['choices'])==2 and all(samewords(plain(n))in('notapplicable','na')for n in a['choices'])
 checks['R1.page_furniture'],page_types=furniture_preserved(source,answer)
 checks['R3.live_relationships']=not a['errors']
 details['reference_errors']=a['errors']
 if not p['equal']:
  # Bounded diagnostic; does not reveal any reference answer file.
  x=p['source']['text'];y=a['text'];i=next((i for i,(u,v)in enumerate(zip(x,y))if u!=v),min(len(x),len(y)))
  details['protected_first_difference']={'offset':i,'expected_context':x[max(0,i-60):i+90],'actual_context':y[max(0,i-60):i+90]}
 codes=' '.join(r.xpath('.//w:instrText/text() | .//w:fldSimple/@w:instr',namespaces=NS))
 checks['R4.live_index_and_pages']=bool(re.search(r'\bTOC\b',codes))and page_types
 # Publicly requested handoff facts, not a prose-style or word-count criterion.
 hand=parse(load(handoff));text=norm(plain(hand)).casefold()
 checks['R5.source_and_approval']=source_edition_present(text)and'approval-final.eml'in text
 choices=[]
 aliases={'annex':'number','annexnumber':'number','subject':'subject','annextitle':'subject','bodystate':'state','decision':'state'}
 for table in hand.findall('.//w:tbl',NS):
  rows=table.findall('w:tr',NS)
  if not rows:continue
  hs=[aliases.get(samewords(plain(c)))for c in rows[0].findall('w:tc',NS)]
  if all(hs.count(k)==1 for k in('number','subject','state')):
   choices.append((rows,hs))
 valid=False
 if len(choices)==1:
  rows,hs=choices[0];seen={};bad=False
  for row in rows[1:]:
   cs=[norm(plain(c))for c in row.findall('w:tc',NS)]
   if not any(cs):continue
   try:
    v={k:cs[hs.index(k)]for k in('number','subject','state')};num=float(v['number']);i=int(num)
    if num!=i or i not in range(1,7)or i in seen:bad=True;continue
    seen[i]=samewords(v['subject'])==samewords(SUBJECTS[i-1])and samewords(v['state'])in(('retainedtemplate','templateretained')if i<=3 else('notused','notapplicable','na'))
   except(ValueError,IndexError):bad=True
  valid=not bad and set(seen)==set(range(1,7))and all(seen.values())
 checks['R5.annex_handoff']=valid
 return checks,details

def native_ref_signatures(docx,native_fields):
 root=parse(load(docx));bms=bookmarks(root);rows=[]
 for f in native_fields:
  if not any(s.lower().endswith('.getreference')for s in f.get('services',[])):continue
  kind=f.get('ReferenceFieldPart');target=f.get('SourceName')
  if kind in(0,4):continue # PAGEREF/TOC page-number outputs, checked as index.
  if target not in bms:
   rows.append({'signature':'MISSING','text':f.get('text',''),'target':target});continue
  numeric=kind in(7,8,9,10)
  rows.append({'signature':signature(bms[target],numeric),'text':norm(f.get('text','')),'target':target,'part':kind})
 return rows

def native_checks(source,docx,fields,text,index_count,scenario,source_field_gold,paragraphs=None,numbered_gold=None):
 checks={};details={};actual=native_ref_signatures(docx,fields);s=stream(parse(load(source)))
 expected=Counter(re.findall(r'⟦([^⟦⟧]+)⟧',s['text']))
 expected={k:v for k,v in expected.items()if k.startswith(('ANNEX','NUMBER:','TEXT:'))}
 counts=Counter(x['signature']for x in actual)
 # The protected source stream independently requires every original REF.
 # Public frontmatter/helper fields may add native references without replacing
 # any protected relationship. Extra targets have no source-derived gold.
 protected_counts=Counter(row['signature']for row in stream(parse(load(docx)))['refs'])
 checks['R3.native_reference_count']=protected_counts==expected and all(counts[k]>=v for k,v in expected.items())
 errors=[]
 for row in actual:
  sig=row['signature'];value=row['text']
  if sig not in expected:continue
  if sig.startswith('ANNEX'):
   number=int(sig[-1]);display=number+(1 if scenario=='insert_annex'and number>=3 else 0)
   if sig.startswith('ANNEXNUM'):ok=value==str(display)
   else:
    title='Service specification'if scenario=='rename_annex'and number==2 else SUBJECTS[number-1]
    ok=bool(re.search(r'\bAnnex\s+'+str(display)+r'\s*[-–—]?\s*'+re.escape(title)+r'\b',value,re.I))
  else:ok=value in source_field_gold.get(sig,[])
  if not ok:errors.append(row)
 checks['R3.native_reference_values']=not errors
 checks['R4.no_broken_fields']=not re.search(r'Error!|Reference source not found',text,re.I)
 checks['R4.native_index']=index_count>=1
 required=[]
 for i,title in enumerate(SUBJECTS,1):
  if scenario=='rename_annex'and i==2:title='Service specification'
  n=i+(1 if scenario=='insert_annex'and i>=3 else 0)
  required.append((n,title))
 if scenario=='insert_annex':required.append((3,'Editorial review notes'))
 real_headings=[row for row in (paragraphs or[])if row['context']=='body'and (subject(row['literal']) or 'Editorial review notes'in row['literal'])]
 checks['R2.native_annex_numbers']=all(any(re.search(r'\bAnnex\s+'+str(n)+r'\s*[-–—]?\s*'+re.escape(title)+r'\b',row['text'],re.I)for row in real_headings)for n,title in required)
 blocks=native_numbered_blocks(paragraphs or[])
 checks['R2.core_numbering']=same_numbered_blocks(blocks,numbered_gold)
 if not checks['R2.core_numbering']:details['numbered_blocks_actual']=blocks
 # Native index entries have a tab-separated page field. Different page counts
 # and Roman document-part prefixes are deliberately accepted.
 toc=[line for line in text.splitlines()if '\t'in line and'Annex'in line]
 checks['R4.index_annex_entries']=all(any(re.search(r'\bAnnex\s+'+str(n)+r'\s*[-–—]?\s*'+re.escape(title)+r'\b',line,re.I)for line in toc)for n,title in required)
 details['reference_count_expected']=expected;details['reference_count_actual']=dict(counts);details['bad_native_references']=errors
 return checks,details

def native_numbered_blocks(paragraphs):
 """Native list labels tied to source text, grouping unnumbered continuations.

The generated index is excluded; actual retained clause/Order Form numbering is
not. Two approved selected value cells and removed optional bodies are excluded.
No internal list IDs, style names or XML serialization are required.
 """
 excluded=set();labels=('Optional Intellectual Property Rights ("IPR") Clauses','Optional Security Requirements')
 for row in paragraphs:
  if norm(row['literal'])in labels:
   m=re.fullmatch(r'(.*/)([A-Z]+)(\d+)',row['context'])
   if m:
    for other in paragraphs:
     n=re.fullmatch(r'(.*/)([A-Z]+)(\d+)',other['context'])
     if n and n[1]==m[1]and n[3]==m[3]and n[2]!=m[2]:excluded.add(other['context'])
 out=[];current=None;started=False
 for row in paragraphs:
  text=norm(row['literal']);head=subject(text)if row['context']=='body'else None
  if row['context']=='body'and text=='Cover Letter':started=True
  if not started or row['context']in excluded:continue
  if head:
   current=None
   if head>=4:break
   continue
  # Only the authored inserted heading is additional to the original sequence.
  if row['context']=='body'and re.fullmatch(r'\[?Annex\s*\d*\s*[-–—]\s*Editorial review notes\]?(?:\s*\(Optional\))?',text,re.I):current=None;continue
  text=re.sub(r'\bAnnex\s+\d+\b','Annex',text)
  # Native paragraph literal excludes field results; source original has the
  # known Security Annex(6) number as text. Compare the same placeholder.
  text=re.sub(r'(\bSecurity\s+Annex\s*\()\s*\d+\s*(\))',r'\1\2',text)
  label=norm(row.get('label',''))
  if label:
   label=label.strip('(). ').casefold()
   if not any(c.isalnum()for c in label):label='bullet'
   current={'label':label,'literal':text};out.append(current)
  elif current is not None and text:current['literal']=norm(current['literal']+' '+text)
 return out
