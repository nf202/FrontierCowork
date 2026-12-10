"""FreeCAD native solid readback and sequential NC cutter-sweep simulation."""
import json
import math
import os
import pathlib
import sys
import FreeCAD as App
import Part
import Mesh
import MeshPart

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from strict_nc import parse
from cad_guard import validate


def solid_delta(a,b):
    return float(a.cut(b).Volume + b.cut(a).Volume)


def measured_depth(shape):
    # One square millimetre of the P1 floor gives a native volume/height
    # measurement. Equivalence to the whole resulting shape below rejects
    # nonplanar floors or a correct centre hiding incorrect geometry elsewhere.
    column=Part.makeBox(1,1,14,App.Vector(40.5,28.5,0))
    return 14-float(shape.common(column).Volume)


def capsule(a,b,r,z,top):
    h=top-z
    if h <= 0: return None
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=math.hypot(dx,dy)
    first=Part.makeCylinder(r,h,App.Vector(a[0],a[1],z))
    if length < 1e-9: return first
    nx,ny=-dy*r/length,dx*r/length
    vertices=[App.Vector(a[0]+nx,a[1]+ny,z),App.Vector(b[0]+nx,b[1]+ny,z),
              App.Vector(b[0]-nx,b[1]-ny,z),App.Vector(a[0]-nx,a[1]-ny,z)]
    wire=Part.makePolygon(vertices+[vertices[0]])
    prism=Part.Face(wire).extrude(App.Vector(0,0,h))
    return first.fuse(prism).fuse(Part.makeCylinder(r,h,App.Vector(b[0],b[1],z))).removeSplitter()


def main():
    cfg=json.loads(pathlib.Path(os.environ['T09_NATIVE_CONFIG']).read_text())
    rev=pathlib.Path(cfg['revision']); out=pathlib.Path(cfg['out']); out.mkdir(parents=True,exist_ok=True)
    depth=float(cfg['depth']); issues=[]
    report={'schema':'sf5-09-native-engine/v1','tool_version':'.'.join(App.Version()[:3]),'depth_mm':depth,'native':True}
    report['fcstd_guard']=validate(rev/'workpiece.FCStd')
    doc=App.openDocument(str(rev/'workpiece.FCStd')); doc.recompute()
    housing=doc.getObject('Housing')
    if housing is None or not hasattr(housing,'Shape'):
        raise ValueError('editable final solid named Housing is missing')
    shape=housing.Shape
    if not shape.isValid() or len(shape.Solids)!=1: issues.append('Housing is not one valid solid')
    editable=housing.TypeId in ('Part::Cut','PartDesign::Body') and len(housing.OutListRecursive)>=4
    if not editable: issues.append('Housing has no editable dimensional feature construction')
    cad_depth=measured_depth(shape)
    shape.exportBrep(str(out/'cad_shape.brep'))
    imported=Part.read(str(rev/'workpiece.step'))
    export_delta=solid_delta(shape,imported)
    if not imported.isValid() or export_delta>0.5: issues.append('STEP differs from editable Housing')
    mesh=Mesh.Mesh(str(rev/'workpiece.obj'))
    objshape=Part.Shape(); objshape.makeShapeFromMesh(mesh.Topology,0.02)
    objsolid=Part.makeSolid(Part.Shell(objshape.Faces))
    obj_delta=solid_delta(shape,objsolid)
    if not mesh.isSolid() or obj_delta>4.0: issues.append(f'OBJ differs from editable Housing: {obj_delta:.6f} mm3')
    report['cad']={'editable':editable,'housing_type':housing.TypeId,'volume_mm3':shape.Volume,'measured_depth_mm':cad_depth,
                   'step_delta_mm3':export_delta,'obj_delta_mm3':obj_delta,
                   'pocket_center_material_at_z10':shape.isInside(App.Vector(41,29,10),1e-7,True),
                   'bore_center_material':shape.isInside(App.Vector(18,29,7),1e-7,True),
                   'rib_material':shape.isInside(App.Vector(60,11,13),1e-7,True)}
    radii={'T08':4.0,'T06':3.0,'T03':1.5}
    stickouts={'T08':32.0,'T06':38.0,'T03':48.0}
    fixture_mesh=Mesh.Mesh(str(pathlib.Path(__file__).resolve().parents[1]/'assets/fixture.stl'))
    fixture_shells=Part.Shape(); fixture_shells.makeShapeFromMesh(fixture_mesh.Topology,0.01)
    fixture=Part.makeCompound([Part.makeSolid(shell) for shell in fixture_shells.Shells])
    if fixture.Volume<=0: raise ValueError('frozen fixture has no native closed volume')
    stock=Part.makeBox(82,58,18)
    initial_volume=stock.Volume
    stages={}
    for stage in ('rough','finish'):
        moves=parse(rev/(stage+'.ngc')); before=stock.Volume; ncut=0
        for move in moves:
            a,b=move['start'],move['end']; r=radii.get(move['tool'])
            if r is None: raise ValueError('motion tool is not in frozen library')
            low,high=min(a[2],b[2]),max(a[2],b[2])
            cutter_sweep=capsule(a,b,r,low,high+stickouts[move['tool']])
            holder_sweep=capsule(a,b,12.0,low+stickouts[move['tool']],high+stickouts[move['tool']]+48.0)
            if cutter_sweep.common(fixture).Volume>0.01 or holder_sweep.common(fixture).Volume>0.01:
                issues.append(f'{stage} line {move["line"]}: full cutter/holder sweep intersects fixture')
            if cutter_sweep.distToShape(fixture)[0]<3.0-1e-6:
                issues.append(f'{stage} line {move["line"]}: cutter/fixture clearance below 3 mm')
            if move['mode']==0:
                if math.hypot(b[0]-a[0],b[1]-a[1])>1e-9 and min(a[2],b[2])<22-1e-7:
                    issues.append(f'{stage} line {move["line"]}: lateral rapid below Z22')
                if cutter_sweep.common(stock).Volume>0.01:
                    issues.append(f'{stage} line {move["line"]}: rapid intersects remaining stock')
                continue
            feed_limit=min(850,{'T08':1100,'T06':850,'T03':500}[move['tool']])
            if not 0<move['feed']<=feed_limit: issues.append(f'{stage}: cutting feed outside process/tool limit')
            xy=math.hypot(b[0]-a[0],b[1]-a[1]); low=min(a[2],b[2])
            if low>=18: continue
            if not move['spindle_on'] or move['spindle_rpm']!=9000 or not move['coolant']:
                issues.append(f'{stage}: cutting requires spindle M3 S9000 and flood M8')
            if xy>1e-9 and abs(a[2]-b[2])>1e-7: raise ValueError('cutting ramps are unsupported; use planar passes')
            cut=capsule(a,b,r,low,18)
            if cut is None: continue
            engaged=stock.common(cut)
            if engaged.Volume>1e-7: ncut+=1
            stock=stock.cut(cut).removeSplitter()
        removed=before-stock.Volume
        if ncut==0 or removed<0.1: issues.append(f'{stage}: no new material removed')
        if not stock.isValid() or len(stock.Solids)!=1: issues.append(f'{stage}: native stock is not one valid solid')
        stock.exportBrep(str(out/(stage+'_stock.brep')))
        mesh_out=MeshPart.meshFromShape(Shape=stock,LinearDeflection=0.015,AngularDeflection=0.12)
        mesh_out.write(str(out/(stage+'_stock.stl')))
        stages[stage]={'before_volume_mm3':before,'result_volume_mm3':stock.Volume,'material_removed_mm3':removed,
                       'engaged_segments':ncut,'mesh_facets':mesh_out.CountFacets}
    final_depth=measured_depth(stock)
    report['stock']={'initial_volume_mm3':initial_volume,'stages':stages,'measured_finish_depth_mm':final_depth,
                     'sequential':True,'engine':'FreeCAD Part exact planar capsule sweeps from every parsed G1'}
    report['issues']=issues; report['passed']=not issues
    (out/'geometry_stock.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,sort_keys=True))
    App.closeDocument(doc.Name)


try:
    main()
except Exception as exc:
    cfg=json.loads(pathlib.Path(os.environ['T09_NATIVE_CONFIG']).read_text())
    out=pathlib.Path(cfg['out']); out.mkdir(parents=True,exist_ok=True)
    (out/'geometry_stock.json').write_text(json.dumps({'native':True,'passed':False,'issues':[str(exc)]},indent=2)+'\n')
    print('NATIVE_FAILURE',repr(exc))
