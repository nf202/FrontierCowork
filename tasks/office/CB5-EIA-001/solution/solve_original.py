from pathlib import Path
import os,shutil,zipfile,copy,json
from lxml import etree as E
import openpyxl
from xml_cells import edit
P=Path(__file__).parent;out=Path(os.environ.get('CB_OUTPUT','/workspace/output'));out.mkdir(parents=True,exist_ok=True);mode=os.environ.get('CB_CONTROL','reference');w=out/'flow-audit.xlsx';p=out/'flow-brief.pptx'
shutil.copy2(P/('starter.xlsx'if mode=='unchanged'else'reference.xlsx'),w);shutil.copy2(P/'reference.pptx',p);b=openpyxl.load_workbook(w);changes={}
if mode=='typical_wrong':changes={'Balances':{'E11':0,'G11':'ROUNDING_COMPATIBLE'}}
if mode=='source_value_wrong':changes={'Observations':{'C35':14.48}}
if mode=='double_count_fossil':changes={'Balances':{'D9':'FOSSIL, COAL, GAS, PETROLEUM, OTHER_GASES, NUCLEAR, RENEWABLE, OTHER'}}
if mode=='omitted_branch':changes={'Balances':{'D13':'RESIDENTIAL, COMMERCIAL, INDUSTRIAL, TRANSPORT'}}
if mode=='revision_wrong_sign':changes={'Changes':{'D8':'=B8-C8','E8':'=D8/B8'}}
if mode=='broken_dependency':changes={'Review':{f'{col}{r}':b['Review'][f'{col}{r}'].value.replace('Controls!B2','"OCT"')for r in range(11,17)for col in ['B','C']}}
if mode=='wrong_unit_scaling':changes={'Review':{f'{col}{r}':b['Review'][f'{col}{r}'].value.replace('*Controls!B3','')for r in range(11,17)for col in ['B','C']}}
if mode=='wrong_initial_selector':changes={'Controls':{'B2':'APR'}}
if mode=='equivalent_valid':
 changes={'Balances':{'C1':' positive  terms ','D13':'DIRECT; TRANSPORT; INDUSTRIAL; COMMERCIAL; RESIDENTIAL'},'Review':{'A1':' metric ','D10':' status '}}
if mode=='layout_valid':
 changes={'Review':{**{f'{c}10':None for c in 'ABCD'},'F20':'Status','G20':'Boundary','H20':'Rounding limit','I20':'Residual'}}
 for old,new in zip(range(11,17),[21,22,24,25,26,27]):
  for target,source in [('F','D'),('G','A'),('H','C'),('I','B')]:changes['Review'][f'{target}{new}']=f'={source}{old}'
 changes['Review']['G23']='Editorial note';changes['Review']['G30']='END_USE_COMPONENTS'
if changes:
 edit(w,w,changes);actual=openpyxl.load_workbook(w)
 for sn,cs in changes.items():
  for addr,value in cs.items():assert actual[sn][addr].value==value,(mode,sn,addr)
if mode=='missing_output':p.unlink()
NS={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main','s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
if mode in ['layout_valid','hidden_required']:
 with zipfile.ZipFile(w)as z:parts={n:z.read(n)for n in z.namelist()}
 t=E.fromstring(parts['xl/worksheets/sheet1.xml']);targets=range(11,17)if mode=='layout_valid'else[11]
 for r in t.findall('s:sheetData/s:row',NS):
  if int(r.get('r'))in targets:r.set('hidden','1')
 if mode=='layout_valid':
  for r in t.findall('s:sheetData/s:row',NS):
   if r.get('r')=='30':r.set('hidden','1')
 parts['xl/worksheets/sheet1.xml']=E.tostring(t)
 with zipfile.ZipFile(w,'w',zipfile.ZIP_DEFLATED)as z:
  for n,v in parts.items():z.writestr(n,v)
pmodes=['equivalent_valid','reverse_connector_valid','split_runs_valid','grouped_valid','group_outside','wrong_arrow','unattached_connector','imports_wrong_boundary','stale_graph_value','wrong_ppt_audit','wrong_methodology','no_visible_unit','hidden_unit','theme_arrow_valid','theme_arrow_wrong','master_unit_valid','hidden_master_unit']
if mode in pmodes:
 with zipfile.ZipFile(p)as z:parts={n:z.read(n)for n in z.namelist()}
 changed=0;master_footer=None
 if mode in ['theme_arrow_valid','theme_arrow_wrong']:
  theme=E.fromstring(parts['ppt/slideMasters/theme/theme2.xml']);lines=theme.find('.//a:lnStyleLst',NS);ln=list(lines)[2]
  for el in list(ln):
   if E.QName(el).localname in ['headEnd','tailEnd']:ln.remove(el)
  E.SubElement(ln,'{'+NS['a']+'}headEnd',type='triangle'if mode=='theme_arrow_wrong'else'none',w='med',len='med');E.SubElement(ln,'{'+NS['a']+'}tailEnd',type='none'if mode=='theme_arrow_wrong'else'triangle',w='med',len='med');parts['ppt/slideMasters/theme/theme2.xml']=E.tostring(theme)
 for part,raw in list(parts.items()):
  if not(part.startswith('ppt/slides/slide')and part.endswith('.xml')):continue
  t=E.fromstring(raw);ids={sh.find('p:nvSpPr/p:cNvPr',NS).get('name'):sh.find('p:nvSpPr/p:cNvPr',NS).get('id')for sh in t.findall('.//p:sp',NS)}
  if mode=='equivalent_valid':
   for node in t.findall('.//a:t',NS):
    if node.text:node.text=' '+node.text+' '
   changed+=1
  if mode=='split_runs_valid':
   for para in t.findall('.//a:p',NS):
    for run in list(para):
     if E.QName(run).localname!='r':continue
     node=run.find('a:t',NS)
     if node is None or not node.text or len(node.text)<4:continue
     old=node.text;cut=len(old)//2;other=copy.deepcopy(run);node.text=old[:cut];other.find('a:t',NS).text=old[cut:];para.insert(list(para).index(run)+1,other);changed+=1
  for conn in t.findall('.//p:cxnSp',NS):
   nv=conn.find('p:nvCxnSpPr/p:cNvCxnSpPr',NS);st=nv.find('a:stCxn',NS);en=nv.find('a:endCxn',NS);ln=conn.find('p:spPr/a:ln',NS)
   if mode in ['reverse_connector_valid','wrong_arrow']and st.get('id')==ids.get('COAL'):
    tail=ln.find('a:tailEnd',NS);tail.tag='{'+NS['a']+'}headEnd'
    if mode=='reverse_connector_valid':
     a,b=dict(st.attrib),dict(en.attrib);st.attrib.clear();st.attrib.update(b);en.attrib.clear();en.attrib.update(a);tr=conn.find('p:spPr/a:xfrm',NS);tr.set('flipH','0'if tr.get('flipH')in['1','true']else'1')
    changed+=1
   if mode=='unattached_connector'and st.get('id')==ids.get('GROSS'):nv.remove(en);changed+=1
   if mode=='imports_wrong_boundary'and st.get('id')==ids.get('IMPORTS'):en.set('id',ids['NET']);changed+=1
   if mode in ['theme_arrow_valid','theme_arrow_wrong']and st.get('id')==ids.get('COAL'):
    for el in list(ln):
     if E.QName(el).localname in ['headEnd','tailEnd']:ln.remove(el)
    style=E.SubElement(conn,'{'+NS['p']+'}style')
    for tag,idx in [('lnRef','3'),('fillRef','0'),('effectRef','0'),('fontRef','minor')]:
     ref=E.SubElement(style,'{'+NS['a']+'}'+tag,idx=idx);E.SubElement(ref,'{'+NS['a']+'}schemeClr',val='accent1')
    assert ln.find('a:tailEnd',NS)is None;changed+=1
  if mode in ['grouped_valid','group_outside']and part.endswith('/slide1.xml'):
   tree=t.find('p:cSld/p:spTree',NS);members=[el for el in list(tree)if E.QName(el).localname=='cxnSp'or(el.find('.//p:cNvPr',NS)is not None and el.find('.//p:cNvPr',NS).get('name')in ids and el.find('.//p:cNvPr',NS).get('name')in ['COAL','GAS','PETROLEUM','OTHER_GASES','FOSSIL','NUCLEAR','RENEWABLE','OTHER','INPUT','CONVERSION','GROSS'])]
   assert len(members)==21,len(members)
   g=E.Element('{'+NS['p']+'}grpSp');nv=E.SubElement(g,'{'+NS['p']+'}nvGrpSpPr');E.SubElement(nv,'{'+NS['p']+'}cNvPr',id='10000',name='Generation diagram');E.SubElement(nv,'{'+NS['p']+'}cNvGrpSpPr');E.SubElement(nv,'{'+NS['p']+'}nvPr');gp=E.SubElement(g,'{'+NS['p']+'}grpSpPr');tr=E.SubElement(gp,'{'+NS['a']+'}xfrm');E.SubElement(tr,'{'+NS['a']+'}off',x='-5000000'if mode=='group_outside'else'300000',y='150000');E.SubElement(tr,'{'+NS['a']+'}ext',cx='14478000',cy='9048750');E.SubElement(tr,'{'+NS['a']+'}chOff',x='0',y='0');E.SubElement(tr,'{'+NS['a']+'}chExt',cx='15240000',cy='9525000')
   for el in members:tree.remove(el);g.append(el)
   tree.append(g);changed+=1
  if mode=='stale_graph_value':
   for sh in t.findall('.//p:sp',NS):
    if sh.find('p:nvSpPr/p:cNvPr',NS).get('name')=='NET':
     for node in sh.findall('.//a:t',NS):
      if'14.62'in(node.text or''):node.text=node.text.replace('14.62','14.48');changed+=1
  for row in t.findall('.//a:tbl/a:tr',NS):
   cs=row.findall('a:tc',NS)
   if not cs:continue
   key=''.join(cs[0].xpath('.//a:t/text()',namespaces=NS)).strip()
   if mode=='wrong_ppt_audit'and key=='GROSS_TO_NET':cs[1].find('.//a:t',NS).text='0.000';changed+=1
   if mode=='wrong_methodology'and key=='OCT':cs[3].find('.//a:t',NS).text='Fossil-fuel-equivalency';changed+=1
  if mode=='no_visible_unit':
   for node in t.findall('.//a:t',NS):
    if'quadrillion Btu'in(node.text or''):node.text=node.text.replace('quadrillion Btu','trillion Btu');changed+=1
  if mode=='hidden_unit':
   for shape in t.findall('.//p:sp',NS):
    if any('quadrillion Btu'in(x.text or'')for x in shape.findall('.//a:t',NS)):shape.find('p:nvSpPr/p:cNvPr',NS).set('hidden','1');changed+=1
  if mode in ['master_unit_valid','hidden_master_unit']:
   for shape in t.findall('.//p:sp',NS):
    if any('quadrillion Btu'in(x.text or'')for x in shape.findall('.//a:t',NS)):
     master_footer=copy.deepcopy(shape);shape.getparent().remove(shape);changed+=1
  parts[part]=E.tostring(t)
 if mode in ['master_unit_valid','hidden_master_unit']:
  assert master_footer is not None;master=E.fromstring(parts['ppt/slideMasters/slideMaster1.xml']);props=master_footer.find('p:nvSpPr/p:cNvPr',NS);props.set('id','30000');props.set('name','Source and units')
  if mode=='hidden_master_unit':props.set('hidden','1')
  master.find('p:cSld/p:spTree',NS).append(master_footer);parts['ppt/slideMasters/slideMaster1.xml']=E.tostring(master)
 assert changed>0,(mode,'semantic mutation did not execute')
 with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED)as z:
  for n,v in parts.items():z.writestr(n,v)
(out/'control-record.json').write_text(json.dumps({'control':mode,'workbook_mutated_cells':changes,'private_control_artifact':True},indent=2))
