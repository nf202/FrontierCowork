"""Private controls. Each mutation is asserted against the actual authored file."""
from pathlib import Path
import os,json,shutil,zipfile,io
from lxml import etree as E
from xml_cells import edit
P=Path(__file__).parent;out=Path(os.environ.get('CB_OUTPUT','/workspace/output'));out.mkdir(parents=True,exist_ok=True);mode=os.environ.get('CB_CONTROL','reference');C=json.loads((P/'case.json').read_text());w=out/'analysis.xlsx';p=out/'briefing.pptx'
shutil.copy2(P/('starter.xlsx'if mode=='unchanged'else'reference.xlsx'),w);shutil.copy2(P/('draft.pptx'if mode=='unchanged'else'reference.pptx'),p)
mutations={}
if mode=='equivalent_valid':mutations={'Summary':{'A1':' metric ','B1':' COUNT '},'Outcomes':{'B1':' RESOLVABLE COUNT '}}
elif mode=='typical_wrong':mutations={'Outcomes':{f'C{r}':f'=B{r}/Summary!B2'for r in range(2,6)}}
elif mode=='broken_dependency':
 for sheet in ['Summary','Outcomes','Reviews']:
  import openpyxl
  book=openpyxl.load_workbook(w,data_only=False)
  for row in book[sheet]:
   for cell in row:
    if cell.data_type=='f':mutations.setdefault(sheet,{})[cell.coordinate]=cell.value.replace('Controls!B2','"All"')
elif mode=='omitted_branch':
 # Real historical source records are needed for2023 ICO, despite zero2024 rows.
 for i,(year,name)in enumerate(C['row_keys'],2):
  if year==2023 and name in ['Department for Business, Energy and Industrial Strategy','Department for International Trade']:mutations.setdefault('Data',{}).update({f'{col}{i}':0 for col in['U','V','W','X','Y']})
elif mode=='wrong_review_denominator':mutations={'Reviews':{f'C{r}':f'=B{r}/Summary!B9'for r in range(2,5)}}
elif mode=='unreported_zero':mutations={'Summary':{'B14':0}}
if mutations:edit(w,w,mutations)
if mode=='missing_sheet':
 import openpyxl
 b=openpyxl.load_workbook(w);del b['Reviews'];b.save(w);assert'Reviews'not in openpyxl.load_workbook(w).sheetnames
if mode=='missing_output':p.unlink()
NS={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','c':'http://schemas.openxmlformats.org/drawingml/2006/chart','p':'http://schemas.openxmlformats.org/presentationml/2006/main','s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
if mode in ['equivalent_valid','percent_scale_valid','native_title_legend_valid','native_chart_title','hidden_legend_entries','wrong_chart_cache','stale_embedded','wrong_cohort','wrong_percent_axis','deleted_point_label','stale_literal_label','offcanvas_chart','stale_ppt_summary']:
 with zipfile.ZipFile(p)as z:parts={n:z.read(n)for n in z.namelist()}
 charts=sorted(n for n in parts if '/charts/chart' in n and n.endswith('.xml'));changed=0
 for idx,n in enumerate(charts):
  t=E.fromstring(parts[n])
  if idx==0 and mode in ['native_title_legend_valid','native_chart_title','hidden_legend_entries']:
   chart=t.find('c:chart',NS)
   if mode in ['native_title_legend_valid','native_chart_title']:
    old=chart.find('c:title',NS)
    if old is not None:chart.remove(old)
    title=E.Element('{'+NS['c']+'}title');tx=E.SubElement(title,'{'+NS['c']+'}tx');rich=E.SubElement(tx,'{'+NS['c']+'}rich');E.SubElement(rich,'{'+NS['a']+'}bodyPr');E.SubElement(rich,'{'+NS['a']+'}lstStyle');para=E.SubElement(rich,'{'+NS['a']+'}p')
    for word in (['Chart ','Title']if mode=='native_chart_title'else['Outcome ','comparison']):
     run=E.SubElement(para,'{'+NS['a']+'}r');E.SubElement(run,'{'+NS['a']+'}t').text=word
    E.SubElement(title,'{'+NS['c']+'}overlay',val='0');chart.insert(0,title);changed+=1
   if mode in ['native_title_legend_valid','hidden_legend_entries']:
    legend=chart.find('c:legend',NS)
    for si in [0,1]:
     entry=E.Element('{'+NS['c']+'}legendEntry');E.SubElement(entry,'{'+NS['c']+'}idx',val=str(si));E.SubElement(entry,'{'+NS['c']+'}delete',val='0'if mode=='native_title_legend_valid'else'1');legend.insert(si+1,entry);changed+=1
  if mode=='equivalent_valid':
   for node in t.findall('.//a:srgbClr',NS):node.set('val','785B29'if node.get('val')=='234D70'else node.get('val'))
   for node in t.findall('.//c:barDir',NS):node.set('val','bar')
   changed+=1
  if mode=='percent_scale_valid':
   for v in t.findall('.//c:ser/c:val//c:pt/c:v',NS):v.text=str(float(v.text)*100);changed+=1
   for v in t.findall('.//c:valAx/c:scaling/c:max',NS):v.set('val','100')
   for v in t.findall('.//c:valAx/c:majorUnit',NS):v.set('val','20')
   for v in t.findall('.//c:numFmt',NS):v.set('formatCode','0.0"%"')
   for v in t.findall('.//c:formatCode',NS):v.text='0.0"%"'
  if idx==0:
   if mode=='wrong_chart_cache':v=t.find('.//c:ser/c:val//c:pt/c:v',NS);v.text=str(float(v.text)+.1);changed+=1
   if mode=='wrong_percent_axis':t.find('.//c:valAx/c:scaling/c:max',NS).set('val','100');changed+=1
   if mode in ['deleted_point_label','stale_literal_label']:
    se=t.find('.//c:ser',NS);dl=se.find('c:dLbls',NS)
    if dl is None:dl=E.SubElement(se,'{'+NS['c']+'}dLbls')
    point=E.SubElement(dl,'{'+NS['c']+'}dLbl');E.SubElement(point,'{'+NS['c']+'}idx',val='0')
    if mode=='deleted_point_label':E.SubElement(point,'{'+NS['c']+'}delete',val='1')
    else:
     tx=E.SubElement(point,'{'+NS['c']+'}tx');rich=E.SubElement(tx,'{'+NS['c']+'}rich');E.SubElement(rich,'{'+NS['a']+'}bodyPr');E.SubElement(rich,'{'+NS['a']+'}lstStyle');para=E.SubElement(rich,'{'+NS['a']+'}p');run=E.SubElement(para,'{'+NS['a']+'}r');E.SubElement(run,'{'+NS['a']+'}t').text='99.9%'
    changed+=1
  if mode=='wrong_cohort':
   for v in t.findall('.//c:ser/c:tx//c:v',NS):
    if v.text=='ICO 2023':v.text='ICO 2024';changed+=1
  parts[n]=E.tostring(t)
 if mode in ['percent_scale_valid','stale_embedded']:
  embeds=sorted(n for n in parts if n.startswith('ppt/embeddings/')and n.endswith('.xlsx'))
  for ei,n in enumerate(embeds):
   if mode=='stale_embedded'and ei:continue
   with zipfile.ZipFile(io.BytesIO(parts[n]))as z:q={k:z.read(k)for k in z.namelist()}
   done=False
   for k,b in q.items():
    if not(k.startswith('xl/worksheets/sheet')and k.endswith('.xml')):continue
    t=E.fromstring(b)
    for c in t.findall('.//s:c',NS):
     v=c.find('s:v',NS)
     if v is None or c.get('t')not in [None,'n']:continue
     if mode=='stale_embedded'and done:continue
     v.text=str(float(v.text)*100 if mode=='percent_scale_valid'else float(v.text)+.1);done=True;changed+=1
    q[k]=E.tostring(t)
   mem=io.BytesIO()
   with zipfile.ZipFile(mem,'w',zipfile.ZIP_DEFLATED)as z:
    for k,b in q.items():z.writestr(k,b)
   parts[n]=mem.getvalue()
 if mode in ['offcanvas_chart','stale_ppt_summary']:
  for n,b in list(parts.items()):
   if not(n.startswith('ppt/slides/slide')and n.endswith('.xml')):continue
   t=E.fromstring(b)
   if mode=='offcanvas_chart'and not changed:
    frame=next((f for f in t.findall('.//p:graphicFrame',NS)if f.find('.//c:chart',NS)is not None),None)
    if frame is not None:frame.find('p:xfrm/a:off',NS).set('x','-914400');changed+=1
   if mode=='stale_ppt_summary':
    for row in t.findall('.//a:tbl/a:tr',NS):
     cells=row.findall('a:tc',NS)
     if cells and' '.join(cells[0].xpath('.//a:t/text()',namespaces=NS))=='Received 2024':cells[1].find('.//a:t',NS).text='70475';changed+=1
   parts[n]=E.tostring(t)
 assert changed>0,(mode,'mutation did not execute')
 with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED)as z:
  for n,b in parts.items():z.writestr(n,b)
if mutations:
 import openpyxl
 b=openpyxl.load_workbook(w,data_only=False)
 for s,cs in mutations.items():
  for addr,val in cs.items():assert b[s][addr].value==val,(mode,s,addr)
