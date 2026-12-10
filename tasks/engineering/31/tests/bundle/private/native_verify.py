"""Evaluator-owned native solid verification; never imports submitted code."""
import json,math,sys
from pathlib import Path
sys.path.append('/usr/lib/freecad/lib')
import FreeCAD as F
import Part

def check():
    d=F.openDocument('/work/bridge.FCStd');d.recompute();errors=[];want={}
    z=[100+(d.getObject('Support'+str(i)).Placement.Base.z+300)/1000 for i in range(5)]
    thick=[]
    for s in range(1,5):
        a=d.getObject(f'S{s}G1Plate');b=d.getObject(f'S{s}G2Plate')
        if bool(a)!=bool(b):errors.append('plate_pair_missing')
        thick.append(float(a.Height) if a else 0.)
        if a and b and abs(float(a.Height)-float(b.Height))>.000001:errors.append('unequal_plate_pair')
    def expected(name,size,base,rotation=None):
        sh=Part.makeBox(*size);sh.Placement=F.Placement(F.Vector(*base),rotation or F.Rotation())
        want[name]=(size,sh)
    expected('ProtectedSite',(80000,8000,100),(0,-2400,-500))
    for i,h in enumerate(z):expected(f'Support{i}',(600,3200,300),(i*20000-300,0,(h-100)*1000-300))
    for i in range(4):
        dz=(z[i+1]-z[i])*1000;chord=math.hypot(20000,dz)
        rot=F.Rotation(F.Vector(0,1,0),-math.degrees(math.atan2(dz,20000)))
        def span(name,size,pos):
            p=F.Vector(i*20000,0,(z[i]-100)*1000)+rot.multVec(F.Vector(*pos))
            expected(name,size,(p.x,p.y,p.z),rot)
        span(f'Deck{i+1}',(chord,3200,100),(0,0,900))
        for j,y in enumerate((400,2800),1):
            n=f'S{i+1}G{j}'
            span(n+'Bottom',(chord,300,20),(0,y-150,0))
            span(n+'Web',(chord,10,860),(0,y-5,20))
            span(n+'Top',(chord,300,20),(0,y-150,880))
            if thick[i]>0:span(n+'Plate',(8000,300,thick[i]),((chord-8000)/2,y-150,-thick[i]))
    shapes={o.Name:o for o in d.Objects if hasattr(o,'Shape')}
    if set(shapes)!=set(want):errors.append('unexpected_or_missing_solids')
    for name,(size,expect) in want.items():
        o=shapes.get(name)
        if o is None:continue
        if o.TypeId!='Part::Box':errors.append(name+':not_editable_box');continue
        if not o.Shape.isValid() or len(o.Shape.Solids)!=1:errors.append(name+':invalid_solid');continue
        if any(abs(float(v)-x)>.02 for v,x in zip((o.Length,o.Width,o.Height),size)):errors.append(name+':dimensions')
        # Apply the public coordinate tolerance, then prove the BRep matches
        # those independently checked editable dimensions and placement.
        candidate=Part.makeBox(float(o.Length),float(o.Width),float(o.Height));candidate.Placement=o.Placement
        for v in candidate.Vertexes:
            if min(max(abs(v.Point[k]-w.Point[k]) for k in range(3)) for w in expect.Vertexes)>.02000001:
                errors.append(name+':placement');break
        delta=o.Shape.cut(candidate).Volume+candidate.cut(o.Shape).Volume
        if delta>max(1,candidate.Volume*1e-7):errors.append(name+':brep_property_mismatch')
    datum=d.getObject('BridgeDatum')
    if not datum or [datum.East_m,datum.North_m,datum.Elevation_m]!=[500,1000,100]:errors.append('survey_datum')
    native=Part.makeCompound([o.Shape for o in shapes.values()]);step=Part.read('/work/bridge.step')
    diff=step.cut(native).Volume+native.cut(step).Volume
    if not step.isValid() or len(step.Solids)!=len(native.Solids) or diff>max(1,native.Volume*1e-7):errors.append('step_native_mismatch')
    return {'valid':not errors,'errors':errors,'support_elevations_m':z,'plate_thickness_mm':thick,
      'step_symmetric_difference_mm3':diff,'native_volume_mm3':native.Volume,'solid_count':len(native.Solids),'freecad_version':F.Version()[:3]}
try: result=check()
except Exception as e:result={'valid':False,'errors':[type(e).__name__+':'+str(e)]}
Path('/work/verified.json').write_text(json.dumps(result,indent=2))
