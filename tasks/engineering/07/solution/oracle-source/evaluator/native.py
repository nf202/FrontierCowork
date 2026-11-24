#!/usr/bin/env python3
"""Native geometric read-back. Invoked as an unprivileged, isolated child."""
import csv, hashlib, json, math, os, sys, zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

def fail(message):
    raise ValueError(message)

def finite(value):
    x=float(value)
    if not math.isfinite(x): fail('non-finite coordinate')
    return x

def rows(path):
    with Path(path).open() as f: return list(csv.DictReader(f))

def surface(terrain,x,y):
    grid={(finite(r['x_m']),finite(r['y_m'])):finite(r['z_m']) for r in terrain}
    xs=sorted({a for a,b in grid}); ys=sorted({b for a,b in grid})
    if len(grid)!=len(xs)*len(ys): fail('terrain is not rectangular')
    if not xs[0]<=x<=xs[-1] or not ys[0]<=y<=ys[-1]: fail('geometry outside supplied terrain')
    i=min(len(xs)-2,max(0,next((i for i in range(len(xs)-1) if xs[i]<=x<=xs[i+1]),len(xs)-2)))
    j=min(len(ys)-2,max(0,next((i for i in range(len(ys)-1) if ys[i]<=y<=ys[i+1]),len(ys)-2)))
    a,b=xs[i:i+2]; c,d=ys[j:j+2]; u=(x-a)/(b-a); v=(y-c)/(d-c)
    return (1-u)*(1-v)*grid[a,c]+u*(1-v)*grid[b,c]+(1-u)*v*grid[a,d]+u*v*grid[b,d]

def interp(points,s):
    if not -1e-8<=s<=points[-1][0]+1e-8: fail('station outside native alignment')
    import bisect
    i=max(0,min(len(points)-2,bisect.bisect_right([p[0] for p in points],s)-1))
    a,b=points[i:i+2]; t=(s-a[0])/(b[0]-a[0])
    return tuple(a[k]+t*(b[k]-a[k]) for k in (1,2,3))

def segment_distance(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]; den=dx*dx+dy*dy
    t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/den)) if den else 0
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)

def safe_archive(path):
    with zipfile.ZipFile(path) as z:
        if sum(x.file_size for x in z.infolist())>30_000_000: fail('FCStd expanded size limit')
        if any(x.filename.startswith('/') or '..' in Path(x.filename).parts for x in z.infolist()): fail('unsafe FCStd member')
        xml=z.read('Document.xml')
        if b'<!DOCTYPE' in xml.upper() or b'<!ENTITY' in xml.upper() or b'Python' in xml or b'Proxy' in xml: fail('FCStd Python/proxy/DTD content is prohibited')
        doc=ET.fromstring(xml)
        objects=doc.find('Objects')
        if objects is None or len(objects)>100: fail('invalid native object set')
        for obj in objects.findall('Object'):
            if obj.get('type') not in {'Part::Feature','App::DocumentObjectGroup'}: fail('non-allowlisted native object type: '+str(obj.get('type')))
        for p in doc.findall('.//Property'):
            if p.get('type')=='App::PropertyPythonObject': fail('active native property prohibited')
            if p.get('type')=='App::PropertyExpressionEngine':
                eng=p.find('ExpressionEngine')
                if eng is None or len(eng) or eng.get('count','0')!='0': fail('nonempty expression engine prohibited')

def sample_shape(shape):
    if len(shape.Wires)!=1 or shape.isClosed() or not shape.isValid(): fail('Alignment must be one open valid wire')
    pts=[]; radii=[]; curves=0; previous_tangent=None
    for edge in shape.OrderedEdges if hasattr(shape,'OrderedEdges') else shape.Wires[0].OrderedEdges:
        name=type(edge.Curve).__name__
        if name not in {'BSplineCurve','BezierCurve','Circle','Line','LineSegment'}: fail('unsupported native curve '+name)
        curve=edge.Curve
        if name in {'BSplineCurve','BezierCurve'}:
            import numpy as np
            from numpy.polynomial import Polynomial as P
            if curve.Degree>3 or curve.isRational(): fail('use non-rational degree<=3 native spline curves')
            knots=curve.getKnots() if name=='BSplineCurve' else [edge.FirstParameter,edge.LastParameter]
            knots=sorted({max(edge.FirstParameter,min(edge.LastParameter,k)) for k in knots}|{edge.FirstParameter,edge.LastParameter})
            last_span_tangent=None
            for lo,hi in zip(knots,knots[1:]):
                a,b=curve.value(lo),curve.value(hi)
                if math.hypot(b.x-a.x,b.y-a.y)<.2: fail('spline knot-span horizontal chord must be at least0.2m')
                us=np.array([0.,1/3,2/3,1.]); vals=[curve.value(lo+float(u)*(hi-lo)) for u in us]
                px=P(np.polynomial.polynomial.polyfit(us,[v.x-a.x for v in vals],3)); py=P(np.polynomial.polynomial.polyfit(us,[v.y-a.y for v in vals],3)); pz=P(np.polynomial.polynomial.polyfit(us,[v.z-a.z for v in vals],3))
                dx,dy=px.deriv(),py.deriv(); cross=dx*dy.deriv()-dy*dx.deriv(); speed2=dx*dx+dy*dy
                def unit_at(u):
                    vec=np.array([dx(u),dy(u),pz.deriv()(u)]); return vec/np.linalg.norm(vec)
                if last_span_tangent is not None and np.linalg.norm(last_span_tangent-unit_at(0))>1e-5: fail('spline has a tangent discontinuity at knot')
                last_span_tangent=unit_at(1)
                critical=2*cross.deriv()*speed2-3*cross*speed2.deriv()
                test=[0.,1.]
                gradecritical=2*pz.deriv(2)*speed2-pz.deriv()*speed2.deriv()
                for polynomial in (critical,speed2.deriv(),gradecritical):
                    test.extend(float(r.real) for r in polynomial.roots() if abs(r.imag)<1e-7 and 0<r.real<1)
                for u in test:
                    q=float(speed2(u)); n=abs(float(cross(u)))
                    if q<1e-10: fail('singular/near-stationary horizontal spline')
                    if 100*abs(float(pz.deriv()(u)))/math.sqrt(q)>3+1e-6: fail('native spline grade exceeds3percent')
                    if n>1e-12: radii.append(q**1.5/n)
        elif name=='Circle':
            # Projection of a spatial circle is an ellipse. Its global minimum
            # radius is a conservative bound for any partial arc.
            radii.append(curve.Radius*abs(curve.Axis.z)**2)
        n=max(20,math.ceil(edge.Length/.05)+1)
        if n>20000: fail('native edge sampling bound exceeded')
        ep=edge.discretize(Number=n)
        if pts and (ep[0]-pts[-1]).Length>.001:
            ep.reverse()
        if pts and (ep[0]-pts[-1]).Length>.001: fail('disconnected alignment edges')
        start_tangent=edge.tangentAt(edge.FirstParameter); end_tangent=edge.tangentAt(edge.LastParameter)
        if start_tangent.dot(ep[1]-ep[0])<0: start_tangent,end_tangent=-end_tangent,-start_tangent
        start_tangent.normalize(); end_tangent.normalize()
        if previous_tangent is not None and (previous_tangent-start_tangent).Length>1e-5: fail('native edges have a tangent discontinuity')
        previous_tangent=end_tangent
        pts.extend(ep if not pts else ep[1:])
        if name not in {'Line','LineSegment'}: curves+=1
    if not curves: fail('polyline/station-table alignment is prohibited; use native curves')
    if len(pts)<10: fail('insufficient native geometry')
    result=[]; station=0
    for i,p in enumerate(pts):
        xyz=tuple(finite(a) for a in (p.x,p.y,p.z))
        if i:
            ds=math.hypot(p.x-pts[i-1].x,p.y-pts[i-1].y)
            if ds<1e-9: fail('zero horizontal interval')
            station+=ds
        result.append((station,)+xyz)
    for a,b,c in zip(result,result[1:],result[2:]):
        ab=math.dist(a[1:3],b[1:3]); bc=math.dist(b[1:3],c[1:3]); ac=math.dist(a[1:3],c[1:3])
        cross=abs((b[1]-a[1])*(c[2]-a[2])-(b[2]-a[2])*(c[1]-a[1]))
        if cross>1e-11: radii.append(ab*bc*ac/(2*cross))
    return result,radii

def evaluate(candidate,assets,dest):
    import FreeCAD as App, Part
    c=json.loads((assets/'contract.json').read_text())
    safe_archive(candidate/'alignment.FCStd')
    doc=App.openDocument(str(candidate/'alignment.FCStd'))
    alignment=doc.getObject('Alignment'); datum=doc.getObject('SiteDatum')
    if alignment is None or datum is None: fail('Alignment or protected SiteDatum absent')
    box=datum.Shape.BoundBox
    if max(abs(v-t) for v,t in zip((box.XMin,box.YMin,box.ZMin,box.XMax,box.YMax,box.ZMax,datum.Shape.Volume),(-5,-5,100,-4,-4,101,1)))>1e-7: fail('protected SiteDatum changed')
    points,radii=sample_shape(alignment.Shape)
    if not c['min_length_m']<=points[-1][0]<=c['max_length_m']: fail('length outside110–145m')
    if abs(points[-1][0]-120)>.5: fail('endpoint must terminate at CP04 station120 ±0.5m')
    if len(radii)<2 or min(radii)<c['min_radius_m']-.01: fail('native horizontal radius/curvature requirement failed')
    terrain=rows(assets/'terrain.csv')
    maxgrade=max(100*abs(b[3]-a[3])/(b[0]-a[0]) for a,b in zip(points,points[1:]))
    if maxgrade>c['max_grade_percent']+1e-6: fail('grade exceeds3percent')
    surferr=max(abs(p[3]-surface(terrain,p[1],p[2])) for p in points)
    if surferr>c['profile_z_tolerance_m']: fail('native alignment does not consume terrain elevation')
    residuals={}
    for cp in rows(assets/'control_points.csv'):
        p=points[-1][1:] if cp['point_id']=='CP04' else interp(points,min(finite(cp['station_m']),points[-1][0]))
        xy=math.dist(p[:2],(finite(cp['easting_m']),finite(cp['northing_m'])))
        z=abs(p[2]-finite(cp['elevation_m']))
        tol=c['endpoint_tolerance_m'] if cp['point_id'] in {'CP01','CP04'} else c['interior_tolerance_m']
        if xy>tol or z>c['elevation_tolerance_m']: fail('control residual '+cp['point_id'])
        residuals[cp['point_id']]={'plan_m':xy,'elevation_m':z}
    for row in rows(assets/'survey_elevations.csv'):
        if abs(interp(points,min(finite(row['station_m']),points[-1][0]))[2]-finite(row['elevation_m']))>c['survey_tolerance_m']: fail('survey mismatch')
    clearances={}
    for u in rows(assets/'utility_corridor.csv'):
        lo,hi=finite(u['station_start_m']),min(finite(u['station_end_m']),points[-1][0])
        clip=[interp(points,lo)]+[p[1:] for p in points if lo<p[0]<hi]+[interp(points,hi)]
        clearance=min(segment_distance((finite(u['easting_m']),finite(u['northing_m'])),a,b) for a,b in zip(clip,clip[1:]))
        if clearance<max(c['utility_clearance_m'],finite(u['clearance_m']))+.001: fail('continuous utility clearance failed')
        clearances[u['utility_id']]=clearance
    # STEP must contain the alignment alone, native curve geometry equivalent to FCStd.
    step=Part.Shape(); step.read(str(candidate/'alignment.step'))
    if not step.Wires and len(step.Edges)==1 and not step.Faces and not step.Solids: step=Part.Wire(step.Edges)
    sp,sr=sample_shape(step)
    if abs(sp[-1][0]-points[-1][0])>.002: fail('STEP/FCStd length mismatch')
    if math.dist(sp[0][1:],points[0][1:])>.002: sp=[(sp[-1][0]-p[0],)+p[1:] for p in reversed(sp)]
    for s in [i/10 for i in range(int(points[-1][0]*10)+1)]:
        if math.dist(interp(points,s),interp(sp,s))>.002: fail('STEP/FCStd full curve mismatch')
    submitted=rows(candidate/'profile.csv'); expected=[i*10 for i in range(int((points[-1][0]+.001)//10)+1)]
    if len(submitted)!=len(expected): fail('profile sample count incorrect')
    profile=[]
    for row,s in zip(submitted,expected):
        if abs(finite(row['station_m'])-s)>1e-7: fail('profile stations are not exact10m')
        p=interp(points,min(s,points[-1][0])); q=tuple(finite(row[k]) for k in ['easting_m','northing_m','elevation_m'])
        if math.dist(p[:2],q[:2])>.002 or abs(p[2]-q[2])>.002: fail('profile not derived from native curve and terrain')
        profile.append({'station_m':s,'easting_m':p[0],'northing_m':p[1],'elevation_m':p[2]})
    result={'status':'PASS','freecad_version':'.'.join(App.Version()[:3]),'length_m':points[-1][0],'minimum_radius_m':min(radii),'max_grade_percent':maxgrade,'max_surface_error_m':surferr,'control_residuals':residuals,'utility_clearances_m':clearances,'profile':profile,'endpoint':dict(zip(['easting_m','northing_m','elevation_m'],points[-1][1:]))}
    dest.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    App.closeDocument(doc.Name)
    return result

if __name__=='__main__':
    try:
        evaluate(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
    except Exception as e:
        print('FAIL:',str(e),file=sys.stderr); sys.exit(2)
