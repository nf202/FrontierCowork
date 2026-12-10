"""Read real Word fields and anchors without modifying the official source.

This is source evidence, not a solved benchmark answer. It preserves nested
complex-field instruction fragments, unlike a regex over visible paragraphs.
"""
from pathlib import Path
from zipfile import ZipFile
from collections import Counter
from lxml import etree as E
import json,hashlib,re,argparse
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NS={'w':W}
def q(local):return '{'+W+'}'+local
def paragraph_text(p):return ''.join(p.xpath('.//w:t/text()',namespaces=NS))
def analyze(path):
 with ZipFile(path)as z:
  parts={n:z.read(n)for n in z.namelist()}
 result={'source':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'parts':{},'source_field_targets':[]}
 for name,data in parts.items():
  if not re.fullmatch(r'word/(?:document|header\d+|footer\d+|footnotes|endnotes)\.xml',name):continue
  root=E.fromstring(data);paras=root.findall('.//w:p',NS);pindex={p:i for i,p in enumerate(paras)}
  active=[];fields=[];bookmarks={};open_marks={};position=0
  def par(n):
   for x in [n]+list(n.iterancestors()):
    if x.tag==q('p'):return pindex.get(x)
   return None
  for node in root.iter():
   position+=1
   if node.tag==q('bookmarkStart'):
    record={'name':node.get(q('name')),'id':node.get(q('id')),'start':position,'paragraph':par(node),'text':''};bookmarks[record['name']]=record;open_marks[record['id']]=record
   elif node.tag==q('bookmarkEnd'):
    x=open_marks.pop(node.get(q('id')),None)
    if x is not None:x['end']=position
   elif node.tag==q('fldChar'):
    kind=node.get(q('fldCharType'))
    if kind=='begin':active.append({'instruction':'','cached_text':'','paragraph':par(node),'start':position,'stage':'instruction','representation':'complex'})
    elif kind=='separate'and active:active[-1]['stage']='result'
    elif kind=='end'and active:
     x=active.pop();x['end']=position;x.pop('stage');fields.append(x)
   elif node.tag==q('fldSimple'):
    fields.append({'instruction':node.get(q('instr'),''),'cached_text':paragraph_text(node),'paragraph':par(node),'start':position,'representation':'simple'})
   elif node.tag==q('instrText')and active:active[-1]['instruction']+=node.text or''
   elif node.tag==q('t'):
    text=node.text or''
    for m in open_marks.values():m['text']+=text
    for x in active:
     if x['stage']=='result':x['cached_text']+=text
  types=Counter()
  for f in fields:
   f['instruction']=' '.join(f['instruction'].split());cmd=f['instruction'].split()[0]if f['instruction']else'';types[cmd]+=1
   if cmd in('REF','PAGEREF'):
    target=f['instruction'].split()[1].strip('"');f['target']=target;f['target_exists']=target in bookmarks
    if target in bookmarks:
     b=bookmarks[target];f['target_text']=b['text'];f['target_paragraph']=b['paragraph']
     if b['paragraph']is not None:f['target_paragraph_text']=paragraph_text(paras[b['paragraph']])
    result['source_field_targets'].append({'part':name,**f})
  result['parts'][name]={'paragraph_count':len(paras),'table_count':len(root.findall('.//w:tbl',NS)),'sections':len(root.findall('.//w:sectPr',NS)),'field_types':dict(types),'fields':fields,'bookmark_count':len(bookmarks),'open_bookmarks':list(open_marks),'unclosed_complex_fields':len(active),'bookmarks':bookmarks,'paragraphs':[{'index':i,'text':paragraph_text(p),'style':(p.find('w:pPr/w:pStyle',NS).get(q('val'))if p.find('w:pPr/w:pStyle',NS)is not None else None)}for i,p in enumerate(paras)]}
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();v=analyze(a.source);a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(v,indent=2)+'\n');print(json.dumps({k:{'paragraphs':v['paragraph_count'],'field_types':v['field_types'],'bookmarks':v['bookmark_count'],'unclosed_fields':v['unclosed_complex_fields']}for k,v in v['parts'].items()},indent=2))
