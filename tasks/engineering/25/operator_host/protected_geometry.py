"""Native geometric fallback: equivalent topology order is not a failure."""
import json
from pathlib import Path
import sys
import FreeCAD as App

def compare(before,after):
    docs=[]
    try:
        for path in (before,after):
            doc=App.openDocument(path);docs.append(doc)
            for obj in doc.Objects:obj.touch()
            doc.recompute()
        roles=[{o.role:o for o in d.Objects if 'role' in o.PropertiesList} for d in docs]
        if set(roles[0])!=set(roles[1]) or len(roles[0])!=6:raise ValueError('Protected role inventory differs')
        diagnostics={}
        for name,obj in roles[0].items():
            if name=='keepout_envelope':continue
            a,b=obj.Shape,roles[1][name].Shape
            if a.isNull() or b.isNull() or not a.isValid() or not b.isValid():raise ValueError('Invalid protected shape')
            boxes=[s.BoundBox for s in (a,b)]
            delta=max(abs(getattr(boxes[0],k)-getattr(boxes[1],k)) for k in ('XMin','YMin','ZMin','XMax','YMax','ZMax'))
            difference=a.cut(b).Volume+b.cut(a).Volume
            tolerance=max(1e-5,max(abs(a.Volume),abs(b.Volume))*1e-10)
            passed=delta<=1e-5 and difference<=tolerance
            diagnostics[name]=dict(passed=passed,bbox_max_delta_mm=delta,symmetric_difference_mm3=difference,volume_tolerance_mm3=tolerance)
        return dict(passed=all(x['passed'] for x in diagnostics.values()),roles=diagnostics,
            rule='World-coordinate native solids, symmetric volume difference <=max(1e-5mm3,1e-10 volume), bbox coordinates <=1e-5mm. Topology order/parameterization may differ.')
    finally:
        for doc in docs:App.closeDocument(doc.Name)

if __name__=='__main__':
    before,after,output=sys.argv[1:4]
    try:result=compare(before,after)
    except (ValueError,RuntimeError,OSError,AttributeError) as error:result=dict(passed=False,reason=str(error))
    Path(output).write_text(json.dumps(result,sort_keys=True,allow_nan=False)+'\n')
    raise SystemExit(0 if result['passed'] else 1)
