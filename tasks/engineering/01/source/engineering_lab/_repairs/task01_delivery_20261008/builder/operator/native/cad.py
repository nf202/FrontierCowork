"""FreeCAD native geometry verifier. Invoked with environment, never script flags."""
import json, math, os
from pathlib import Path
import FreeCAD as App
import Part
I=Path(os.environ['SF5_CAD_INPUT']); O=Path(os.environ['SF5_CAD_OUTPUT'])
def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def near(a,b): return abs(float(a)-float(b))<1e-7
try:
    doc=App.openDocument(str(I/'cad/package_fixture.FCStd')); doc.recompute()
    need({o.Name for o in doc.Objects}=={'DatumBase','ThermalSpreader'},'unexpected CAD object')
    base=doc.getObject('DatumBase'); spreader=doc.getObject('ThermalSpreader')
    need(base.TypeId=='Part::Box' and spreader.TypeId=='Part::Box','not editable boxes')
    need(all(near(v,e) for v,e in zip([base.Length.Value,base.Width.Value,base.Height.Value,base.Placement.Base.x,base.Placement.Base.y,base.Placement.Base.z],[10,10,.5,0,0,-.5])) and near(base.Placement.Rotation.Angle,0),'protected datum moved or changed')
    l,w,h=spreader.Length.Value,spreader.Width.Value,spreader.Height.Value
    need(10<=l<=20 and 10<=w<=20 and .5<=h<=2,'spreader dimensions out of envelope')
    need(near(spreader.Placement.Base.x,5-l/2) and near(spreader.Placement.Base.y,5-w/2) and near(spreader.Placement.Base.z,0) and near(spreader.Placement.Rotation.Angle,0),'spreader misaligned')
    a=base.Shape.fuse(spreader.Shape).removeSplitter(); need(a.isValid() and len(a.Solids)==1,'invalid package union')
    b=Part.Shape(); b.read(str(I/'cad/package_envelope.step')); need(b.isValid() and len(b.Solids)==1,'invalid STEP')
    difference=a.cut(b).Volume+b.cut(a).Volume; need(difference<1e-6,'STEP does not match editable package')
    doc.saveAs(str(O/'package_fixture_roundtrip.FCStd'))
    a.exportStep(str(O/'package_envelope_verified.step'))
    reopened=Part.Shape(); reopened.read(str(O/'package_envelope_verified.step')); need(reopened.isValid() and abs(reopened.Volume-a.Volume)<1e-6,'STEP export/readback differs')
    outdoc=App.newDocument('ReopenedPackage'); obj=outdoc.addObject('Part::Feature','ReopenedEnvelope'); obj.Shape=reopened; outdoc.recompute(); outdoc.saveAs(str(O/'package_envelope_roundtrip.FCStd'))
    parent=json.loads((I/'parent.json').read_text()); heat=parent['metrics']['heat_w']; area=l*w
    data={'native':True,'parent':parent['id'],'datum_valid':True,'step_equivalent':True,'valid':True,'step_difference_mm3':difference,'volume_mm3':a.Volume,'spreader_area_mm2':area,'heat_w':heat,'junction_C':75+heat*1200/area}
    (O/'metrics.json').write_text(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+'\n'); print(json.dumps(data,sort_keys=True))
except Exception as exc:
    (O/'cad_failure.txt').write_text(type(exc).__name__+': '+str(exc)+'\n'); raise
