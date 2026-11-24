"""Measure nonempty native vector geometry; do not prescribe labels or layout."""
from pathlib import Path
from xml.etree import ElementTree as ET
import copy,io,json,re,sys
import cairosvg
from PIL import Image

def validate(path):
    data=Path(path).read_text();root=ET.fromstring(data)
    if root.tag.rsplit('}',1)[-1]!='svg':return False
    native={'path','polygon','polyline','circle','ellipse','line','use'}
    reject={'image','feImage','foreignObject','script','animate','animateTransform','set'}
    geometry=0
    for el in root.iter():
        tag=el.tag.rsplit('}',1)[-1]
        if tag in reject:return False
        geometry+=tag in native
        for key,value in el.attrib.items():
            if key.rsplit('}',1)[-1]=='href' and value and not value.startswith('#'):return False
    if not geometry or re.search(r'@import',data,re.I):return False
    for match in re.finditer(r'url\s*\(\s*([^)]+)\)',data,re.I):
        if not match.group(1).strip().strip('"\'').startswith('#'):return False
    # Suppress page backgrounds/text: a blank polygon over a background is not a map.
    scene=copy.deepcopy(root)
    def trim(parent):
        for el in list(parent):
            tag=el.tag.rsplit('}',1)[-1]
            if tag in {'defs','clipPath','mask','symbol'}:continue
            if tag in {'rect','text','tspan','textPath','title','desc','metadata'}:parent.remove(el)
            else:trim(el)
    trim(scene)
    png=cairosvg.svg2png(bytestring=ET.tostring(scene),output_width=960,output_height=540)
    alpha=Image.open(io.BytesIO(png)).convert('RGBA').getchannel('A')
    box=alpha.getbbox()
    return box is not None and box[2]>box[0] and box[3]>box[1]

if __name__=='__main__':
    try:ok=validate(sys.argv[1]);error=None
    except Exception as exc:ok=False;error=type(exc).__name__+': '+str(exc)
    print(json.dumps({'visible_native_geometry':ok,'error':error}))
    sys.exit(0 if ok else 1)
