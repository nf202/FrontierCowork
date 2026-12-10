"""Native and continuation diagnostics; exact aesthetics remain independent rubric."""
import csv,hashlib,io,re,json
from pathlib import Path
from xml.etree import ElementTree as ET

def geometry_signature(path):
 fields={'d','points','cx','cy','r','x','y','x1','x2','y1','y2','width','height','rx','ry','transform'}
 root=ET.parse(path);items=[]
 for e in root.iter():
  tag=e.tag.rsplit('}',1)[-1]
  if tag in ['text','tspan','metadata','title','desc','image']:continue
  items.append((tag,sorted((k,v) for k,v in e.attrib.items() if k in fields)))
 return items

def continuation_command(folder):
 """Use the supplied documented continuation flags; never execute README shell syntax."""
 import shlex
 folder=Path(folder);readme=folder/'README.md';body=readme.read_text() if readme.exists() else ''
 body=body.replace('\\\n',' ')
 for line in body.splitlines():
  if 'reconstruct.py' not in line or '--initialize' in line:continue
  try:tokens=shlex.split(line.strip())
  except ValueError:continue
  if not tokens or tokens[0] not in ['python','python3','/usr/bin/python3']:continue
  if len(tokens)>1 and Path(tokens[1]).name=='reconstruct.py':
   args=[str(folder.parent/t[len('/work/'):]) if t.startswith('/work/') else t for t in tokens[2:]]
   return ['/usr/bin/python3',str(folder/'reconstruct.py'),*args]
 return ['/usr/bin/python3',str(folder/'reconstruct.py')]

def render_signature(path):
 import cairosvg
 return hashlib.sha256(cairosvg.svg2png(url=str(path))).hexdigest()

def inspect_visual(folder,q):
 from PIL import Image
 checks=[];folder=Path(folder)
 try:
  root=ET.parse(folder/'editable.svg');objects=[e for e in root.iter() if e.tag.rsplit('}',1)[-1] in ['circle','path','polyline','line','rect','polygon','ellipse']]
  checks.append(('native_vector_geometry',len(objects)>=3,{'geometry_objects':len(objects)}))
  rendered=render_signature(folder/'editable.svg');checks.append(('svg_actually_renders',bool(rendered),rendered))
 except Exception as ex:checks.append(('svg_actually_renders',False,str(ex)))
 try:
  im=Image.open(folder/'overlay.png');im.load();checks.append(('overlay_opens',im.width>100 and im.height>100,{'size':im.size}))
 except Exception as ex:checks.append(('overlay_opens',False,str(ex)))
 return checks

def mutate_visual_csv(folder,q):
 name='digitized.csv' if q=='Q59' else 'pairs.csv'
 if q=='Q59' and (Path(folder)/'csv_bindings.json').exists():
  name=json.loads((Path(folder)/'csv_bindings.json').read_text()).get('digitized',{}).get('path',name)
 p=(Path(folder)/name).resolve()
 if not p.is_relative_to(Path(folder).resolve()):raise ValueError('CSV continuation path escapes output')
 with p.open(encoding='utf-8-sig',newline='') as f:reader=csv.DictReader(f);columns=reader.fieldnames;rows=list(reader)
 if not rows:return None
 target=['flow','flow_cfs','discharge_cfs','discharge_ft3_s','discharge','flow_ft3_s'] if q=='Q59' else ['observed_m','observed','obs_m','observed_m_mllw','observed_mllw_m']
 lookup={re.sub(r'[^a-z0-9]+','_',k.lower()).strip('_'):k for k in columns}
 field=next((lookup[x] for x in target if x in lookup),None)
 if field is None and q=='Q59' and (Path(folder)/'csv_bindings.json').exists():
  field=json.loads((Path(folder)/'csv_bindings.json').read_text()).get('digitized',{}).get('columns',{}).get('flow')
  if field not in columns:field=None
 if field is None:
  # Do not reject unknown legal CSV column names; mark this probe inconclusive for review.
  return None
 idx=len(rows)//2;old=float(rows[idx][field]);new=old*1.25 if q=='Q59' else old+.2;rows[idx][field]=str(new)
 with p.open('w') as f:writer=csv.DictWriter(f,columns);writer.writeheader();writer.writerows(rows)
 return {'file':name,'row':idx,'field':field,'old':old,'new':new,'pixel_coordinates_unchanged':True}

def continuation_cwd(folder):
 """Interpret a documented local script invocation from its stated directory.

 reconstruct.py is invoked inside out; out/reconstruct.py is invoked from
 the workspace. Absolute invocations and undocumented defaults retain the
 previous workspace cwd. No README shell expression is executed.
 """
 import shlex
 folder=Path(folder);readme=folder/'README.md'
 body=readme.read_text() if readme.exists() else ''
 body=body.replace('\\\n',' ')
 for line in body.splitlines():
  if 'reconstruct.py' not in line or '--initialize' in line:continue
  try:tokens=shlex.split(line.strip())
  except ValueError:continue
  if not tokens or tokens[0] not in ['python','python3','/usr/bin/python3']:continue
  if len(tokens)>1 and Path(tokens[1]).name=='reconstruct.py':
   return folder if Path(tokens[1])==Path('reconstruct.py') else folder.parent
 return folder.parent
