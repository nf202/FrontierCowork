"""Offline ODF construction and source inspection. No Office execution implied."""
import csv,math,re,zipfile,xml.etree.ElementTree as E
from pathlib import Path
N={'office':'urn:oasis:names:tc:opendocument:xmlns:office:1.0','table':'urn:oasis:names:tc:opendocument:xmlns:table:1.0','text':'urn:oasis:names:tc:opendocument:xmlns:text:1.0','style':'urn:oasis:names:tc:opendocument:xmlns:style:1.0','fo':'urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0','manifest':'urn:oasis:names:tc:opendocument:xmlns:manifest:1.0','draw':'urn:oasis:names:tc:opendocument:xmlns:drawing:1.0','svg':'urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0','xlink':'http://www.w3.org/1999/xlink','of':'urn:oasis:names:tc:opendocument:xmlns:of:1.2'}
for k,v in N.items():E.register_namespace(k,v)
def q(k,s):return '{'+N[k]+'}'+s
def text(e):return ' '.join(''.join(e.itertext()).split())
def xml(e):return E.tostring(e,encoding='utf-8',xml_declaration=True)
def p(parent,s):e=E.SubElement(parent,q('text','p'));e.text=str(s);return e
def read_source(path):
 root=E.fromstring(zipfile.ZipFile(path).read('content.xml')); result={};notes=[]
 for table in root.findall('.//table:table',N):
  name=table.get(q('table','name'));ri=1;rows=[]
  for row in table.findall('table:table-row',N):
   cells=[]
   for c in row:
    if c.tag in [q('table','table-cell'),q('table','covered-table-cell')]:cells += [c]*min(int(c.get(q('table','number-columns-repeated'),'1')),max(0,22-len(cells)))
   rows.append((ri,cells));ri+=int(row.get(q('table','number-rows-repeated'),'1'))
  if name=='Notes':notes=[{'row':ri,'text':' '.join(text(c) for c in cells)} for ri,cells in rows if cells]
  if name not in ['Waste_Gen_Eng_2010_to_2024','Waste_Gen_UK_2010_to_2020']:continue
  records={};labels={};nace=[]
  for ri,cc in rows:
   if len(cc)<22:continue
   if text(cc[0])=='Year' and text(cc[4])=='A':nace=[text(c) for c in cc[4:21]]
   m=re.fullmatch(r'(\d{4})(?:\([a-z]\))?',text(cc[0]))
   if not m or text(cc[3])!='Total':continue
   year=int(m.group(1));code=text(cc[1]);vals=[]
   for c in cc[4:22]:
    try:v=float(c.get(q('office','value')))
    except (ValueError,TypeError):v=None
    if v is not None and (not math.isfinite(v) or v<0 or text(c).lower()=='z'):v=None
    vals.append(v)
   records[year,code]={'values':vals,'row':ri,'year_label':text(cc[0])};labels[year,code]=text(cc[2])
  result['England' if '_Eng_' in name else 'UK']={'records':records,'labels':labels,'nace':nace,'sheet':name}
 return result,notes

def latest_values(path,codes):
 data,notes=read_source(path);e=data['England'];cats={y:sorted(c for yy,c in e['records'] if yy==y and c!='Total') for y in [2020,2024]}
 compatible=cats[2020]==cats[2024] and len(cats[2020])==33 and len(e['nace'])==17 and all(e['labels'][2020,c]==e['labels'][2024,c] for c in cats[2020])
 rows=[];industry=[]
 for c in codes:
  mass={};total={};share={}
  for year in [2020,2024]:
   values=e['records'].get((year,c),{}).get('values',[None]*18)[:17]
   ts=[sum(e['records'][year,cc]['values'][i] for cc in cats[year]) if all(e['records'][year,cc]['values'][i] is not None for cc in cats[year]) else None for i in range(17)]
   mass[year]=sum(values) if all(v is not None for v in values) else None
   total[year]=sum(ts) if all(v is not None for v in ts) else None
   share[year]=100*mass[year]/total[year] if mass[year] is not None and total[year] is not None and total[year]>0 else None
   for i,n in enumerate(e['nace']):
    industry.append({'ewc_code':c,'year':year,'nace_code':n,'mass_t':values[i],'leaf_total_t':ts[i],'rate_pct':100*values[i]/ts[i] if values[i] is not None and ts[i] is not None and ts[i]>0 else None,'locator':f"{e['sheet']}!{chr(69+i)}{e['records'][year,c]['row']}"})
  rows.append({'ewc_code':c,'geography':'England','start_year':2020,'end_year':2024,'mass_2020_t':mass[2020],'mass_2024_t':mass[2024],'total_2020_t':total[2020],'total_2024_t':total[2024],'share_2020_pct':share[2020],'share_2024_pct':share[2024],'change_pp':share[2024]-share[2020] if all(v is not None for v in share.values()) else None,'status':'provisional_descriptive' if compatible and all(v is not None for v in share.values()) else 'unidentified'})
 evidence={'classification_match':compatible,'leaf_codes_2020':cats[2020],'leaf_codes_2024':cats[2024],'nace':e['nace'],'year_labels':{str(y):sorted({v['year_label'] for (yy,c),v in e['records'].items() if yy==y}) for y in [2020,2024]},'notes':[x for x in notes if x['row'] in [76,77,78,83,84,85,87,88,92,93,95,96,99,100]],'meaning':'Matching published categories support a qualified same-release descriptive comparison, not proof of invariant cell-level methods. 2024 provisional; no UK2024 generation in supplied tables.','method_locators':['waste_report.txt lines 755–757, 771–783','Notes!A76:A100']}
 return rows,industry,evidence

def cell(row,value,formula=None):
 c=E.SubElement(row,q('table','table-cell'))
 if formula:c.set(q('table','formula'),'of:='+formula)
 if isinstance(value,(float,int)) and not isinstance(value,bool):c.set(q('office','value-type'),'float');c.set(q('office','value'),str(value))
 else:c.set(q('office','value-type'),'string')
 p(c,'' if value is None else value);return c

def write_ods(source,dest,tables):
 with zipfile.ZipFile(source) as z:files={n:z.read(n) for n in z.namelist()}
 root=E.fromstring(files['content.xml']);sheet=root.find('office:body/office:spreadsheet',N)
 # A malformed numeric cell with no native value is unknown, not zero. Calc would
 # otherwise synthesize 0 on load/save. Preserve its display as nonnumeric text;
 # the supplied source file itself stays untouched and linked by its exact hash.
 for c in sheet.iter(q('table','table-cell')):
  if c.get(q('office','value-type'))=='float' and c.get(q('office','value')) is None:
   c.set(q('office','value-type'),'string')
 root.set('xmlns:of',N['of'])
 auto=root.find('office:automatic-styles',N)
 if auto is None:auto=E.SubElement(root,q('office','automatic-styles'))
 for name,bold in [('ResearchCell',False),('ResearchHeader',True)]:
  st=E.SubElement(auto,q('style','style'),{q('style','name'):name,q('style','family'):'table-cell'})
  E.SubElement(st,q('style','table-cell-properties'),{q('fo','wrap-option'):'wrap',q('style','vertical-align'):'top',q('fo','padding'):'0.12cm'})
  E.SubElement(st,q('style','text-properties'),{q('fo','font-size'):'10pt',q('style','font-size-asian'):'10pt',q('fo','font-weight'):'bold' if bold else 'normal'})
 st=E.SubElement(auto,q('style','style'),{q('style','name'):'ResearchRow',q('style','family'):'table-row'})
 E.SubElement(st,q('style','table-row-properties'),{q('style','use-optimal-row-height'):'true'})
 for name,rows in tables:
  tab=E.SubElement(sheet,q('table','table'),{q('table','name'):name})
  widths=([3.8,4.5,3,6,12,14,14] if name=='claims' else [4.5,3,2.5,2.5,4,4,4,4,4,4,4,6] if name in ['England_update','latest_comparison'] else [max(3,min(7,len(str(h))*.19)) for h in rows[0]])
  for ci,width in enumerate(widths):
   sn=f'Research_{name}_{ci}'
   st=E.SubElement(auto,q('style','style'),{q('style','name'):sn,q('style','family'):'table-column'})
   E.SubElement(st,q('style','table-column-properties'),{q('style','column-width'):f'{width}cm'})
   E.SubElement(tab,q('table','table-column'),{q('table','style-name'):sn,q('table','default-cell-style-name'):'ResearchCell'})
  for ridx,values in enumerate(rows,1):
   row=E.SubElement(tab,q('table','table-row'),{q('table','style-name'):'ResearchRow'})
   for cidx,v in enumerate(values,1):
    c=cell(row,v[0],v[1]) if isinstance(v,tuple) else cell(row,v)
    c.set(q('table','style-name'),'ResearchHeader' if ridx==1 else 'ResearchCell')
 files['content.xml']=xml(root)
 with zipfile.ZipFile(dest,'w') as z:
  z.writestr('mimetype',files.pop('mimetype'),compress_type=zipfile.ZIP_STORED)
  for name,b in files.items():z.writestr(name,b,compress_type=zipfile.ZIP_DEFLATED)

def write_odt(dest,markdown,figures):
 root=E.Element(q('office','document-content'),{q('office','version'):'1.3'})
 auto=E.SubElement(root,q('office','automatic-styles'))
 st=E.SubElement(auto,q('style','style'),{q('style','name'):'Body',q('style','family'):'paragraph'})
 E.SubElement(st,q('style','text-properties'),{q('fo','font-size'):'10pt',q('style','font-size-asian'):'10pt'})
 for name,bold in [('TableText',False),('TableHead',True)]:
  st=E.SubElement(auto,q('style','style'),{q('style','name'):name,q('style','family'):'paragraph'})
  E.SubElement(st,q('style','paragraph-properties'),{q('fo','margin-top'):'0.05cm',q('fo','margin-bottom'):'0.05cm',q('fo','keep-together'):'always'})
  E.SubElement(st,q('style','text-properties'),{q('fo','font-size'):'8.5pt',q('style','font-size-asian'):'8.5pt',q('fo','font-weight'):'bold' if bold else 'normal'})
 st=E.SubElement(auto,q('style','style'),{q('style','name'):'ReportCell',q('style','family'):'table-cell'})
 E.SubElement(st,q('style','table-cell-properties'),{q('fo','padding'):'0.10cm',q('fo','border'):'0.5pt solid #cbd5e1',q('style','vertical-align'):'top'})
 st=E.SubElement(auto,q('style','style'),{q('style','name'):'ReportTable',q('style','family'):'table'})
 E.SubElement(st,q('style','table-properties'),{q('style','width'):'26.7cm',q('table','align'):'left',q('fo','margin-bottom'):'0.3cm'})
 body=E.SubElement(E.SubElement(root,q('office','body')),q('office','text'))
 lines=markdown.splitlines();i=0;tn=0
 while i<len(lines):
  line=lines[i]
  if line.startswith('|'):
   rows=[]
   while i<len(lines) and lines[i].startswith('|'):
    if not re.fullmatch(r'[| :\-]+',lines[i]):rows.append([s.strip().replace('**','') for s in lines[i].strip('|').split('|')])
    i+=1
   tn+=1;tab=E.SubElement(body,q('table','table'),{q('table','name'):f'Table{tn}',q('table','style-name'):'ReportTable'})
   nc=max(map(len,rows))
   weights={12:[2.4]+[2.6]*3+[2.05]*8,7:[2.3,3.2,2,2,2,7.5,7.5],4:[12,4.9,4.9,4.9],2:[4,22.7],6:[4.2,5.3,5.3,4,4,3.9]}.get(nc,[1]*nc)
   for ci,w in enumerate(weights):
    sn=f'T{tn}Column{ci}'
    st=E.SubElement(auto,q('style','style'),{q('style','name'):sn,q('style','family'):'table-column'})
    E.SubElement(st,q('style','table-column-properties'),{q('style','column-width'):f'{26.7*w/sum(weights):.4f}cm'})
    E.SubElement(tab,q('table','table-column'),{q('table','style-name'):sn})
   for ri,rr in enumerate(rows):
    parent=E.SubElement(tab,q('table','table-header-rows')) if ri==0 else tab
    row=E.SubElement(parent,q('table','table-row'))
    for s in rr+['']*(nc-len(rr)):
     c=cell(row,s);c.set(q('table','style-name'),'ReportCell')
     c.find('text:p',N).set(q('text','style-name'),'TableHead' if ri==0 else 'TableText')
   continue
  if line.startswith('#'):
   e=E.SubElement(body,q('text','h'),{q('text','outline-level'):str(min(len(line)-len(line.lstrip('#')),3))});e.text=line.lstrip('# ').replace('**','')
  elif line.strip():p(body,line.replace('**','')).set(q('text','style-name'),'Body')
  i+=1
 for name,b in figures.items():
  p(body,name+' — editable SVG supplied separately; source: Defra; derived calculations.')
  picture=E.fromstring(b);vb=[float(v) for v in picture.get('viewBox','0 0 1200 800').split()]
  width=min(24,17*vb[2]/vb[3])
  frame=E.SubElement(p(body,''),q('draw','frame'),{q('draw','name'):name,q('text','anchor-type'):'as-char',q('svg','width'):f'{width:.4f}cm',q('svg','height'):f'{width*vb[3]/vb[2]:.4f}cm'})
  E.SubElement(frame,q('draw','image'),{q('xlink','href'):'Pictures/'+name,q('xlink','type'):'simple',q('xlink','show'):'embed',q('xlink','actuate'):'onLoad'})
 styles=E.Element(q('office','document-styles'),{q('office','version'):'1.3'})
 au=E.SubElement(styles,q('office','automatic-styles'));pl=E.SubElement(au,q('style','page-layout'),{q('style','name'):'Landscape'})
 E.SubElement(pl,q('style','page-layout-properties'),{q('fo','page-width'):'29.7cm',q('fo','page-height'):'21cm',q('style','print-orientation'):'landscape',q('fo','margin'):'1.5cm'})
 masters=E.SubElement(styles,q('office','master-styles'));E.SubElement(masters,q('style','master-page'),{q('style','name'):'Standard',q('style','page-layout-name'):'Landscape'})
 manifest=E.Element(q('manifest','manifest'),{q('manifest','version'):'1.3'})
 files={'content.xml':xml(root),'styles.xml':xml(styles),**{'Pictures/'+n:b for n,b in figures.items()}}
 for n,m in [('/','application/vnd.oasis.opendocument.text'),('content.xml','text/xml'),('styles.xml','text/xml')]+[('Pictures/'+n,'image/svg+xml') for n in figures]:E.SubElement(manifest,q('manifest','file-entry'),{q('manifest','full-path'):n,q('manifest','media-type'):m})
 with zipfile.ZipFile(dest,'w') as z:
  z.writestr('mimetype','application/vnd.oasis.opendocument.text',compress_type=zipfile.ZIP_STORED)
  for n,b in files.items():z.writestr(n,b,compress_type=zipfile.ZIP_DEFLATED)
  z.writestr('META-INF/manifest.xml',xml(manifest))

def write_csv(path,rows):
 with open(path,'w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
