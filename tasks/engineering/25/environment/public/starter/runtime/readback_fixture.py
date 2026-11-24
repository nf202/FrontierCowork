"""Original neutral native readback, preserving the commissioned six-role gates.

No supplied CAD/old helper is loaded. FreeCAD is imported only for actual native
execution. Public role-property and STEP conditions are mechanically checked.
"""
import hashlib,json,math,sys
from pathlib import Path

ROLES=('target_frame','sensor_frame','hole_array','keepout_envelope','fillet','locating_step')
FIELDS={'target_frame':('origin','axis'),'sensor_frame':('origin','axis'),'hole_array':('count','pitch_mm','diameter_mm'),'keepout_envelope':('radius_m',),'fillet':('radius_mm',),'locating_step':('width_mm','height_mm')}
ALIASES={'target_frame':('target_frame','targetframe'),'sensor_frame':('sensor_frame','sensorframe'),'hole_array':('hole_array','holearray','mount_hole'),'keepout_envelope':('keepout','keep_out'),'fillet':('fillet',),'locating_step':('locating_step','locatingstep')}
def require(ok,message):
    if not ok:raise ValueError(message)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def vector(value):
    if isinstance(value,(list,tuple)):out=list(map(float,value))
    else:out=[float(getattr(value,k))for k in('x','y','z')]
    require(len(out)==3 and all(math.isfinite(x)for x in out),'finite 3-vector');return out
def role_name(value):return str(value).strip().lower().replace('-','_').replace(' ','_')
def dimensions(shape):
    b=shape.BoundBox;return [float(b.XLength),float(b.YLength),float(b.ZLength)]
def radii(shape,kind):
    out=[]
    for item in getattr(shape,'Faces'if kind=='surface'else'Edges'):
        primitive=getattr(item,'Surface'if kind=='surface'else'Curve',None)
        if primitive is not None and hasattr(primitive,'Radius'):
            value=float(primitive.Radius)
            if math.isfinite(value)and value>0:out.append(value)
    return out
def metrics(shape):
    return {'volume':float(shape.Volume),'bbox_mm':dimensions(shape),'cylinder_radii_mm':radii(shape,'surface'),'curve_radii_mm':radii(shape,'curve'),'solid_count':len(shape.Solids)}
def expected(geometry,event=None):
    require(geometry.get('format')=='original-client-geometry-r1'and geometry.get('units')=='mm','trusted geometry format')
    required=geometry['roles'];require(set(required)==set(ROLES),'exact source six roles')
    result={role:{'role':role,**{name:required[role][name]for name in FIELDS[role]}}for role in ROLES}
    if event is not None:
        radius=float(event['keepout_radius_m']);require(math.isfinite(radius)and radius>0,'finite issued radius');result['keepout_envelope']['radius_m']=radius
    return result
def inspect_objects(objects,requirement):
    byrole={};values={};shape_info={};seen=set()
    for obj in objects:
        if 'role'not in getattr(obj,'PropertiesList',[]):continue
        role=role_name(obj.role)
        require(role in ROLES and role not in byrole,'unique exact role properties');byrole[role]=obj
    require(set(byrole)==set(ROLES),'all six native role objects')
    for role,obj in byrole.items():
        label=role_name(obj.Label);require(any(v in label for v in ALIASES[role]),'source semantic label')
        values[role]={'role':role}
        for name,want in requirement[role].items():
            if name=='role':continue
            require(name in obj.PropertiesList,'native dimensional property missing '+role+'/'+name)
            actual=vector(getattr(obj,name))if isinstance(want,list)else float(getattr(obj,name))
            if isinstance(want,list):require(all(abs(a-b)<=1e-5 for a,b in zip(actual,want)),'source native vector differs')
            else:require(math.isfinite(actual)and abs(actual-float(want))<=1e-5,'source native dimension differs')
            values[role][name]=actual
        s=obj.Shape;require(not s.isNull()and s.isValid()and s.Solids and math.isfinite(s.Volume)and s.Volume>0,'native positive valid solid')
        info=metrics(s);shape_info[role]=info;signature=(info['volume'],tuple(info['bbox_mm']))
        require(signature not in seen,'one generic solid reused across semantic roles');seen.add(signature)
        if role in('target_frame','sensor_frame'):
            origin=requirement[role]['origin'];points=[vector(v.Point)for v in s.Vertexes]
            require(any(all(abs(a-b)<=1e-4 for a,b in zip(p,origin))for p in points),'no native vertex at source datum')
    require(sum(abs(r-4)<=1e-3 for r in shape_info['hole_array']['cylinder_radii_mm'])>=3,'three native 8mm hole surfaces')
    require(any(abs(r-3)<=1e-3 for r in shape_info['fillet']['curve_radii_mm']),'native 3mm fillet edge')
    box=shape_info['locating_step']['bbox_mm'];require(all(any(abs(v-x)<=1e-3 for v in box)for x in(64,12)),'native locating step 64 by12')
    return byrole,{'property_values':values,'shape_metrics':shape_info,'required_roles':list(ROLES),'missing_roles':[],'semantic_mismatches':{},'topology_mismatches':{}}
def step_checks(parts):
    info=[metrics(s)for s in parts];surfaces=[r for x in info for r in x['cylinder_radii_mm']];curves=[r for x in info for r in x['curve_radii_mm']]
    require(sum(abs(r-4)<=1e-3 for r in surfaces)>=3,'STEP lost cylindrical holes')
    require(any(abs(r-3)<=1e-3 for r in curves),'STEP lost fillet topology')
    require(any(all(any(abs(v-x)<=1e-3 for v in item['bbox_mm'])for x in(64,12))for item in info),'STEP lost locating step')
    return {'hole_cylinders':sum(abs(r-4)<=1e-3 for r in surfaces),'fillet_edges':sum(abs(r-3)<=1e-3 for r in curves),'bbox_mm':[x['bbox_mm']for x in info],'volume':sum(x['volume']for x in info),'shape_count':len(info)}
def main():
    if len(sys.argv)not in(5,6):return 2
    source,spec,geometry,destination=map(Path,sys.argv[1:5]);event_path=Path(sys.argv[5])if len(sys.argv)==6 else None
    def publish(value):destination.write_text(json.dumps(value,sort_keys=True,allow_nan=False)+'\n')
    try:
        import FreeCAD as App
        import Part
        requirement=expected(json.loads(geometry.read_text()),json.loads(event_path.read_text())if event_path else None)
        require(json.loads(spec.read_text())['format']=='original-current-client-spec','trusted current spec')
    except Exception as error:
        publish({'status':'HOLD_RUNTIME','reason':'trusted native/source dependency unavailable','error':repr(error)});return 2
    doc=None
    try:
        require(source.is_file()and source.stat().st_size>=128,'ordinary native candidate required')
        doc=App.openDocument(str(source));require(doc is not None,'native document did not open')
        objects=list(doc.Objects);roles,inventory=inspect_objects(objects,requirement)
        solids=[o for o in objects if hasattr(o,'Shape')and not o.Shape.isNull()and o.Shape.Solids]
        require(bool(solids),'native solid graph required')
        step=destination.with_name('docking_fixture_readback.step');Part.export(solids,str(step));shape=Part.read(str(step));require(shape is not None,'native STEP import returned none')
        if isinstance(shape,(list,tuple)):parts=list(shape)
        else:parts=list(shape.Solids)if shape.Solids else list(getattr(shape,'Shapes',[]))or[shape]
        detail=step_checks(parts)
        try:App.closeDocument(doc.Name)
        except Exception as error:
            doc=None;publish({'status':'HOLD_RUNTIME','reason':'trusted native document closure failed','error':repr(error)});return 2
        doc=None
        publish({'status':'NATIVE_READBACK','object_count':len(objects),'solid_count':len(solids),'semantic_inventory':inventory,'step_semantic':detail,'step':str(step),'step_sha256':sha(step),'FCStd_sha256':sha(source),'geometry_sha256':sha(geometry),'spec_sha256':sha(spec),'event_sha256':sha(event_path)if event_path else None});return 0
    except (ValueError,RuntimeError,AttributeError,TypeError,KeyError)as error:
        publish({'status':'REJECT_NATIVE_ARTIFACT','error':repr(error)});return 1
    finally:
        if doc is not None:
            try:App.closeDocument(doc.Name)
            except Exception as error:
                publish({'status':'HOLD_RUNTIME','reason':'trusted native document closure failed','error':repr(error)});return 2
if __name__=='__main__':raise SystemExit(main())
