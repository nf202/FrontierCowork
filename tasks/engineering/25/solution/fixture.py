"""Private source-bound editable fixture construction; no receipt/report reuse."""
import argparse
from pathlib import Path
import FreeCAD as App

p=argparse.ArgumentParser();p.add_argument('--phase',choices=['baseline','suffix'],required=True);a=p.parse_args()
radius=24. if a.phase=='baseline' else 32.
doc=App.newDocument('InspectionDockingFixture')
def props(obj,role,**values):
    obj.addProperty('App::PropertyString','role');obj.role=role
    for key,value in values.items():
        kind='App::PropertyVector' if isinstance(value,tuple) else 'App::PropertyInteger' if isinstance(value,int) else 'App::PropertyFloat'
        obj.addProperty(kind,key);setattr(obj,key,App.Vector(*value) if isinstance(value,tuple) else value)
    return obj
def box(name,length,width,height,at=(0,0,0)):
    o=doc.addObject('Part::Box',name);o.Length=length;o.Width=width;o.Height=height;o.Placement.Base=App.Vector(*at);return o
props(box('TARGET_FRAME',2,2,10),'target_frame',origin=(0.,0.,0.),axis=(0.,0.,1.))
props(box('SENSOR_FRAME',2,10,2,(120,0,40)),'sensor_frame',origin=(120.,0.,40.),axis=(0.,1.,0.))
plate=box('BorePlate',120,20,10,(-18,-10,0));tools=[]
for i in range(3):
    c=doc.addObject('Part::Cylinder','BoreTool'+str(i));c.Radius=4;c.Height=10;c.Placement.Base=App.Vector(i*42,0,0);tools.append(c)
fuse=doc.addObject('Part::MultiFuse','BoreTools');fuse.Shapes=tools
cut=doc.addObject('Part::Cut','Hole_Array');cut.Base=plate;cut.Tool=fuse
props(cut,'hole_array',count=3,pitch_mm=42.,diameter_mm=8.)
keep=doc.addObject('Part::Cylinder','Keepout_Envelope');keep.Radius=radius*1000;keep.Height=.8
props(keep,'keepout_envelope',radius_m=radius)
base=box('RoundSupport',40,24,10,(0,35,0));fillet=doc.addObject('Part::Fillet','Fillet');fillet.Base=base
fillet.Edges=[(i,3.,3.) for i in (1,3,5,7,9,11)]
props(fillet,'fillet',radius_mm=3.)
props(box('Locating_Step',64,18,12,(0,-40,0)),'locating_step',width_mm=64.,height_mm=12.)
doc.recompute()
for obj in (cut,fillet,keep):
    if obj.Shape.isNull() or not obj.Shape.isValid(): raise RuntimeError('Native authored feature failed: '+obj.Name)
out=Path('/workspace/candidate')/('r00' if a.phase=='baseline' else 'r01');out.mkdir(parents=True,exist_ok=True)
doc.saveAs(str(out/'docking_fixture.FCStd'));App.closeDocument(doc.Name)
