from pathlib import Path
import os,sys,subprocess,zipfile,json
from lxml import etree as E
P=Path(__file__).parent;mode=os.environ.get('CB_CONTROL','reference');values={'basis_annotation_valid': 'Captured energy (3,412 Btu/kWh)', 'basis_spaces_valid': 'Captured energy (3 412 Btu / kWh)', 'basis_wrong_factor': 'Captured energy (34,120 Btu/kWh)', 'basis_wrong_unit': 'Captured energy (3,412 Btu/MWh)', 'basis_conflicting_method': 'Captured energy (fossil fuel equivalency; 3,412 Btu/kWh)'}
subprocess.run([sys.executable,str(P/'solve_original.py')],env=dict(os.environ,CB_CONTROL='reference'if mode in values else mode),check=True)
if mode in values:
 out=Path(os.environ.get('CB_OUTPUT','/workspace/output'));p=out/'flow-brief.pptx';ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
 with zipfile.ZipFile(p)as z:parts={n:z.read(n)for n in z.namelist()}
 hits=[]
 for n,raw in list(parts.items()):
  if not(n.startswith('ppt/slides/slide')and n.endswith('.xml')):continue
  t=E.fromstring(raw)
  for row in t.findall('.//a:tbl/a:tr',ns):
   cs=row.findall('a:tc',ns)
   if len(cs)==4 and ''.join(cs[0].xpath('.//a:t/text()',namespaces=ns)).strip()=='OCT':
    nodes=cs[3].findall('.//a:t',ns);assert nodes
    nodes[0].text=values[mode]
    for x in nodes[1:]:x.text=''
    assert ''.join(cs[3].xpath('.//a:t/text()',namespaces=ns))==values[mode];hits.append(n)
  parts[n]=E.tostring(t)
 assert len(hits)==1,(mode,hits)
 with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED)as z:
  for n,raw in parts.items():z.writestr(n,raw)
 # Assert actual serialized semantic mutation, not ZIP metadata differences.
 with zipfile.ZipFile(p)as z:
  actual=E.fromstring(z.read(hits[0]));assert values[mode]in actual.xpath('.//a:t/text()',namespaces=ns)
 (out/'control-record.json').write_text(json.dumps({'control':mode,'edition':'OCT','basis':values[mode],'semantic_mutation_asserted':True},indent=2))
