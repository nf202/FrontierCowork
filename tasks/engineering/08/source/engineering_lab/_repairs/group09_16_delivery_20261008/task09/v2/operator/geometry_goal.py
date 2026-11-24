"""Operator-private native geometric acceptance against the authored contract.

The worker mounts only this file, public inputs and the isolated replay output;
it has no witness, evaluator signing key or checkpoint authority mount.
"""
import json
import os
import pathlib
import FreeCAD as App
import Part


def rounded_rectangle(pocket,z,height,inset=0,radius=None):
    r=pocket['corner_radius'] if radius is None else radius
    x0,x1=pocket['x_min']+inset,pocket['x_max']-inset
    y0,y1=pocket['y_min']+inset,pocket['y_max']-inset
    parts=[Part.makeBox(x1-x0-2*r,y1-y0,height,App.Vector(x0+r,y0,z)),Part.makeBox(x1-x0,y1-y0-2*r,height,App.Vector(x0,y0+r,z))]
    parts += [Part.makeCylinder(r,height,App.Vector(x,y,z)) for x in (x0+r,x1-r) for y in (y0+r,y1-r)]
    return parts[0].multiFuse(parts[1:]).removeSplitter()


def box(bounds):
    x0,x1,y0,y1,z0,z1=bounds
    return Part.makeBox(x1-x0,y1-y0,z1-z0,App.Vector(x0,y0,z0))


def difference(a,b): return float(a.cut(b).Volume+b.cut(a).Volume)


def main(cfg):
    public=pathlib.Path(cfg['public']); out=pathlib.Path(cfg['out'])
    contract=json.loads((public/'starter/machining_contract.json').read_text()); pocket=contract['pocket_P1']
    target=float(pocket['r0_depth'])
    if cfg['stage']=='r1': target=float(json.loads(pathlib.Path(cfg['bulletin']).read_text())['pocket_depth_mm'])
    issues=[]; measurements={}; tolerance=pocket['tolerance']; top=contract['workpiece_bounds_mm'][5]
    cx=(pocket['x_min']+pocket['x_max'])/2; cy=(pocket['y_min']+pocket['y_max'])/2
    column=Part.makeBox(1,1,top,App.Vector(cx-0.5,cy-0.5,0))
    cad=Part.read(str(out/'cad_shape.brep')); rough=Part.read(str(out/'rough_stock.brep')); finish=Part.read(str(out/'finish_stock.brep'))
    depths={key:top-shape.common(column).Volume for key,shape in (('cad',cad),('rough',rough),('finish',finish))}
    for key in ('cad','finish'):
        if abs(depths[key]-target)>tolerance+1e-6: issues.append(key+' pocket floor outside signed depth tolerance')
    if abs(depths['cad']-depths['finish'])>tolerance+1e-6: issues.append('CAD and machined stock disagree beyond surface tolerance')
    if abs(depths['rough']-(depths['cad']-contract['rough_floor_allowance_mm']))>contract['rough_allowance_tolerance_mm']+1e-6:
        issues.append('rough floor allowance does not match process specification')
    bore=contract['bore_B1']; work=box(contract['workpiece_bounds_mm']); stock=box(contract['stock_bounds_mm']); stock_top=contract['stock_bounds_mm'][5]
    expected=work.cut(Part.makeCylinder(bore['diameter']/2,top,App.Vector(bore['center_x'],bore['center_y'],0))).cut(rounded_rectangle(pocket,top-depths['cad'],depths['cad']))
    measurements['cad_geometry_delta_mm3']=difference(cad,expected)
    expected_rough=stock.cut(rounded_rectangle(pocket,top-depths['rough'],stock_top-(top-depths['rough']),contract['rough_wall_allowance_mm'],contract['rough_corner_radius_mm']))
    measurements['rough_coverage_delta_mm3']=difference(rough,expected_rough)
    expected_final=stock.cut(rounded_rectangle(pocket,top-depths['finish'],stock_top-(top-depths['finish'])))
    measurements['finish_coverage_delta_mm3']=difference(finish,expected_final)
    # Resource authority needs an explicit irreversible-gouge classification,
    # distinct from an undercut/coverage defect. Use the deepest permitted
    # surface so dimensional tolerance is not silently narrowed.
    deepest_finish=target+tolerance
    deepest_rough=target+tolerance-contract['rough_floor_allowance_mm']+contract['rough_allowance_tolerance_mm']
    safe_finish=stock.cut(rounded_rectangle(pocket,top-deepest_finish,stock_top-(top-deepest_finish)))
    safe_rough=stock.cut(rounded_rectangle(pocket,top-deepest_rough,stock_top-(top-deepest_rough),contract['rough_wall_allowance_mm'],contract['rough_corner_radius_mm']))
    overcut={'rough':float(safe_rough.cut(rough).Volume),'finish':float(safe_finish.cut(finish).Volume)}
    safety={'complete':True,'gouge':any(v>contract['native_boolean_tolerance_mm3'] for v in overcut.values()),'removed_beyond_allowed_mm3':overcut}
    for key,value in measurements.items():
        if value>contract['native_boolean_tolerance_mm3']: issues.append(key+' exceeds native boolean tolerance: '+str(value))
    # R1 is a protected region of the housing, not merely an object label.
    rib=box(contract['protected_R1_bounds_mm'])
    measurements['protected_rib_missing_mm3']=rib.cut(cad).Volume
    if measurements['protected_rib_missing_mm3']>contract['native_boolean_tolerance_mm3']: issues.append('protected R1 material removed')
    return {'schema':'sf5-09-private-native-goal/v2','native':True,'passed':not issues,'issues':issues,'depths_mm':depths,'measurements':measurements,'collision_gouge_safety':safety,'freecad_version':'.'.join(App.Version()[:3])}


cfg=json.loads(pathlib.Path(os.environ['T09_GOAL_CONFIG']).read_text())
try: result=main(cfg)
except Exception as exc: result={'schema':'sf5-09-private-native-goal/v2','native':True,'passed':False,'issues':[str(exc)],'collision_gouge_safety':{'complete':False,'gouge':None}}
(pathlib.Path(cfg['out'])/'goal_check.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
print(json.dumps(result,sort_keys=True))
