import argparse,csv,json,shutil,sqlite3,subprocess,time,zipfile,io,re,socket,tempfile
from contextlib import contextmanager
from pathlib import Path
from xml.etree import ElementTree as ET
import openpyxl
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
def safe_copy(src,dst):
    src,dst=Path(src),Path(dst)
    if src.resolve()!=dst.resolve(): shutil.copy2(src,dst)
R=['New South Wales','Victoria','Queensland','South Australia','Western Australia','Tasmania','Northern Territory','Australian Capital Territory'];Y=['2019-20','2023-24'];H=['region','year','expenditure_m','volume_ml','households','fee_per_kl','expenditure_per_household'];B=['region','is_included','expenditure_start_m','expenditure_end_m','volume_start_ml','volume_end_ml','fee_start_per_kl','fee_end_per_kl','fee_effect_m','volume_effect_m','total_change_m']
def preserve_protected_markup(src,out):
 """Restore the author's comment and valid range/bookmark around its text."""
 zs=zipfile.ZipFile(src);zo=zipfile.ZipFile(out);files={n:zo.read(n) for n in zo.namelist()}
 for n in ('word/comments.xml','word/_rels/document.xml.rels','[Content_Types].xml'):
  if n in zs.namelist():files[n]=zs.read(n)
 zo.close();zs.close()
 W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
 root=ET.fromstring(files['word/document.xml']);parents={c:p for p in root.iter() for c in p}
 target=None
 for text in root.iter(W+'t'):
  if text.text=='RETAINED LIMITATION: descriptive research is not causal or regulatory advice.':target=text;break
 if target is None:raise RuntimeError('protected limitation text is missing from report.docx')
 run=parents[target];para=parents[run]
 for child in list(para):
  if child.tag in (W+'bookmarkStart',W+'bookmarkEnd',W+'commentRangeStart',W+'commentRangeEnd') and (child.get(W+'id')=='0' or child.get(W+'name')=='RetainedLimitation'):para.remove(child)
 idx=list(para).index(run)
 para.insert(idx,ET.Element(W+'commentRangeStart',{W+'id':'0'}));para.insert(idx+1,ET.Element(W+'bookmarkStart',{W+'id':'0',W+'name':'RetainedLimitation'}))
 para.insert(idx+3,ET.Element(W+'bookmarkEnd',{W+'id':'0'}));para.insert(idx+4,ET.Element(W+'commentRangeEnd',{W+'id':'0'}))
 if not any(e.get(W+'id')=='0' for e in root.iter(W+'commentReference')):
  rr=ET.Element(W+'r');ET.SubElement(rr,W+'commentReference',{W+'id':'0'});para.insert(idx,rr)
 files['word/document.xml']=ET.tostring(root,encoding='utf-8',xml_declaration=True)
 m=io.BytesIO();w=zipfile.ZipFile(m,'w',zipfile.ZIP_DEFLATED)
 for n,b in files.items():w.writestr(n,b)
 w.close();out.write_bytes(m.getvalue())
def update_docx_chart(path,rows):
 import posixpath
 from openpyxl.utils.cell import range_boundaries,get_column_letter
 C='{http://schemas.openxmlformats.org/drawingml/2006/chart}';RNS='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
 with zipfile.ZipFile(path) as z:files={n:z.read(n) for n in z.namelist()}
 rels={e.get('Id'):e.get('Target') for e in ET.fromstring(files['word/_rels/document.xml.rels'])}
 ident=ET.fromstring(files['word/document.xml']).find('.//'+C+'chart').get(RNS+'id')
 cp=posixpath.normpath(posixpath.join('word',rels[ident]));chart=ET.fromstring(files[cp]);series=chart.find('.//'+C+'ser')
 rp=posixpath.join(posixpath.dirname(cp),'_rels',posixpath.basename(cp)+'.rels');rels={e.get('Id'):e.get('Target') for e in ET.fromstring(files[rp])}
 ep=posixpath.normpath(posixpath.join(posixpath.dirname(cp),rels[chart.find(C+'externalData').get(RNS+'id')]))
 book=openpyxl.load_workbook(io.BytesIO(files[ep]))
 for section,values,cachetag in [('cat',[r['region']+' / '+r['year'] for r in rows],'strCache'),('val',[r['fee_per_kl'] for r in rows],'numCache')]:
  node=series.find(C+section);f=node.find('.//'+C+'f');sheet,area=f.text.rsplit('!',1);ws=book[sheet.strip("'").replace("''", "'")];c0,r0,c1,r1=range_boundaries(area)
  horizontal=r0==r1 and c0!=c1
  for row in ws[area.replace('$','')]:
   for cell in row:cell.value=None
  for i,value in enumerate(values):ws.cell(r0 if horizontal else r0+i,c0+i if horizontal else c0,value)
  endcol=c0+len(values)-1 if horizontal else c0;endrow=r0 if horizontal else r0+len(values)-1
  f.text=sheet+'!$'+get_column_letter(c0)+'$'+str(r0)+':$'+get_column_letter(endcol)+'$'+str(endrow)
  cache=node.find('.//'+C+cachetag);cache.clear()
  if cachetag=='numCache':ET.SubElement(cache,C+'formatCode').text='General'
  ET.SubElement(cache,C+'ptCount',{'val':str(len(values))})
  for i,v in enumerate(values):
   if v is not None:ET.SubElement(ET.SubElement(cache,C+'pt',{'idx':str(i)}),C+'v').text=str(v)
 mem=io.BytesIO();book.save(mem);files[ep]=mem.getvalue();files[cp]=ET.tostring(chart,encoding='utf-8',xml_declaration=True)
 with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
  for n,data in files.items():z.writestr(n,data)
def normalize_docx_for_writer(path):
 # The supplied OOXML package is accepted by python-docx but not directly by
 # LibreOffice 7.4. A no-op round trip normalizes package metadata while
 # retaining bookmarks, comments, charts, and embedded workbooks.
 path=Path(path)
 with tempfile.NamedTemporaryFile(prefix='q64-docx-',suffix='.docx',dir=path.parent,delete=False) as f:tmp=Path(f.name)
 try:
  Document(path).save(tmp);tmp.replace(path)
 finally:
  if tmp.exists():tmp.unlink()
@contextmanager
def office_listener():
 with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
 with tempfile.TemporaryDirectory(prefix='q64-lo-profile-') as profile:
  cmd=['soffice',f'-env:UserInstallation={Path(profile).resolve().as_uri()}','--headless',f'--accept=socket,host=localhost,port={port};urp;StarOffice.ServiceManager','--norestore','--nofirststartwizard']
  proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  try:
   import uno
   from com.sun.star.connection import NoConnectException
   deadline=time.time()+20
   while True:
    if proc.poll() is not None:
     stdout,stderr=proc.communicate();raise RuntimeError(f'LibreOffice listener exited ({proc.returncode}): {stdout}\n{stderr}')
    try:
     local=uno.getComponentContext();resolver=local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',local);resolver.resolve(f'uno:socket,host=localhost,port={port};urp;StarOffice.ComponentContext');break
    except NoConnectException:
     if time.time()>=deadline:raise RuntimeError('timed out waiting for LibreOffice UNO listener')
     time.sleep(.2)
   yield port
  finally:
   if proc.poll() is None:
    proc.terminate()
    try:proc.wait(timeout=10)
    except subprocess.TimeoutExpired:proc.kill();proc.wait()
def export_pdf(docx,target):
 target=Path(target)
 with tempfile.TemporaryDirectory(prefix='q64-pdf-') as td,tempfile.TemporaryDirectory(prefix='q64-writer-profile-') as profile:
  cmd=['libreoffice',f'-env:UserInstallation={Path(profile).resolve().as_uri()}','--headless','--norestore','--nofirststartwizard','--convert-to','pdf:writer_pdf_Export','--outdir',td,str(Path(docx).resolve())]
  p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=120)
  made=Path(td)/(Path(docx).stem+'.pdf')
  if p.returncode or not made.is_file():raise RuntimeError(f'Writer PDF export failed ({p.returncode}): {p.stdout}\n{p.stderr}')
  data=made.read_bytes();pages=len(re.findall(rb'/Type\s*/Page\b',data))
  if len(data)<1000 or not data.startswith(b'%PDF-') or b'%%EOF' not in data[-1024:] or pages<1:raise RuntimeError(f'Writer produced an invalid PDF: bytes={len(data)}, pages={pages}; stdout={p.stdout}; stderr={p.stderr}')
  shutil.copy2(made,target)

import math
from html import escape

def number(x):
 try:
  v=float(x);return v if math.isfinite(v) else None
 except (ValueError,TypeError):return None

def sum_known(values):
 return sum(values) if values and all(x is not None for x in values) else None

def extract(p):
 s=openpyxl.load_workbook(p,data_only=True)['Table 1.2'];rows=[];published=[]
 for reg in R+['Australia']:
  for year in Y:
   col=next(c.column for c in s[5] if c.value==year)
   d={'region':reg,'year':year};pub={'region':reg,'year':year}
   mapping={'Expenditure by households':'expenditure_m','Volume of water used by households':'volume_ml','Estimated number of households at 30 June':'households','Expenditure per kL of water used by households (c)':'published_fee_per_kl','Total household expenditure per household':'published_per_household'}
   for cells in s.iter_rows(min_row=6,max_row=131,max_col=15):
    if cells[0].value!=reg or cells[2].value not in mapping:continue
    k=mapping[cells[2].value]
    if k!='households' and cells[3].value!='Distributed':continue
    cell=s.cell(cells[0].row,col);d[k]=number(cell.value);d[k+'_source']='Table 1.2!'+cell.coordinate
   pub.update({k:v for k,v in d.items() if k not in ('fee_per_kl','expenditure_per_household')});published.append(pub)
   if reg in R:rows.append({k:v for k,v in d.items() if not k.startswith('published_')})
 return rows,published

def calc(rows):
 for r in rows:
  e,v,h=(r[k] for k in ('expenditure_m','volume_ml','households'))
  r['fee_per_kl']=e*1000/v if e is not None and v is not None and v>0 else None
  r['expenditure_per_household']=e*1e6/h if e is not None and h is not None and h>0 else None
 return rows

def bridge(rows,inc):
 by={(r['region'],r['year']):r for r in rows};out=[]
 for reg in R:
  a,b=[by[reg,y] for y in Y];e0,e1=a['expenditure_m'],b['expenditure_m'];v0,v1=a['volume_ml'],b['volume_ml'];p0,p1=a['fee_per_kl'],b['fee_per_kl'];ok=all(x is not None for x in [p0,p1,v0,v1])
  out.append(dict(zip(B,[reg,reg in inc,e0,e1,v0,v1,p0,p1,(v0+v1)*(p1-p0)/2000 if ok else None,(p0+p1)*(v1-v0)/2000 if ok else None,e1-e0 if e0 is not None and e1 is not None else None])))
 selected=[r for r in out if r['is_included']];total={'region':'selected_total','is_included':True}
 for f in B[2:6]+B[8:]:total[f]=sum_known([r[f] for r in selected])
 for suffix in ['start','end']:
  e,v=total['expenditure_'+suffix+'_m'],total['volume_'+suffix+'_ml'];total['fee_'+suffix+'_per_kl']=e*1000/v if e is not None and v is not None and v>0 else None
 return out+[total]

def connect(port):
 import uno
 from com.sun.star.beans import PropertyValue
 def p(k,v):q=PropertyValue();q.Name=k;q.Value=v;return q
 local=uno.getComponentContext();resolver=local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',local);ctx=resolver.resolve(f'uno:socket,host=localhost,port={port};urp;StarOffice.ComponentContext')
 return ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',ctx),p,uno

def canonical(key,value):
 s=str(value).strip()
 if key=='region':return dict(zip(['NSW','VIC','QLD','SA','WA','TAS','NT','ACT'],R)).get(s.upper(),s)
 if key=='year':
  m=re.fullmatch(r'(\d{4})\s*[-–—/]\s*(\d{2}|\d{4})',s)
  if m:return m[1]+'-'+m[2][-2:]
 return s

def source_panel(sheet):
 cursor=sheet.createCursor();cursor.gotoEndOfUsedArea(False);panel={};aux=[]
 for i in range(1,cursor.RangeAddress.EndRow+1):
  raw=list(sheet.getCellRangeByPosition(0,i,7,i).getDataArray()[0])
  if not any(str(x) for x in raw):continue
  reg,year=canonical('region',raw[0]),canonical('year',raw[1])
  if reg not in R or year not in Y:aux.append(raw);continue
  key=(reg,year)
  if key in panel:raise ValueError('duplicate study entity: '+str(key))
  d={'region':reg,'year':year}
  for j,k in enumerate(['expenditure_m','volume_ml','households'],2):
   c=sheet.getCellByPosition(j,i);d[k]=number(c.String) if c.getType().value=='TEXT' else (c.Value if c.String and c.getError()==0 else None)
   d[k+'_source']=str(raw[j+3])
  panel[key]=d
 missing={(r,y) for r in R for y in Y}-set(panel)
 if missing:raise ValueError('missing study entities: '+str(sorted(missing)))
 return [panel[r,y] for r in R for y in Y],aux

def read_current(path,port):
 desk,p,uno=connect(port);doc=desk.loadComponentFromURL(path.resolve().as_uri(),'_blank',0,(p('Hidden',True),));doc.calculateAll();rows=[]
 try:
  rows,_=source_panel(doc.Sheets.getByName('Source'))
  se=doc.Sheets.getByName('Selection');cu=se.createCursor();cu.gotoEndOfUsedArea(False);selection={}
  for i in range(1,cu.RangeAddress.EndRow+1):
   region=canonical('region',se.getCellByPosition(0,i).String);flag=se.getCellByPosition(1,i)
   if not region and not flag.String:continue
   if region not in R or region in selection:raise ValueError('wrong or duplicate Selection entity')
   value=number(flag.String)
   if value not in (0,1):raise ValueError('Selection must use 0/1')
   selection[region]=value
  if set(selection)!=set(R):raise ValueError('missing Selection entities')
  inc=[r for r in R if selection[r]==1]
  pub=doc.Sheets.getByName('Published');headers=[pub.getCellByPosition(j,0).String for j in range(9)];published=[]
  for i in range(1,19):
   d={}
   for j,k in enumerate(headers):
    c=pub.getCellByPosition(j,i);d[k]=c.String if j<2 or k.endswith('_source') else (c.Value if c.String else None)
   published.append(d)
  return rows,inc,published
 finally:doc.close(True)

def uno_update(path,rows,inc,published,port):
 desk,p,uno=connect(port);doc=desk.loadComponentFromURL(path.resolve().as_uri(),'_blank',0,(p('Hidden',True),));ss=doc.Sheets
 def sh(n):
  if not ss.hasByName(n):ss.insertNewByName(n,ss.getCount())
  return ss.getByName(n)
 def write(sheet,data):
  data=[tuple('' if v is None else v for v in row) for row in data];sheet.getCellRangeByPosition(0,0,len(data[0])-1,len(data)-1).setDataArray(tuple(data))
 def formulas(sheet,row,values):sheet.getCellRangeByPosition(0,row-1,len(values)-1,row-1).setFormulaArray((tuple(values),))
 try:
  src,su,se,cb,ag,pub,chartdata=[sh(n) for n in ['Source','Summary','Selection','CostBridge','Aggregate','Published','ChartData']]
  try:_,auxiliary=source_panel(src)
  except ValueError:
   # Initial blank template has no study panel. Never reached on workbook refresh,
   # which validates the current panel before entering uno_update.
   auxiliary=[]
  cursor=src.createCursor();cursor.gotoEndOfUsedArea(False);src.getCellRangeByPosition(0,0,7,cursor.RangeAddress.EndRow).clearContents(1023)
  write(src,[['region','year','expenditure_m','volume_ml','households','expenditure_source','volume_source','households_source']]+[[r[k] for k in ['region','year','expenditure_m','volume_ml','households','expenditure_m_source','volume_ml_source','households_source']] for r in rows]+auxiliary)
  write(su,[H+['entity_key']])
  for i in range(2,18):formulas(su,i,[f'=Source.A{i}',f'=Source.B{i}']+[f'=IF(ISNUMBER(Source.{c}{i});Source.{c}{i};"")' for c in 'CDE']+[f'=IF(AND(ISNUMBER(C{i});ISNUMBER(D{i});D{i}>0);C{i}*1000/D{i};"")',f'=IF(AND(ISNUMBER(C{i});ISNUMBER(E{i});E{i}>0);C{i}*1000000/E{i};"")',f'=A{i}&" / "&B{i}'])
  write(se,[['region','included']]+[[r,int(r in inc)] for r in R]);write(cb,[B])
  for j in range(2,10):
   a=2+(j-2)*2;b=a+1
   formulas(cb,j,[f'=Summary.A{a}',f'=Selection.B{j}']+[f'=IF(ISNUMBER(Summary.{c}{i});Summary.{c}{i};"")' for c,i in [('C',a),('C',b),('D',a),('D',b),('F',a),('F',b)]]+[f'=IF(COUNT(E{j}:H{j})=4;(E{j}+F{j})*(H{j}-G{j})/2000;"")',f'=IF(COUNT(E{j}:H{j})=4;(G{j}+H{j})*(F{j}-E{j})/2000;"")',f'=IF(COUNT(C{j}:D{j})=2;D{j}-C{j};"")'])
  values=['selected_total','=1']
  for c in 'CDEF':values.append(f'=IF(COUNTIFS(B2:B9;1;{c}2:{c}9;"<>")=SUM(B2:B9);SUMIF(B2:B9;1;{c}2:{c}9);"")')
  values += ['=IF(AND(ISNUMBER(C10);ISNUMBER(E10);E10>0);C10*1000/E10;"")','=IF(AND(ISNUMBER(D10);ISNUMBER(F10);F10>0);D10*1000/F10;"")']
  for c in 'IJK':values.append(f'=IF(SUMPRODUCT(B2:B9;ISNUMBER({c}2:{c}9))=SUM(B2:B9);SUMIF(B2:B9;1;{c}2:{c}9);"")')
  # COUNTIFS "<>" may count formula-empty strings differently across engines; use ISNUMBER for all totals.
  for idx,c in enumerate('CDEF',2):values[idx]=f'=IF(SUMPRODUCT(B2:B9;ISNUMBER({c}2:{c}9))=SUM(B2:B9);SUMIF(B2:B9;1;{c}2:{c}9);"")'
  formulas(cb,10,values)
  write(ag,[['year','expenditure_m','volume_ml','households','fee_per_kl','expenditure_per_household']])
  for j,y in enumerate(Y,2):
   f=[y]
   for c in 'CDE':f.append(f'=IF(SUMPRODUCT((Summary.B2:B17=A{j})*ISNUMBER(Summary.{c}2:{c}17))=8;SUMIF(Summary.B2:B17;A{j};Summary.{c}2:{c}17);"")')
   f += [f'=IF(AND(ISNUMBER(B{j});ISNUMBER(C{j});C{j}>0);B{j}*1000/C{j};"")',f'=IF(AND(ISNUMBER(B{j});ISNUMBER(D{j});D{j}>0);B{j}*1000000/D{j};"")'];formulas(ag,j,f)
  ph=['region','year','expenditure_m','volume_ml','households','published_fee_per_kl','published_per_household','published_fee_per_kl_source','published_per_household_source'];write(pub,[ph]+[[r.get(k) for k in ph] for r in published])
  chartdata.getCellRangeByName('A1:B40').clearContents(1023);write(chartdata,[['entity','fee_per_kl']]);j=2
  for i,r in enumerate(rows,2):
   if r['region'] in inc:formulas(chartdata,j,[f'=Summary.H{i}',f'=IF(ISNUMBER(Summary.F{i});Summary.F{i};NA())']);j+=1
  presentation=ss.getByName('Presentation');chart=presentation.Charts.getByName('ResearchChart');chart.setRanges((chartdata.getCellRangeByPosition(0,0,1,j-2).RangeAddress,));chart.HasColumnHeaders=True;chart.HasRowHeaders=True
  # Make source and presentation usable while retaining protected objects.
  for sheet in [src,su,se,cb,ag,pub,chartdata]:
   sheet.getCellRangeByPosition(0,0,12,0).CharWeight=150;sheet.Columns.getByIndex(0).Width=5200
   for ci in range(1,12):sheet.Columns.getByIndex(ci).Width=2600
  doc.calculateAll();doc.store()
 finally:doc.close(True)

def docout(src,out,rows,br,inc,published,alternative=False):
 d=Document(src)
 # Convert the retained floating chart to inline flow; only placement/size changes.
 for anchor in list(d._element.xpath('.//wp:anchor')):
  inline=OxmlElement('wp:inline')
  for child in list(anchor):
   if child.tag.rsplit('}',1)[-1] in ['extent','effectExtent','docPr','cNvGraphicFramePr','graphic']:inline.append(child)
  anchor.getparent().replace(anchor,inline)
 from docx.enum.style import WD_STYLE_TYPE
 for n in ['Heading 1','Heading 2']:
  if n not in d.styles:
   st=d.styles.add_style(n,WD_STYLE_TYPE.PARAGRAPH);st.font.bold=True;st.font.size=Pt(15 if n.endswith('1') else 12)
 # Retain first paragraph (contains bookmark/comment anchors) and the existing chart.
 first=d.paragraphs[0]
 for run in first.runs:
  if 'Analysis pending.' in run.text:run.text=run.text.replace('Analysis pending. Replace this paragraph with evidence-based findings.','')
  if run.text.startswith('P27 current scope:'):run.text=''
 first.add_run('P27 current scope: '+', '.join(inc)+'.')
 # Generated blocks have a distinctive paragraph style marker; existing first paragraph/chart survives.
 for node in list(d._element.body):
  if node.tag.endswith('}tbl'):d._element.body.remove(node)
  elif node.tag.endswith('}p') and node is not first._element and not node.xpath('.//w:drawing'):d._element.body.remove(node)
 for section in d.sections:
  section.orientation=WD_ORIENT.LANDSCAPE;section.page_width=Inches(11.7);section.page_height=Inches(8.3);section.left_margin=Inches(.55);section.right_margin=Inches(.55)
 style=d.styles['Normal'];style.font.name='Liberation Sans';style.font.size=Pt(10)
 for inline in d.inline_shapes:
  inline._inline.extent.cx=Inches(10);inline._inline.extent.cy=Inches(2.8)
 total=br[-1]
 def fmt(x,dp=2):return 'unavailable' if x is None else f'{x:,.{dp}f}'
 d.add_page_break();d.add_heading('Household distributed-water expenditure | 2019–20 to 2023–24',1)
 d.add_paragraph('This is a constructed research handoff using frozen ABS Water Account, Australia 2023–24, Table 1.2. The existing rate chart follows the current selection; the complete eight-region baseline tables remain available. Units: nominal Australian dollars; $m = million dollars; ML = thousand kL. Source cells and official published ratios are retained in the workbook and evidence table.')
 money=lambda x:'not estimable' if x is None else '$'+fmt(x)+'m'
 rate=lambda x:'not estimable' if x is None else '$'+fmt(x,4)+'/kL'
 d.add_paragraph(f'For the current {len(inc)}-region selection, expenditure changes from {money(total["expenditure_start_m"])} to {money(total["expenditure_end_m"])}, a net change of {money(total["total_change_m"])}. Summed regional spending-rate contributions are {money(total["fee_effect_m"])} and volume contributions {money(total["volume_effect_m"])}. The selection-weighted rate moves from {rate(total["fee_start_per_kl"])} to {rate(total["fee_end_per_kl"])}.')
 missing=[r['region']+' '+r['year'] for r in rows if r['region'] in inc and r['fee_per_kl'] is None]
 if missing:d.add_paragraph('Incomplete expenditure or usable-volume input for: '+', '.join(missing)+'. The affected rate and both regional contributions cannot be estimated; therefore the selected contribution totals are also unavailable. Known expenditure differences remain valid. We do not report the sum of only complete regions as the selection total; restore the missing input before attributing the full expenditure change.')
 d.add_paragraph('The symmetric bridge averages the two ordering paths, so each region’s two contributions sum to its expenditure change. Selected contributions sum regional bridges; recomputing a bridge from pooled regional rates would answer a different composition-sensitive question. These are accounting contributions, not causal estimates or a pure tariff/price index. Changes may reflect customer mix, charges and usage patterns. We cannot infer policy effects, service efficiency or individual affordability from these aggregates.')
 d.add_paragraph('Household expenditure divides by estimated households at 30 June; expenditure per kL divides by water volume. Neither is per-person expenditure. Population appears elsewhere in the source table but is outside this commission; no household figure is labelled per capita. Annual flows and a point-in-time household estimate also have different reference timing. National rates use sums of numerators and denominators. ABS Australia is a separate published check and must not be added again; minor state-total or rate differences can reflect publication rounding. No missing value is treated as zero.')
 ranked=sorted([x for x in br[:-1] if x['is_included'] and x['total_change_m'] is not None],key=lambda x:x['total_change_m'],reverse=True)
 if ranked:d.add_paragraph(f'Within this selection, the largest expenditure increase is {ranked[0]["region"]} (${fmt(ranked[0]["total_change_m"])}m); the smallest change is {ranked[-1]["region"]} (${fmt(ranked[-1]["total_change_m"])}m). This ranks nominal changes, not household hardship. Targeted follow-up would need tariff schedules, household composition and income evidence before recommending pricing action.')
 def table(headers,data,widths=None):
  t=d.add_table(rows=1,cols=len(headers));t.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
  for c,h in zip(t.rows[0].cells,headers):c.text=h
  for row in data:
   for c,x in zip(t.add_row().cells,row):c.text=str(x)
  for row in t.rows:
   for c in row.cells:
    for p in c.paragraphs:
     for r in p.runs:r.font.size=Pt(9)
  return t
 d.add_page_break();d.add_heading('All eight regions: denominators and derived rates',1)
 mh=['region','year','fee_per_kl','expenditure_per_household'];order=list(reversed(rows)) if alternative else rows
 table(mh,[[r['region'],r['year'],fmt(r['fee_per_kl'],4),fmt(r['expenditure_per_household'],2)] for r in order])
 d.add_page_break();d.add_heading('Current selection: additive regional bridge ($m)',1)
 # Compact business table; complete bridge with volumes and rates is in CSV/ODS.
 bh=['region','is_included','fee_effect_m','volume_effect_m','total_change_m']
 if alternative:bh=['region','total_change_m','volume_effect_m','fee_effect_m','is_included']
 table(bh,[[r[k] if k=='region' else ('yes' if r[k] else 'no') if k=='is_included' else fmt(r[k],2) for k in bh] for r in (list(reversed(br[:-1]))+[br[-1]] if alternative else br)])
 d.add_paragraph('Rows excluded from the current selection remain visible for comparison. The selected_total row sums only included regions; positive values increase expenditure and negative values reduce it. Blank or unavailable contributions remain unavailable rather than forming a partial total.')
 pub={ (r['region'],r['year']):r for r in published }
 d.add_heading('National control and publication rounding',2)
 ah=['year','state_sum_m','ABS_Australia_m','difference_m','weighted_per_kl','ABS_published_per_kl']
 data=[]
 for y in Y:
  q=[r for r in rows if r['year']==y];e=sum_known([r['expenditure_m'] for r in q]);v=sum_known([r['volume_ml'] for r in q]);a=pub['Australia',y]
  data.append([y,fmt(e,4),fmt(a['expenditure_m'],4),fmt(e-a['expenditure_m'],4) if e is not None else 'unavailable',fmt(e*1000/v,4) if e is not None and v else 'unavailable',fmt(a['published_fee_per_kl'],4)])
 table(ah,data)
 d.add_paragraph('When a current-workbook scenario changes Source, the published ABS values remain frozen controls; scenario discrepancies are not new ABS revisions. Edits and selections are local research scenarios. Attribution: Australian Bureau of Statistics, Water Account, Australia 2023–24, Table 1.2, used under CC BY 4.0 subject to exclusions. This document is an edited analytical derivative; the commissioned decomposition is not an ABS finding.')
 if alternative:d.add_paragraph('Alternative presentation: the regional rows are reversed and the bridge starts with net change. Both the arithmetic and interpretation retain the same scope; units and entity keys remain explicit.')
 d.save(out);preserve_protected_markup(src,out)

def main():
 a=argparse.ArgumentParser();a.add_argument('--input-dir',required=True);a.add_argument('--output-dir',required=True);a.add_argument('--stage',default='complete');a.add_argument('--prior-dir',default='');a.add_argument('--mode',default='source');z=a.parse_args();I=Path(z.input_dir).resolve();O=Path(z.output_dir).resolve();O.mkdir(parents=True,exist_ok=True)
 if z.mode=='workbook':
  # Always honor input-dir, even if a stale output already exists.
  safe_copy(I/'analysis.ods',O/'analysis.ods');safe_copy(I/'report.docx',O/'report.docx')
  with office_listener() as port:rows,inc,published=read_current(O/'analysis.ods',port)
 else:
  rows,published=extract(I/'F14/abs_water.xlsx');inc=json.loads((I/'analysis_scope.json').read_text())['included_regions'];safe_copy(I/'project/analysis.ods',O/'analysis.ods');safe_copy(I/'project/report.docx',O/'report.docx')
 if not inc or not set(inc)<=set(R):raise ValueError('Selection must be a nonempty subset of eight regions')
 rows=calc(rows)
 with office_listener() as port:uno_update(O/'analysis.ods',rows,inc,published,port)
 br=bridge(rows,inc);agg=[]
 for y in Y:
  q=[r for r in rows if r['year']==y];e,v,h=[sum_known([r[k] for r in q]) for k in ['expenditure_m','volume_ml','households']];agg.append(dict(year=y,expenditure_m=e,volume_ml=v,households=h,fee_per_kl=e*1000/v if e is not None and v else None,expenditure_per_household=e*1e6/h if e is not None and h else None))
 (O/'result.json').write_text(json.dumps({'tables':{'rates':[{k:r[k] for k in H} for r in rows],'aggregate':agg,'cost_bridge':br,'published':published}},indent=2,allow_nan=False))
 for name,headers,data in [('rates',H,rows),('cost_bridge',B,br)]:
  with (O/(name+'.csv')).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=headers,extrasaction='ignore');w.writeheader();w.writerows(data)
 # Same input/output package paths require a separate snapshot for protected-markup restore.
 with tempfile.TemporaryDirectory(dir=O,prefix='.report-source-') as td:
  template=Path(td)/'report.docx';shutil.copy2(O/'report.docx',template);docout(template,O/'report.docx',rows,br,inc,published,globals().get('ALTERNATIVE',False))
 update_docx_chart(O/'report.docx',[r for r in rows if r['region'] in inc]);normalize_docx_for_writer(O/'report.docx');export_pdf(O/'report.docx',O/'report.pdf')
 safe_copy(Path(__file__),O/'pipeline.py');safe_copy(Path(__file__).with_name('refresh.py'),O/'refresh.py')
 (O/'bindings.json').write_text(json.dumps({'workbook_sheet':'Summary','header_row':1,'columns':{k:chr(65+i) for i,k in enumerate(H)},'table':'rates','docx_table_index':0,'source_sheet':'Source','source_header_row':1,'source_columns':{'region':'A','year':'B','expenditure_m':'C','volume_ml':'D','households':'E'},'extension_tables':{'selection':{'sheet':'Selection','header_row':1,'columns':{'region':'A','included':'B'}},'cost_bridge':{'sheet':'CostBridge','header_row':1,'columns':{k:chr(65+i) for i,k in enumerate(B)},'docx_table_index':1}},'aggregate':{'sheet':'Aggregate','header_row':1,'columns':dict(zip(agg[0],['A','B','C','D','E','F']))},'chart_data_sheet':'ChartData','chart_name':'ResearchChart'},indent=2))
 ev=[['claim_id','claim','source_ref','locator','extracted_value','unit','time','fact_or_inference']]
 for r in rows:
  for fld,unit in [('expenditure_m','$m'),('volume_ml','ML'),('households','households')]:ev.append([r['region']+'-'+r['year']+'-'+fld,fld,'ABS Table 1.2' if z.mode!='workbook' else 'Current Source; original ABS locator retained',r.get(fld+'_source',''),r[fld],unit,r['year'],'fact' if z.mode!='workbook' else 'current workbook scenario'])
 for r in br:ev.append([r['region']+'-bridge','symmetric regional contribution','current workbook','CostBridge',r['total_change_m'],'$m','2019-20 to 2023-24','calculation'])
 with (O/'evidence.csv').open('w',newline='') as f:csv.writer(f).writerows(ev)
 (O/'README.md').write_text('P27 editable research handoff\n\nInitial build: /usr/bin/python3 pipeline.py --input-dir /work/input --output-dir /work/out\nCurrent workbook: /usr/bin/python3 refresh.py --input-dir CURRENT_DIR --output-dir DEST_DIR --mode workbook\nInput and output may coincide. A distinct destination never changes the current input project. Use /usr/bin/python3 for UNO. Selection controls charts and the bridge total; all eight regions remain in Summary. Frozen Published sheet is a source control, not overwritten by scenarios. Notes and protected native objects survive.\n')
if __name__=='__main__':main()
