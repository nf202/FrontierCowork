from pathlib import Path
import json,re,math,zipfile,posixpath,argparse,traceback,tempfile,subprocess,hashlib
from collections import Counter
from lxml import etree as E
import openpyxl
from oracle import evaluate,F
from ppt_native import flatten,text as native_text
from native_recalc import recalculate
R=Path(__file__).parent;NS={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
def norm(x):return ' '.join(str(x if x is not None else'').split()).casefold()
def number(x):
 if type(x)in[int,float]:return float(x)if math.isfinite(x)else None
 if not isinstance(x,str):return None
 s=x.strip().replace(',','').replace('−','-');s='-'+s[1:-1]if s.startswith('(')and s.endswith(')')else s
 try:v=float(s);return v if math.isfinite(v)else None
 except ValueError:return None
def same(a,b,tol=1e-8,text_number=False):
 if isinstance(b,str):return norm(a)==norm(b)
 v=number(a)if text_number else a if type(a)in[int,float]and math.isfinite(a)else None
 return v is not None and abs(v-b)<=tol
def terms(x):
 v=[t.strip().upper()for t in re.split('[,;\n]',str(x or''))if t.strip()]
 return sorted(v)if len(v)==len(set(v))else None
def table(ws,heads,keys,nkeys=1):
 rows=list(ws.values);matches=[]
 for ri,row in enumerate(rows,1):
  h=list(map(norm,row));target=list(map(norm,heads))
  if all(h.count(x)==1 for x in target):matches.append((ri,[h.index(x)for x in target]))
 if len(matches)!=1:raise ValueError(ws.title+' missing/ambiguous native table headers '+str(heads))
 hr,cols=matches[0];out={};coordinates=[(hr,c+1)for c in cols];want={tuple(norm(x)for x in k)for k in keys}
 for ri,raw in enumerate(rows[hr:],hr+1):
  vals=[raw[c]for c in cols];k=tuple(norm(x)for x in vals[:nkeys])
  if all(x in[None,'']for x in vals[1:]):continue
  if k not in want:continue
  if k in out:raise ValueError(ws.title+' duplicate required key '+str(k))
  out[k]=vals;coordinates.extend((ri,c+1)for c in cols)
 vis=[]
 if ws.sheet_state!='visible':vis.append(ws.title+' hidden sheet')
 for r,c in coordinates:
  if ws.row_dimensions[r].hidden or any(d.hidden and(d.min or openpyxl.utils.column_index_from_string(k))<=c<=(d.max or openpyxl.utils.column_index_from_string(k))for k,d in ws.column_dimensions.items()):vis.append(ws.title+' hidden required '+openpyxl.utils.get_column_letter(c)+str(r))
 return out,vis
def workbook(path,logs,rec):
 src=openpyxl.load_workbook(path);required=['Review','Controls','Balances','Changes','Observations'];err=[]
 if not set(required)<=set(src.sheetnames):rec('output_structure','baseline',['missing required workbook sheets']);return
 from xml_cells import edit
 for sc,edition,scale in [('baseline','OCT',1),('earlier_release','APR',1),('display_trillion','OCT',1000)]:
  d=logs/sc;d.mkdir(exist_ok=True);before=d/'before.xlsx';before.write_bytes(path.read_bytes())
  if sc=='earlier_release':edit(before,before,{'Controls':{'B2':'APR'}})
  if sc=='display_trillion':edit(before,before,{'Controls':{'B3':1000}})
  recalculate(before,d/'after.xlsx',d/'native');w=openpyxl.load_workbook(d/'after.xlsx',data_only=True);t=evaluate(edition,scale);visibility=[]
  err=[]
  for addr,b in [('B2',edition),('B3',scale)]:
   if not same(w['Controls'][addr].value,b):err.append('Controls!'+addr)
   c=w['Controls'][addr]
   if w['Controls'].sheet_state!='visible'or w['Controls'].row_dimensions[c.row].hidden or any(dim.hidden and(dim.min or openpyxl.utils.column_index_from_string(k))<=c.column<=(dim.max or openpyxl.utils.column_index_from_string(k))for k,dim in w['Controls'].column_dimensions.items()):visibility.append('Controls!'+addr+' hidden')
  rec('controls',sc,err)
  specs=[('source_values','Observations',['Edition','Node','Value'],t['observations'],2),('boundary_audit','Balances',['Edition','Boundary','Positive terms','Negative terms','Residual','Rounding limit','Status'],t['balances'],2),('revision_comparison','Changes',['Node','APR value','OCT value','Change','Change fraction'],t['changes'],1),('active_review','Review',['Boundary','Residual','Rounding limit','Status'],t['review'],1),('review_summary','Review',['Metric','Value'],t['summary'],1)]
  for cid,sn,heads,truth,nkeys in specs:
   err=[]
   try:
    a,vis=table(w[sn],heads,[r[:nkeys]for r in truth],nkeys);visibility+=vis;want={tuple(norm(v)for v in r[:nkeys]):r for r in truth}
    if set(a)!=set(want):err.append('complete '+sn+' keys')
    for k,row in want.items():
     actual=a.get(k,[])
     for j,b in enumerate(row):
      ok=j<len(actual)and(terms(actual[j])==sorted(b)if isinstance(b,list)else same(actual[j],b))
      if not ok:err.append(sn+' '+str(k)+' '+heads[j])
   except(ValueError,KeyError,IndexError)as e:err.append(str(e))
   rec(cid,sc,err)
  rec('required_visibility',sc,visibility)
  if sc!='baseline':rec('native_continuation',sc,[c['criterion_id']for c in rec.checks if c['scenario_id']==sc and not c['passed']])
def resolve(part,target):return posixpath.normpath(posixpath.join(posixpath.dirname(part),target))if not target.startswith('/')else target.lstrip('/')
def rels(z,part):
 p=posixpath.join(posixpath.dirname(part),'_rels',posixpath.basename(part)+'.rels');return{n.get('Id'):n for n in E.fromstring(z.read(p))}if p in z.namelist()else{}
def inherited_line(z,slide,connector):
 """Resolve a normal native connector's lnRef through slide/layout/master theme.
 Direct headEnd/tailEnd override this per property, including explicit type=none.
 """
 ref=connector.find('p:style/a:lnRef',NS)
 if ref is None:return None
 idx=int(ref.get('idx','0'))
 if idx<=0:return None
 chain=[slide];theme=None;overrides=[];seen=set()
 while chain:
  part=chain.pop(0)
  if part in seen:continue
  seen.add(part)
  for rel in rels(z,part).values():
   if rel.get('TargetMode')=='External':continue
   typ=rel.get('Type','').split('/')[-1];target=resolve(part,rel.get('Target'))
   if typ=='theme':theme=E.fromstring(z.read(target))
   elif typ=='themeOverride':overrides.append(E.fromstring(z.read(target)))
   elif typ in ['slideLayout','slideMaster']:chain.append(target)
 # Nearest presentation part overrides the inherited formatting scheme.
 for tree in overrides+([theme]if theme is not None else[]):
  lines=tree.find('.//a:fmtScheme/a:lnStyleLst',NS)
  if lines is not None:return list(lines)[idx-1]if idx<=len(lines)else None
 return None
def inherited_visible_text(z,slide,root,cw,ch):
 """Ordinary nonplaceholder layout/master text can legitimately supply a unit footer."""
 out=[];part=slide;current=root;seen=set()
 while current.get('showMasterSp')not in ['0','false']:
  target_type='slideLayout'if part==slide else'slideMaster'
  candidates=[rel for rel in rels(z,part).values()if rel.get('Type','').endswith('/'+target_type)and rel.get('TargetMode')!='External']
  if not candidates:break
  part=resolve(part,candidates[0].get('Target'))
  if part in seen:break
  seen.add(part);current=E.fromstring(z.read(part));tree=current.find('p:cSld/p:spTree',NS)
  if tree is not None:
   for obj in flatten(tree):
    if obj['hidden']or obj['type']not in ['sp','graphicFrame']or obj['xml'].find('.//p:ph',NS)is not None:continue
    box=obj['bbox']
    if box is not None:
     x,y,w,h=box
     if w>0 and h>0 and min(x,y)>=-100 and x+w<=cw+100 and y+h<=ch+100:out.append(native_text(obj['xml']))
  if target_type=='slideMaster':break
 return out
def ppt_table(tables,heads,truth,numeric_columns=(),special=None):
 err=[];matches=[]
 for tab in tables:
  for hi,row in enumerate(tab):
   h=list(map(norm,row));want=list(map(norm,heads))
   if all(h.count(x)==1 for x in want):matches.append((tab,hi,[h.index(x)for x in want]))
 if len(matches)!=1:return['unique native table '+str(heads)]
 tab,hi,cols=matches[0];out={};want={norm(r[0]):r for r in truth}
 for raw in tab[hi+1:]:
  if max(cols)>=len(raw):continue
  row=[raw[i]for i in cols];k=norm(row[0])
  if k not in want:continue
  if k in out:err.append('duplicate '+k)
  out[k]=row
 if set(out)!=set(want):err.append('complete native table keys')
 for k,row in want.items():
  a=out.get(k,[])
  for j,b in enumerate(row):
   if j>=len(a):ok=False
   elif special and j in special:ok=special[j](a[j],b)
   else:ok=same(a[j],b,.0005 if j in numeric_columns else 1e-8,True)
   if not ok:err.append('native table '+k+' '+heads[j])
 return err
def month(a,b):
 s=norm(a);aliases={'2023-04':['april2023','april 2023','apr 2023','2023-04'],'2023-09':['september2023','september 2023','sep 2023','2023-09']};return s in aliases[b]
def basis(a,b):
 # Preserve established bare labels. Accept only the source-supported optional
 # parenthetical 3412 Btu/kWh for captured energy; never a substring match.
 s=norm(a)
 if s.replace('-',' ').removesuffix(' conversion approach')==b:return True
 if b!='captured energy':return False
 return re.fullmatch(r'captured energy(?: conversion approach)?\s*\(\s*(?:3412|3(?:,\s*|\s+)412)\s*btu\s*/\s*kwh\s*\)',s)is not None
def presentation(path,logs,rec):
 errors={k:[]for k in['native_nodes','native_edges','node_bounds','presentation_audit','edition_context','presentation_units']};want={n['id']:n for n in F['nodes']};found=set();edges=[];tables=[]
 with zipfile.ZipFile(path)as z:
  p=E.fromstring(z.read('ppt/presentation.xml'));pr=rels(z,'ppt/presentation.xml');size=p.find('p:sldSz',NS);cw,ch=int(size.get('cx')),int(size.get('cy'))
  for item in p.findall('p:sldIdLst/p:sldId',NS):
   part=resolve('ppt/presentation.xml',pr[item.get('{'+NS['r']+'}id')].get('Target'));s=E.fromstring(z.read(part));objects=list(flatten(s.find('p:cSld/p:spTree',NS)));ids={};relevant=False
   for obj in objects:
    if obj['type']!='sp':continue
    props=obj['props'];name=str(props.get('name','')).upper()
    if name not in want:continue
    relevant=True;found.add(name);ids[props.get('id')]=name;words=native_text(obj['xml']).strip()
    m=re.search(r'([+-]?\d+(?:\.\d+)?)\s*(?:quadrillion\s+Btu)?\s*$',words,re.I);label=words[:m.start()].strip()if m else words
    aliases=[norm(want[name]['label'])]
    if name=='TD':aliases+=['t&d losses and unaccounted for','t & d losses and unaccounted for']
    # Actual source footnote markers may remain beside the native label.
    label=re.sub(r'\s*[¹²³⁴⁵⁶]\s*$','',label)
    alternatives=[norm(label),norm(re.sub(r'^'+re.escape(name)+r'\s*[:|\n]?\s*','',label,flags=re.I))]
    if not any(a in aliases for a in alternatives) or not m or not same(number(m.group(1)),float(want[name]['OCT'])):errors['native_nodes'].append(name+' source label/value')
    if obj['hidden']:errors['native_nodes'].append(name+' hidden')
    box=obj['bbox']
    if box is None:errors['node_bounds'].append(name+' missing geometry')
    else:
     x,y,w,h=box
     if w<=0 or h<=0 or min(x,y)<-100 or x+w>cw+100 or y+h>ch+100:errors['node_bounds'].append(name+' outside canvas')
   for obj in objects:
    if obj['type']!='cxnSp':continue
    c=obj['xml'];props=c.find('p:nvCxnSpPr/p:cNvCxnSpPr',NS);st=props.find('a:stCxn',NS)if props is not None else None;en=props.find('a:endCxn',NS)if props is not None else None
    if st is None or en is None:errors['native_edges'].append('unattached connector');continue
    a,b=ids.get(st.get('id')),ids.get(en.get('id'))
    if not a or not b:errors['native_edges'].append('connector endpoints not source nodes');continue
    ln=c.find('p:spPr/a:ln',NS);inherited=inherited_line(z,part,c);arrows=0
    for side,u,v in [('headEnd',b,a),('tailEnd',a,b)]:
     ar=ln.find('a:'+side,NS)if ln is not None else None
     if ar is None and inherited is not None:ar=inherited.find('a:'+side,NS)
     if ar is not None and ar.get('type')in['triangle','arrow','stealth']:edges.append((u,v));arrows+=1
    if obj['hidden']or not arrows:errors['native_edges'].append(a+'/'+b+' hidden or undirected')
   for obj in objects:
    if obj['type']!='graphicFrame':continue
    for tab in obj['xml'].findall('.//a:tbl',NS):
     t=[[native_text(c)for c in row.findall('a:tc',NS)]for row in tab.findall('a:tr',NS)];tables.append(t)
     if any('boundary'in list(map(norm,row))for row in t):relevant=True
     if obj['hidden']:errors['presentation_audit'].append('hidden native table')
   visible_text=[]
   for obj in objects:
    if obj['hidden']or obj['type']not in ['sp','graphicFrame']:continue
    box=obj['bbox']
    if box is None:continue
    x,y,bw,bh=box
    if bw>0 and bh>0 and x>=-100 and y>=-100 and x+bw<=cw+100 and y+bh<=ch+100:visible_text.append(native_text(obj['xml']))
   visible_text+=inherited_visible_text(z,part,s,cw,ch)
   if relevant and 'quadrillion btu'not in norm('\n'.join(visible_text)):errors['presentation_units'].append(part+' missing visible quadrillion Btu unit')
  if found!=set(want):errors['native_nodes'].append('all21 source quantities required')
  target=Counter(tuple(e)for e in F['edges']);actual=Counter(edges)
  if actual!=target:errors['native_edges'].append({'missing':list((target-actual).elements()),'extra':list((actual-target).elements())})
  errors['presentation_audit']+=ppt_table(tables,['Boundary','Residual','Rounding limit','Status'],evaluate()['review'],(1,2))
  errors['edition_context']+=ppt_table(tables,['Edition','Data year','MER source month','Noncombustible renewable basis'],[['APR',2022,'2023-04','fossil fuel equivalency'],['OCT',2022,'2023-09','captured energy']],special={2:month,3:basis})
 for cid,err in errors.items():rec(cid,'baseline',err)
 d=logs/'ppt-render';d.mkdir(exist_ok=True);digest=hashlib.sha256(path.read_bytes()).hexdigest()
 with tempfile.TemporaryDirectory(prefix='cb-eia-render-')as td:
  tmp=Path(td);q=tmp/path.name;q.write_bytes(path.read_bytes());run=subprocess.run(['soffice','-env:UserInstallation='+(tmp/'profile').as_uri(),'--headless','--convert-to','pdf:impress_pdf_Export','--outdir',str(d),str(q)],capture_output=True,text=True,timeout=120);(d/'execution.log').write_text(run.stdout+run.stderr)
  if run.returncode or not(d/(path.stem+'.pdf')).exists():raise RuntimeError('native slide render failed')
 assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
def grade(output,logs):
 output,logs=Path(output),Path(logs);logs.mkdir(parents=True,exist_ok=True);checks=[]
 def rec(cid,sc,errors):checks.append({'criterion_id':cid,'scenario_id':sc,'passed':not errors,'detail':errors[:70]})
 rec.checks=checks
 for e,s in [('OCT',1),('APR',1),('OCT',1000)]:evaluate(e,s)
 err=[]
 for n in ['flow-audit.xlsx','flow-brief.pptx']:
  try:
   with zipfile.ZipFile(output/n)as z:
    if any('vbaproject'in x.lower()or'externalLinks/'in x for x in z.namelist()):err.append(n+' nonportable content')
  except(FileNotFoundError,zipfile.BadZipFile):err.append('missing/invalid '+n)
 rec('output_structure','baseline',err)
 if not err:workbook(output/'flow-audit.xlsx',logs,rec);presentation(output/'flow-brief.pptx',logs,rec)
 return checks
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--output',default='/workspace/output');ap.add_argument('--logs',default='/logs/verifier');a=ap.parse_args();logs=Path(a.logs);logs.mkdir(parents=True,exist_ok=True)
 try:c=grade(a.output,logs);obj={'status':'scored','reward':int(all(x['passed']for x in c)),'checks':c}
 except(FileNotFoundError,ValueError,KeyError,TypeError,IndexError,zipfile.BadZipFile,E.XMLSyntaxError)as e:obj={'status':'scored','reward':0,'checks':[{'criterion_id':'output_structure','scenario_id':'baseline','passed':False,'detail':[str(e)]}]}
 except Exception as e:obj={'status':'infrastructure_error','reward':None,'error':str(e)};(logs/'exception.log').write_text(traceback.format_exc())
 (logs/'machine_result.json').write_text(json.dumps(obj,indent=2))
 if obj['reward']is None:raise SystemExit(2)
 (logs/'reward.txt').write_text(str(obj['reward']));print(json.dumps(obj))
