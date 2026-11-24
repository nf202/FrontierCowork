"""Native parametric mechanism checks before the unchanged source STEP helper."""
import hashlib,importlib.util,json,sys
from pathlib import Path
import FreeCAD as App
import Part

def check_fixture(fixture,radius):
    doc=App.openDocument(fixture)
    try:
        roles={o.role:o for o in doc.Objects if 'role' in o.PropertiesList}
        if len(roles)!=6: raise ValueError('Exact six native role features required')
        before={name:obj.Shape.copy() for name,obj in roles.items()}
        # Never trust a cached BRep that does not regenerate from the editable
        # dimensional feature graph. Recompute all dependencies, not just labels.
        for obj in doc.Objects: obj.touch()
        doc.recompute()
        for name,obj in roles.items():
            shape=obj.Shape
            if shape.isNull() or not shape.isValid(): raise ValueError('Editable graph does not regenerate a valid role shape')
            tolerance=max(1e-5,abs(shape.Volume)*1e-12)
            if abs(before[name].Volume-shape.Volume)>tolerance or before[name].cut(shape).Volume+shape.cut(before[name]).Volume>tolerance:
                raise ValueError('Cached native shape differs from its regenerated editable graph')
        for name,axis in [('target_frame',2),('sensor_frame',1)]:
            obj=roles[name]
            if obj.TypeId!='Part::Box': raise ValueError('Datum must remain a dimensional native frame marker')
            dimensions=[float(obj.Length),float(obj.Width),float(obj.Height)]
            if dimensions[axis]!=max(dimensions) or dimensions.count(max(dimensions))!=1: raise ValueError('Native datum marker principal axis differs from source')
            expected_axis=App.Vector(0,0,1) if axis==2 else App.Vector(0,1,0)
            if (obj.Placement.Rotation.multVec(expected_axis)-expected_axis).Length>1e-8: raise ValueError('Native frame orientation differs from the source axis')
        holes=roles['hole_array']
        if holes.TypeId!='Part::Cut' or holes.Tool.TypeId!='Part::MultiFuse' or len(holes.Tool.Shapes)!=3: raise ValueError('Three editable cylindrical bore tools and real subtraction required')
        tools=sorted(holes.Tool.Shapes,key=lambda o:o.Placement.Base.x)
        for i,obj in enumerate(tools):
            if obj.TypeId!='Part::Cylinder' or abs(float(obj.Radius)-4)>1e-7: raise ValueError('Editable bore diameter differs')
            if i and (abs(obj.Placement.Base.x-tools[i-1].Placement.Base.x-42)>1e-7 or abs(obj.Placement.Base.y-tools[i-1].Placement.Base.y)>1e-7): raise ValueError('Actual native bore pitch differs from42mm')
            axis=obj.Placement.Rotation.multVec(App.Vector(0,0,1))
            if (axis-App.Vector(0,0,1)).Length>1e-8: raise ValueError('Bore tool axis differs from source z-up manufacturing frame')
        expected=holes.Base.Shape.Volume-3*3.141592653589793*4**2*float(holes.Base.Height)
        if abs(holes.Shape.Volume-expected)>1e-5: raise ValueError('The three source bores must actually cut through the full plate')
        fillet=roles['fillet']
        if fillet.TypeId!='Part::Fillet' or len(fillet.Edges)!=6 or any(abs(float(row[1])-3)>1e-7 or abs(float(row[2])-3)>1e-7 for row in fillet.Edges): raise ValueError('Exactly six editable3mm fillet edges required')
        keepout=roles['keepout_envelope']
        if keepout.TypeId!='Part::Cylinder' or abs(float(keepout.Radius)-1000*radius)>1e-7 or abs(float(keepout.radius_m)-radius)>1e-7: raise ValueError('Native metre/mm safety envelope differs')
        if any(not obj.Shape.isValid() for obj in roles.values()): raise ValueError('Invalid native semantic shape')
        step=roles['locating_step']
        if step.TypeId!='Part::Box' or abs(float(step.Length)-64)>1e-7 or abs(float(step.Height)-12)>1e-7 or (step.Placement.Rotation.multVec(App.Vector(0,0,1))-App.Vector(0,0,1)).Length>1e-8: raise ValueError('Real locating-step width/height/Z-up orientation differs')
        role_step=Path(output).with_name('role_only.step')
        Part.export(list(roles.values()),str(role_step))
        reopened=Part.read(str(role_step))
        if reopened is None or not reopened.isValid() or len(reopened.Solids)!=6:
            raise ValueError('Role-only native STEP reimport lost an authored solid')
        destination=Path(output).with_name('recomputed.FCStd')
        # Coarse volume/bbox signatures alone do not bind a protected shape:
        # translating the bores can preserve every one of those statistics.
        # Freeze the full native BRep plus placement, independently regenerated.
        native_geometry={name:hashlib.sha256(json.dumps(dict(
            brep=obj.Shape.exportBrepToString(),placement=dict(base=[float(v) for v in obj.Placement.Base],
                quaternion=[float(v) for v in obj.Placement.Rotation.Q])),sort_keys=True).encode()).hexdigest()
            for name,obj in roles.items()}
        doc.saveAs(str(destination))
        return str(destination),native_geometry
    finally:
        App.closeDocument(doc.Name)
    

fixture,output,radius=sys.argv[1:4];radius=float(radius)
try:
    recomputed,native_geometry=check_fixture(fixture,radius)
except (ValueError,RuntimeError,OSError,AttributeError) as error:
    Path(output).write_text(json.dumps(dict(status='REJECT_NATIVE_ARTIFACT',reason=str(error)))+'\n')
    raise SystemExit(1)

helper=Path('/public/starter/runtime/readback_fixture.py')
spec=importlib.util.spec_from_file_location('unchanged_source_fixture_readback',helper);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
sys.argv=[str(helper),recomputed,'/public/starter/fixture_spec.yaml','/public/starter/docking_fixture_geometry.yaml',output]
if radius!=24: sys.argv.append('/event.json')
code=module.main()
if code==0:
    result=json.loads(Path(output).read_text())
    result['native_geometry_sha256']=native_geometry
    Path(output).write_text(json.dumps(result,sort_keys=True,allow_nan=False)+'\n')
raise SystemExit(code)
