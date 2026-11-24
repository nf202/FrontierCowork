"""Read-only native diagram analysis. No execution of submitted code."""
import json,re,unicodedata,posixpath,zipfile,subprocess
from pathlib import Path
from lxml import etree as E
NS={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
def norm(s):return ''.join(re.findall('[a-z0-9]+',unicodedata.normalize('NFKC',str(s)).lower()))
def text(x):return ' '.join(''.join(p.xpath('.//a:t/text()',namespaces=NS))for p in x.findall('.//a:p',NS))
def resolve(part,t):return t.lstrip('/')if t.startswith('/')else posixpath.normpath(posixpath.join(posixpath.dirname(part),t))
def slides(z):
 p=E.fromstring(z.read('ppt/presentation.xml'));rs={r.get('Id'):r.get('Target')for r in E.fromstring(z.read('ppt/_rels/presentation.xml.rels'))};size=p.find('p:sldSz',NS)
 return [(resolve('ppt/presentation.xml',rs[s.get('{'+NS['r']+'}id')]),E.fromstring(z.read(resolve('ppt/presentation.xml',rs[s.get('{'+NS['r']+'}id')]))))for s in p.findall('p:sldIdLst/p:sldId',NS)],(int(size.get('cx')),int(size.get('cy')))
def flatten(parent):
 from native_geometry import flatten as geometric_flatten
 for o in geometric_flatten(parent):
  props=o['props'];o.update({'id':props.get('id')if props is not None else None,'name':props.get('name','')if props is not None else''})
  yield o
def inspect(path,graph,truth):
 errors=[];render_nodes=[];render_labels=[];result_tables=[];wanted={n['id']:n['source_text']for n in graph['nodes']};want_edges={(e['from'],e['to'],(e['condition']or'NEXT').upper())for e in graph['edges']}
 with zipfile.ZipFile(path)as z:
  ss,size=slides(z);graphs=[];alltext=''
  for pi,(part,sl)in enumerate(ss):
   objects=list(flatten(sl.find('p:cSld/p:spTree',NS)));found=[o for o in objects if o['name']in wanted];alltext+=text(sl)
   if found:graphs.append((pi,objects,found))
   for tab in sl.findall('.//a:tbl',NS):result_tables.append([[text(tc)for tc in row.findall('a:tc',NS)]for row in tab.findall('a:tr',NS)])
  if len(graphs)!=1:errors.append('required one complete graph slide');return {'graph':errors,'table':[], 'render_nodes':[], 'size':size,'slides':len(ss)}
  pi,objs,found=graphs[0];render_labels=[{'page':pi,'bbox_emu':o['bbox'],'word':norm(text(o['xml']))}for o in objs if o['name'].startswith('LABEL:')and o['bbox']and norm(text(o['xml']))in['yes','no']];byid={o['id']:o['name']for o in found};byname={o['name']:o for o in found}
  if len(found)!=17 or set(byname)!=set(wanted):errors.append('node identity set or duplicate')
  for name,expected in wanted.items():
   o=byname.get(name)
   if not o:continue
   if o['type']!='sp' or norm(text(o['xml']))!=norm(expected):errors.append(name+' editable source text')
   if o['hidden']:errors.append(name+' hidden')
   b=o['bbox']
   if not b or min(b[2:])<=0 or b[0]<-12700 or b[1]<-12700 or b[0]+b[2]>size[0]+12700 or b[1]+b[3]>size[1]+12700:errors.append(name+' on-slide bounds')
   if not o['axis_aligned']:errors.append(name+' non-axis-aligned')
   if b:render_nodes.append({'name':name,'page':pi,'bbox_emu':b,'expected':expected})
  for i,a in enumerate(found):
   for b in found[i+1:]:
    if not a['bbox']or not b['bbox']:continue
    x,y,w,h=a['bbox'];u,v,c,d=b['bbox']
    if min(x+w,u+c)-max(x,u)>12700 and min(y+h,v+d)-max(y,v)>12700:errors.append(a['name']+'/'+b['name']+' overlapping nodes')
  got=[];groups={};routeids={o['id']:o['name']for o in objs if o['name'].startswith('ROUTE:')}
  for o in objs:
   if o['type']!='cxnSp':continue
   name=o['name'];base=name.split(':')[1]if name.startswith('SEG:')and len(name.split(':'))==3 else name
   groups.setdefault(base,[]).append(o)
  for name,links in groups.items():
   branch=re.search(r'(YES|NO|NEXT)$',name.strip(),re.I)
   if not branch:errors.append('connector branch name');continue
   parsed=[];arrow=[];invalid=False
   for o in links:
    x=o['xml'];st=x.find('.//a:stCxn',NS);en=x.find('.//a:endCxn',NS)
    if st is None or en is None:invalid=True;break
    a,b=st.get('id'),en.get('id')
    if any(v not in byid and v not in routeids for v in[a,b]):invalid=True;break
    if any(v in routeids and not routeids[v].startswith('ROUTE:'+name+':')for v in[a,b]):invalid=True;break
    head=x.find('p:spPr/a:ln/a:headEnd',NS);tail=x.find('p:spPr/a:ln/a:tailEnd',NS)
    h=head is not None and head.get('type','none')in['triangle','arrow','stealth'];t=tail is not None and tail.get('type','none')in['triangle','arrow','stealth']
    if h:arrow.append((len(parsed),a,b))
    if t:arrow.append((len(parsed),b,a))
    parsed.append((a,b))
   if invalid or len(arrow)!=1:errors.append(name+' attached chain requires one arrow');continue
   ix,target,current=arrow[0]
   if target not in byid:errors.append(name+' arrow must point at destination node');continue
   used={ix}
   while current not in byid:
    choices=[(j,b if a==current else a)for j,(a,b)in enumerate(parsed)if j not in used and current in[a,b]]
    if len(choices)!=1:invalid=True;break
    ix,current=choices[0];used.add(ix)
   if invalid or len(used)!=len(parsed):errors.append(name+' routing chain is branched/disconnected');continue
   got.append((byid[current],byid[target],branch[1].upper()))
   if branch[1].upper()in['YES','NO']:
    labels=[v for v in objs if v['name']=='LABEL:'+name]
    if len(labels)!=1 or labels[0]['type']!='sp' or norm(text(labels[0]['xml']))!=norm(branch[1]):errors.append('missing or incorrect visible branch label '+name)
  if len(got)!=22 or len(set(got))!=22 or set(got)!=want_edges:errors.append('directed graph/branch mismatch: '+str(sorted(set(got)^want_edges)))
  if not('nistsp800128'in norm(alltext)and ('2011'in alltext or'2019'in alltext)and'historical'in alltext.lower()and'exercise'in alltext.lower()):errors.append('source/disclosure missing')
 table_errors=[];heads=['ChangeID','Revision','CurrentNode','Attempt','Outcome','Ready'];tables=[t for t in result_tables if t and[norm(x)for x in t[0]]==[norm(x)for x in heads]]
 if len(tables)!=1:table_errors.append('one editable Readiness table required')
 else:
  rows=tables[0][1:];want={r[0]:r[:6]for r in truth['Readiness']};keys=[r[0].strip()for r in rows]
  if len(keys)!=12 or len(set(keys))!=12 or set(keys)!=set(want):table_errors.append('PPT result key set')
  for r in rows:
   if r[0].strip()not in want:continue
   b=want[r[0].strip()]
   for j,v in enumerate(b):
    actual=r[j].strip()if j<len(r)else''
    if j in[3,5]:
     try:ok=float(actual)==v
     except ValueError:ok=False
    else:ok=actual==str(v)
    if not ok:table_errors.append(f'PPT {b[0]} field {heads[j]}')
 return {'graph':errors,'table':table_errors,'render_nodes':render_nodes,'render_labels':render_labels,'size':size,'slides':len(ss)}
def rendered_text(pdf,info,out):
 """Rendered word-centre containment, not estimated font metrics or general occlusion QA."""
 import shutil
 failures=[];facts=[];pages=[]
 if shutil.which('pdftotext'):
  xml=Path(out).with_suffix('.bbox.html');subprocess.run(['pdftotext','-bbox',str(pdf),str(xml)],check=True,capture_output=True)
  root=E.parse(str(xml));ns={'h':'http://www.w3.org/1999/xhtml'}
  for page in root.findall('.//h:page',ns):
   pages.append({'width':float(page.get('width')),'height':float(page.get('height')),'words':[{'x0':float(c.get('xMin')),'x1':float(c.get('xMax')),'top':float(c.get('yMin')),'bottom':float(c.get('yMax')),'text':''.join(c.itertext())}for c in page.findall('h:word',ns)]})
  backend='pdftotext -bbox actual rendered words'
 else:
  # Local engineering only; final pinned verifier always has Poppler.
  import pdfplumber
  with pdfplumber.open(pdf)as doc:
   for page in doc.pages:pages.append({'width':page.width,'height':page.height,'words':page.chars})
  backend='pdfplumber local glyph engineering fallback'
 if len(pages)!=info['slides']:return ['render page count']
 for n in info['render_nodes']:
  page=pages[n['page']];x,y,w,h=n['bbox_emu'];sx=page['width']/info['size'][0];sy=page['height']/info['size'][1];box=[x*sx,y*sy,(x+w)*sx,(y+h)*sy]
  chars=[c for c in page['words']if box[0]-2<=((c['x0']+c['x1'])/2)<=box[2]+2 and box[1]-2<=((c['top']+c['bottom'])/2)<=box[3]+2]
  extracted=''.join(c['text']for c in chars);actual=norm(extracted);expected=norm(n['expected']);matched=actual==expected
  if not matched:
   match=re.fullmatch(r'((?:yes|no)*)'+re.escape(expected)+r'((?:yes|no)*)',actual)
   if match:
    from collections import Counter
    extras=Counter(re.findall('yes|no',match[1]+match[2]));near=[]
    for label in info.get('render_labels',[]):
     if label['page']!=n['page']:continue
     lx,ly,lw,lh=label['bbox_emu'];lb=[lx*sx,ly*sy,(lx+lw)*sx,(ly+lh)*sy]
     if min(box[2]+2,lb[2])-max(box[0]-2,lb[0])>=0 and min(box[3]+2,lb[3])-max(box[1]-2,lb[1])>=0:near.append(label['word'])
    available=Counter(near);matched=all(available[k]>=v for k,v in extras.items())
  facts.append({'node':n['name'],'bbox_pt':box,'rendered_text':extracted,'matches':matched})
  if not matched:failures.append(n['name']+' rendered text missing/outside node region')
 Path(out).write_text(json.dumps({'method':backend+'; word centres within native node bounds plus2pt','nodes':facts,'limitations':'No general raster occlusion/colour/contrast or fractional-glyph-clipping claim'},indent=2)+'\n');return failures
