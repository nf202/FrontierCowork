#!/usr/bin/env python3
"""Native FreeCAD construction/read-back; execute with pinned image Python."""
import argparse, hashlib, json, math, sys
from pathlib import Path
sys.path.append('/usr/lib/freecad/lib')
import FreeCAD as A
import Part

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def box(doc, name, dims, origin, angle=0):
    o=doc.addObject('Part::Box',name)
    o.Length,o.Width,o.Height=dims
    o.Placement=A.Placement(A.Vector(*origin),A.Rotation(A.Vector(0,1,0),-angle))
    return o

def build(design,out):
    d=json.loads(Path(design).read_text()); z=d['support_elevations_m']; t=d['plate_thickness_mm']
    if len(z)!=5 or len(t)!=4 or any(type(v) not in (int,float) or not math.isfinite(v) for v in z+t): raise ValueError('finite dimensions required')
    doc=A.newDocument('Bridge')
    root=doc.addObject('App::DocumentObjectGroup','BridgeDatum')
    for prop,val in [('East_m',500.),('North_m',1000.),('Elevation_m',100.)]:
        root.addProperty('App::PropertyFloat',prop,'Survey datum'); setattr(root,prop,val)
    box(doc,'ProtectedSite',(80000,8000,100),(0,-2400,-500))
    for i,zz in enumerate(z): box(doc,f'Support{i}',(600,3200,300),(i*20000-300,0,(zz-100)*1000-300))
    for s in range(4):
        dz=(z[s+1]-z[s])*1000
        angle=math.degrees(math.atan2(dz,20000)); base=(z[s]-100)*1000
        chord=math.hypot(20000,dz)
        rot=A.Rotation(A.Vector(0,1,0),-angle)
        def add(name,dims,local):
            p=A.Vector(s*20000,0,base)+rot.multVec(A.Vector(*local))
            return box(doc,name,dims,(p.x,p.y,p.z),angle)
        add(f'Deck{s+1}',(chord,3200,100),(0,0,900))
        for g,y in enumerate((400,2800),1):
            prefix=f'S{s+1}G{g}'
            add(prefix+'Bottom',(chord,300,20),(0,y-150,0))
            add(prefix+'Web',(chord,10,860),(0,y-5,20))
            add(prefix+'Top',(chord,300,20),(0,y-150,880))
            if t[s]>0: add(prefix+'Plate',(8000,300,t[s]),((chord-8000)/2,y-150,-t[s]))
    doc.recompute(); doc.saveAs(str(Path(out).resolve())); A.closeDocument(doc.Name)

def inspect(model,out,step=None,export=False):
    doc=A.openDocument(str(Path(model).resolve())); doc.recompute()
    records=[]; shapes=[]
    datum=doc.getObject('BridgeDatum')
    for o in doc.Objects:
        if not hasattr(o,'Shape'): continue
        sh=o.Shape
        records.append({'name':o.Name,'type':o.TypeId,'length':float(o.Length) if hasattr(o,'Length') else None,
          'width':float(o.Width) if hasattr(o,'Width') else None,'height':float(o.Height) if hasattr(o,'Height') else None,
          'base':list(o.Placement.Base),'rotation':list(o.Placement.Rotation.Q),'valid':sh.isValid(),
          'solids':len(sh.Solids),'volume':sh.Volume,'bbox':[sh.BoundBox.XMin,sh.BoundBox.YMin,sh.BoundBox.ZMin,sh.BoundBox.XMax,sh.BoundBox.YMax,sh.BoundBox.ZMax]})
        shapes.append(sh)
    result={'freecad_version':A.Version()[:3],'model_sha256':digest(model),'objects':records,
      'datum':[datum.East_m,datum.North_m,datum.Elevation_m] if datum else None}
    if step:
        compound=Part.makeCompound(shapes)
        if export: compound.exportStep(str(Path(step).resolve()))
        read=Part.read(str(Path(step).resolve()))
        result['step']={'valid':read.isValid(),'solids':len(read.Solids),'volume':read.Volume,
          'bbox':[read.BoundBox.XMin,read.BoundBox.YMin,read.BoundBox.ZMin,read.BoundBox.XMax,read.BoundBox.YMax,read.BoundBox.ZMax],
          'symmetric_difference_volume':read.cut(compound).Volume+compound.cut(read).Volume,
          'sha256':digest(step)}
    Path(out).write_text(json.dumps(result,indent=2)); A.closeDocument(doc.Name)

if __name__=='__main__':
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='cmd',required=True)
    b=sub.add_parser('build'); b.add_argument('--design',required=True); b.add_argument('--out',required=True)
    i=sub.add_parser('inspect'); i.add_argument('--model',required=True); i.add_argument('--out',required=True); i.add_argument('--step'); i.add_argument('--export',action='store_true')
    a=p.parse_args(); build(a.design,a.out) if a.cmd=='build' else inspect(a.model,a.out,a.step,a.export)
