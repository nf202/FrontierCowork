from pathlib import Path
import os,sys,subprocess,zipfile
from lxml import etree as E
P=Path(__file__).parent;mode=os.environ.get('CB_CONTROL','reference');env=dict(os.environ)
new={'no_phantom_year_valid','last_year_nonzero','last_year_blank'}
if mode in new:env['CB_CONTROL']='reference'
subprocess.run([sys.executable,str(P/'solve_header_v1.py')],env=env,check=True)
if mode not in new:raise SystemExit()
f=Path(os.environ.get('CB_OUTPUT','/workspace/output'))/'appraisal.xlsx'
with zipfile.ZipFile(f)as z:parts={n:z.read(n)for n in z.namelist()}
ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'};q=lambda x:'{'+ns['m']+'}'+x
wb=E.fromstring(parts['xl/workbook.xml']);rs={x.get('Id'):x.get('Target')for x in E.fromstring(parts['xl/_rels/workbook.xml.rels'])};sh=next(x for x in wb.find('m:sheets',ns)if x.get('name')=='I- User Proforma');target=rs[sh.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')];part=target.lstrip('/')if target.startswith('/')else'xl/'+target;tree=E.fromstring(parts[part])
if mode=='no_phantom_year_valid':
 for row in[20,21,27,31,36,37,76,80,85,86]:
  cells=tree.xpath('//m:c[@r="CZ'+str(row)+'"]',namespaces=ns);assert len(cells)==1;cells[0].getparent().remove(cells[0]);assert not tree.xpath('//m:c[@r="CZ'+str(row)+'"]',namespaces=ns)
 # The actual last year remains present and explicitly zero.
 assert tree.xpath('//m:c[@r="CY20"]/m:v/text()',namespaces=ns)==['0']
else:
 c=tree.xpath('//m:c[@r="CY20"]',namespaces=ns)[0]
 if mode=='last_year_blank':c.getparent().remove(c);assert not tree.xpath('//m:c[@r="CY20"]',namespaces=ns)
 else:
  for child in list(c):c.remove(child)
  c.attrib.pop('t',None);E.SubElement(c,q('v')).text='1';assert c.find(q('v')).text=='1'
parts[part]=E.tostring(tree)
with zipfile.ZipFile(f,'w',zipfile.ZIP_DEFLATED)as z:
 for n,b in parts.items():z.writestr(n,b)
