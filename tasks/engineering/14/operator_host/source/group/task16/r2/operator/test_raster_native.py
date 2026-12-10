#!/usr/bin/env python3
"""Tiny host-only exact-equivalence stress tests; no native CAD or timing claim."""
import hashlib
import json
import os
from pathlib import Path
import sys
import numpy as np


def main():
    root=Path(__file__).resolve().parents[1]
    os.environ['T16_RASTER_LIBRARY']=str(root/'evidence/raster_kernel_host.dylib')
    sys.path.insert(0,str(root/'public/tools'))
    import raster
    import raster_native
    rng=np.random.default_rng(1604);results=[]
    for index in range(60):
        width,height=64,36
        cam=raster.camera([0,0,40],[0,0,0],width,height,40)
        vertices=rng.uniform(-15,15,(30,3));vertices[:,2]*=.3
        triangles=np.arange(30).reshape(-1,3)
        meshes=[(vertices,triangles,(122,151,168)),(vertices.copy(),triangles.copy(),(245,190,87))]
        if index>=40:
            # Exact duplicate/depth ties, tiny determinants, and viewport edges.
            points=np.array([[63.4,10.,20.],[64.2,10.,20.],[63.4,20.,20.],
                             [-.4,1.,20.],[.6,1.,20.],[.6,10.,20.],
                             [30.,20.,20.],[30.+10**(-(index-39)),20.,20.],[30.,25.,20.]])
            eye,basis,_,_,focal=cam
            local=np.column_stack([(points[:,0]-width/2)*points[:,2]/focal,
                                  (height/2-points[:,1])*points[:,2]/focal,points[:,2]])
            vertices=local@basis+eye
            meshes=[(vertices,np.arange(9).reshape(-1,3),(122,151,168)),
                    (vertices,np.arange(9).reshape(-1,3),(245,190,87))]
        old=raster.render(meshes,cam,include_object_ids=True)
        new=raster_native.render(meshes,cam,include_object_ids=True)
        masks=[]
        for pixels,depth,_ in (old,new):masks.append(raster.bead(pixels,depth,vertices[:3],cam))
        checks={'rgb':np.array_equal(old[0],new[0]),'depth':np.array_equal(old[1],new[1]),
                'owners':np.array_equal(old[2],new[2]),'bead_mask':np.array_equal(*masks)}
        results.append({'case':index,'checks':{name:bool(value) for name,value in checks.items()},'passed':all(checks.values())})
    report={'schema':'sf5-16r2-host-c-raster-equivalence/v1','host_only':True,'native_cad_tested':False,
            'actual_900_media_tested':False,'cases':results,'passed':all(row['passed'] for row in results),
            'source_sha256':{name:hashlib.sha256((root/'operator'/name).read_bytes()).hexdigest()
                             for name in ('raster_kernel.c','raster_native.py','test_raster_native.py')}}
    (root/'evidence/host_c_raster_equivalence.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'passed':report['passed'],'cases':len(results),'host_only':True,'native_cad_tested':False}))


if __name__=='__main__':main()
