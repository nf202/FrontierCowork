#!/usr/bin/env python3
"""Render canonical views and combined context from actual submitted native CAD."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
for location in ('/usr/lib/freecad-python3/lib','/usr/lib/freecad/lib','/opt/freecad/lib'):
    if Path(location).exists():sys.path.insert(0,location)
import FreeCAD as App
from cad_guard import validate
from raster import camera,render,write_png


def meshes_from_submission(public,submission):
    contract=json.loads((public/'inputs/drawing_contract.json').read_text());meshes=[]
    colors=[(122,151,168),(145,161,170),(95,121,140),(132,147,166),(159,166,173),(105,133,151)]
    for i,slot in enumerate(contract['slots']):
        file=submission/slot['candidate_directory']/'part.FCStd'
        validate(file);doc=App.openDocument(str(file));doc.recompute()
        obj=doc.getObject('FinishedPart')
        if obj is None or not hasattr(obj,'Shape'):raise ValueError('FinishedPart missing')
        vertices,triangles=obj.Shape.tessellate(.8)
        meshes.append((np.array([[p.x,p.y,p.z] for p in vertices]),np.array(triangles),colors[i]))
        App.closeDocument(doc.Name)
    return meshes


def write_combined(public,out,meshes):
    source=(public/'inputs/survey_context.obj').read_text()
    count=sum(line.startswith('v ') for line in source.splitlines())
    with (out/'assembly.obj').open('w') as handle:
        handle.write(source)
        for index,(vertices,triangles,_) in enumerate(meshes):
            handle.write(f'\ng repair_stock_{index}\n')
            for vertex in vertices:
                handle.write('v '+' '.join(f'{float(v)/1000:.9f}' for v in vertex)+'\n')
            for triangle in triangles:
                handle.write('f '+' '.join(str(int(v)+count+1) for v in triangle)+'\n')
            count+=len(vertices)


def canonical_views(out,meshes):
    vertices=np.concatenate([mesh[0] for mesh in meshes]);center=(vertices.min(0)+vertices.max(0))/2
    span=max(float(np.ptp(vertices,axis=0).max()),350)
    for name,direction in [('plan',[0,0,1]),('elevation',[0,-1,0]),('axon',[.75,-1,.7])]:
        direction=np.array(direction,float);direction/=np.linalg.norm(direction)
        cam=camera(center+direction*span*1.45,center)
        pixels,_=render(meshes,cam)
        write_png(out/'views'/(name+'.png'),pixels)


def generate(public,submission,out):
    out.mkdir(parents=True,exist_ok=True)
    meshes=meshes_from_submission(public,submission)
    write_combined(public,out,meshes);canonical_views(out,meshes)
    return {'assembly_obj_sha256':hashlib.sha256((out/'assembly.obj').read_bytes()).hexdigest(),
            'view_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((out/'views').glob('*.png'))}}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('public','submission','out'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();print(json.dumps(generate(args.public,args.submission,args.out)))
