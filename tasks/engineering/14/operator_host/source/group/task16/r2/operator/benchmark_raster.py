#!/usr/bin/env python3
"""Bounded render comparison on already-produced native triangles, no CAD rebuild."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import time
import subprocess
import numpy as np


def load_obj(path):
    vertices=[];meshes=[];current=None;base=0
    colors=[(122,151,168),(145,161,170),(95,121,140),(132,147,166),(159,166,173),(105,133,151)]
    for line in path.read_text().splitlines():
        if line.startswith('g repair_stock_'):
            if current is not None:meshes.append((np.array(vertices[base:])*1000,np.array(current),colors[len(meshes)]))
            current=[];base=len(vertices)
        elif line.startswith('v '):vertices.append(list(map(float,line.split()[1:4])))
        elif current is not None and line.startswith('f '):
            current.append([int(value.split('/')[0])-1-base for value in line.split()[1:4]])
    if current is not None:meshes.append((np.array(vertices[base:])*1000,np.array(current),colors[len(meshes)]))
    if len(meshes)!=6:raise ValueError('six actual native meshes required')
    return meshes


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('obj','tools','out','drawing'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--samples',type=int,default=3,choices=[1,3])
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(args.tools))
    import raster
    import raster_tiled
    import raster_scanline
    from target_geometry import parameters,placement,App
    meshes=load_obj(args.obj);all_vertices=np.concatenate([mesh[0] for mesh in meshes])
    center=(all_vertices.min(0)+all_vertices.max(0))/2
    directions=([.75,-1,.7],) if args.samples==1 else ([0,0,1],[0,-1,0],[.75,-1,.7])
    report={'schema':'sf5-16r2-raster-benchmark/v3','full_task_goal':False,'cad_rebuilt':False,
        'actual_native_obj_sha256':hashlib.sha256(args.obj.read_bytes()).hexdigest(),
        'triangles_by_slot':[len(mesh[1]) for mesh in meshes],'samples':[],'media_samples':[]}
    def compare(old,new):
        finite=np.isfinite(old[1])&np.isfinite(new[1])
        return {'rgb_mismatched_pixels':int(np.count_nonzero(np.any(old[0]!=new[0],axis=2))),
            'owner_mismatched_pixels':int(np.count_nonzero(old[2]!=new[2])),
            'depth_finite_mismatched_pixels':int(np.count_nonzero(np.isfinite(old[1])!=np.isfinite(new[1]))),
            'maximum_finite_depth_difference_mm':float(np.max(abs(old[1][finite]-new[1][finite]))) if finite.any() else 0}
    def equal(row):
        return (row['rgb_mismatched_pixels']==row['owner_mismatched_pixels']==row['depth_finite_mismatched_pixels']==0
            and row['maximum_finite_depth_difference_mm']==0)
    for index,direction in enumerate(directions):
        direction=np.array(direction,float);direction/=np.linalg.norm(direction)
        cam=raster.camera(center+direction*max(float(np.ptp(all_vertices,axis=0).max()),350)*1.45,center)
        start=time.monotonic();old=raster.render(meshes,cam,include_object_ids=True);old_time=time.monotonic()-start
        for algorithm in (raster_tiled,raster_scanline):
            start=time.monotonic();new=algorithm.render(meshes,cam,include_object_ids=True);new_time=time.monotonic()-start
            result={'sample':index,'algorithm':algorithm.__name__,'original_seconds':old_time,'optimized_seconds':new_time,
                **compare(old,new)}
            report['samples'].append(result);print(json.dumps(result),flush=True)
        (args.out/'benchmark.json').write_text(json.dumps(report,indent=2)+'\n')
    feasible=[algorithm for algorithm in (raster_tiled,raster_scanline)
              if all(equal(row) for row in report['samples'] if row['algorithm']==algorithm.__name__)]
    if not feasible:raise ValueError('neither candidate preserves the three canonical views')
    chosen=min(feasible,key=lambda algorithm:sum(row['optimized_seconds'] for row in report['samples'] if row['algorithm']==algorithm.__name__))
    report['chosen_algorithm']=chosen.__name__
    drawing=json.loads(args.drawing.read_text());dimensions={row['id']:row['value_mm'] for row in drawing['dimensions']}
    def curve(index,kind):
        slot=drawing['slots'][index];p=parameters(drawing,dimensions,slot);pose=placement(drawing,slot)
        l,w,h=p['length_mm'],p['width_mm'],p['height_mm']
        if kind=='pocket':points=[(10+x,10+.66*w,h+.5) for x in np.linspace(.3*l,.7*l,24)]
        elif kind=='channel':points=[(10+x,10+.64*w,h+.5) for x in np.linspace(.12*l,.88*l,30)]
        else:points=[(10+x,10+8,h+.5) for x in np.linspace(.2*l,.8*l,24)]
        return np.array([[value.x,value.y,value.z] for value in (pose.multVec(App.Vector(*point)) for point in points)])
    curves=[curve(0,'pocket'),curve(4,'channel'),curve(3,'distractor')]
    cube=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
    tris=np.array([(0,1,2),(0,2,3),(4,6,5),(4,7,6),(0,4,5),(0,5,1),(1,5,6),(1,6,2),(2,6,7),(2,7,3),(3,7,4),(3,4,0)])
    for frame in (0,163,359,360,481,899):
        angle=frame/95;orbit=math.pi*frame/899
        eye=center+np.array([480*math.sin(orbit),690*math.cos(orbit),390+45*math.sin(angle/4)])
        cam=raster.camera(eye,center+np.array([20*math.sin(angle/5),0,8*math.cos(angle/4)]),focal=485)
        occluder=cube*np.array([17,8,110])+center+.35*(eye-center)+np.array([190*math.sin(frame/51),0,0])
        scene=meshes+[(occluder,tris,(70,89,91))]
        start=time.monotonic();old=raster.render(scene,cam,include_object_ids=True);original_time=time.monotonic()-start
        start=time.monotonic();new=chosen.render(scene,cam,include_object_ids=True);optimized_time=time.monotonic()-start
        result={'source_frame':frame,'original_seconds':original_time,'optimized_seconds':optimized_time,**compare(old,new)}
        bead_start=time.monotonic();masks_pair=[]
        for pixels,depth,_ in (old,new):
            masks=[raster.bead(pixels,depth,curves[0],cam,(245,190+int(25*math.sin(frame/9)),87),3.0),
                   raster.bead(pixels,depth,curves[1],cam,(244,197+int(22*math.cos(frame/11)),95),3.0)]
            distractor=raster.bead(pixels,depth,curves[2],cam,(238,207,110),2.7)
            masks[0] &= ~masks[1] & ~distractor;masks[1] &= ~distractor;masks_pair.append(masks)
        result['bead_and_mask_seconds_per_version']=(time.monotonic()-bead_start)/2
        result['bead_rgb_mismatched_pixels']=int(np.count_nonzero(np.any(old[0]!=new[0],axis=2)))
        result['target_mask_mismatched_pixels']=[int(np.count_nonzero(a!=b)) for a,b in zip(*masks_pair)]
        selected=masks_pair[1][0 if frame<360 else 1]
        result['selected_visible_pixels']=int(selected.sum())
        result['occluder_pixels']=int(np.count_nonzero(new[2]==6))
        unoccluded=raster.bead(np.zeros_like(new[0]),np.full(new[1].shape,np.inf),curves[0 if frame<360 else 1],cam,radius_px=3.0)
        result['active_foreground_occluded_target_pixels']=int(np.count_nonzero(unoccluded & ~selected & (new[2]==6)))
        masked=new[0].copy();masked[selected]=0
        for label,pixels in (('source',new[0]),('masked',masked)):
            path=args.out/(f'probe_{frame}_{label}.mkv')
            command=['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','rgb24','-s','640x360','-r','30','-i','pipe:0',
                     '-an','-frames:v','1','-c:v','ffv1','-level','3','-pix_fmt','bgr0','-threads','1',str(path)]
            start=time.monotonic();encoded=subprocess.run(command,input=pixels.tobytes(),capture_output=True,timeout=5)
            if encoded.returncode:raise ValueError('sample FFV1 encode failed: '+encoded.stderr.decode()[-1000:])
            result[label+'_encoded_bytes']=path.stat().st_size;result[label+'_encoding_seconds']=time.monotonic()-start
        report['media_samples'].append(result);print(json.dumps(result),flush=True)
        (args.out/'benchmark.json').write_text(json.dumps(report,indent=2)+'\n')
    report['passed']=all(equal(row) for row in report['samples'] if row['algorithm']==chosen.__name__) and all(
        equal(row) and row['bead_rgb_mismatched_pixels']==0 and row['target_mask_mismatched_pixels']==[0,0] for row in report['media_samples'])
    report['sample_extrapolation_not_full_media_proof']={
        '900_render_plus_bead_seconds':900*max(row['optimized_seconds']+row['bead_and_mask_seconds_per_version'] for row in report['media_samples']),
        '2160_encoded_frame_bytes_with_single_frame_container_overhead':900*max(row['source_encoded_bytes'] for row in report['media_samples'])+1260*max(row['masked_encoded_bytes'] for row in report['media_samples']),
        'packed_truth_bytes':2*900*360*80,'final_unpacked_mask_temporary_bytes':900*360*640,
        'final_packed_selection_bytes':900*360*80,'source_rgb_frame_bytes':640*360*3,
        'note':'Samples do not bound every frame. Actual full900 quality, output limit and memory enforcement remain required.'}
    memory_peak=Path('/sys/fs/cgroup/memory.peak')
    if memory_peak.exists():report['observed_cgroup_memory_peak_bytes']=int(memory_peak.read_text())
    (args.out/'benchmark.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'passed':report['passed'],'full_task_goal':False}),flush=True)


if __name__=='__main__':main()
