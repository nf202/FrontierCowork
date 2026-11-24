#!/usr/bin/env python3
"""Candidate-first scalar C probe: exact actual triangles, explicitly partial proofs."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import time
import zlib
import numpy as np
from benchmark_raster import load_obj


def cpu():
    path=Path('/sys/fs/cgroup/cpu.stat')
    return dict(line.split() for line in path.read_text().splitlines()) if path.exists() else {}


def png(path):
    raw=path.read_bytes();offset=8;data=b''
    while offset<len(raw):
        size=struct.unpack('>I',raw[offset:offset+4])[0];name=raw[offset+4:offset+8];chunk=raw[offset+8:offset+8+size];offset+=12+size
        if name==b'IHDR':width,height,bits,color,compression,filtering,interlace=struct.unpack('>IIBBBBB',chunk)
        elif name==b'IDAT':data+=chunk
    if (bits,color,compression,filtering,interlace)!=(8,2,0,0,0):raise ValueError('expected exact native helper PNG')
    rows=np.frombuffer(zlib.decompress(data),dtype=np.uint8).reshape(height,width*3+1)
    if np.any(rows[:,0]):raise ValueError('expected unfiltered native helper PNG')
    return rows[:,1:].reshape(height,width,3)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('obj','tools','out','drawing','views'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--remaining-only',action='store_true')
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(args.tools))
    import raster
    import raster_native
    from target_geometry import parameters,placement,App
    start=time.monotonic();report={'schema':'sf5-16r2-c-raster-native-probe/v1','full_task_goal':False,
        'cad_rebuilt':False,'all_nine_baseline_comparisons_claimed':False,'views':[],'media_samples':[],'baseline_comparisons':[],
        'compiler_inventory':{name:shutil.which(name) for name in ('cc','gcc','clang')},'cpu_start':cpu()}
    report['compile_mounts']=[line for line in Path('/proc/mounts').read_text().splitlines() if line.split()[1] in ('/tmp','/compile')]
    def save():
        report['elapsed_seconds']=time.monotonic()-start;report['cpu_latest']=cpu()
        peak=Path('/sys/fs/cgroup/memory.peak')
        if peak.exists():report['observed_cgroup_memory_peak_bytes']=int(peak.read_text())
        (args.out/'benchmark.json').write_text(json.dumps(report,indent=2)+'\n')
    save()
    if not any(report['compiler_inventory'].values()):
        report['hold']='no existing compiler in pinned image';save();print(json.dumps({'hold':report['hold']}));return
    compiled=time.monotonic();library=raster_native.library();report['compile_seconds']=time.monotonic()-compiled
    binary=Path(library._name);elf=binary.read_bytes()
    report['compiled_library']={'path':str(binary),'bytes':len(elf),'sha256':hashlib.sha256(elf).hexdigest(),
        'elf_magic':elf[:4].hex(),'elf_class':elf[4],'byte_order':elf[5],
        'elf_machine':struct.unpack('<H',elf[18:20])[0],'loaded_by_ctypes':True}
    if elf[:4]!=b'\x7fELF' or elf[4:6]!=b'\x02\x01' or report['compiled_library']['elf_machine']!=183:
        raise ValueError('compiled library is not a little-endian64-bit AArch64 ELF')
    save()
    meshes=load_obj(args.obj);vertices=np.concatenate([mesh[0] for mesh in meshes]);center=(vertices.min(0)+vertices.max(0))/2
    report['actual_native_obj_sha256']=hashlib.sha256(args.obj.read_bytes()).hexdigest()
    report['triangles_by_slot']=[len(mesh[1]) for mesh in meshes]
    cached={}
    for name,direction in [('plan',[0,0,1]),('elevation',[0,-1,0]),('axon',[.75,-1,.7])]:
        direction=np.array(direction,float);direction/=np.linalg.norm(direction)
        cam=raster.camera(center+direction*max(float(np.ptp(vertices,axis=0).max()),350)*1.45,center)
        tick=time.monotonic();image=raster_native.render(meshes,cam,include_object_ids=True);seconds=time.monotonic()-tick
        cached[name]=(meshes,cam,image)
        row={'name':name,'native_seconds':seconds,'prior_native_png_rgb_mismatched_pixels':int(np.count_nonzero(np.any(png(args.views/(name+'.png'))!=image[0],axis=2))),
             'prior_png_scope':'RGB only; prior native OBJ serializes coordinates to1e-6mm, not a depth identity proof'}
        report['views'].append(row);save();print(json.dumps(row),flush=True)
    drawing=json.loads(args.drawing.read_text());dimensions={row['id']:row['value_mm'] for row in drawing['dimensions']}
    def curve(index,kind):
        slot=drawing['slots'][index];p=parameters(drawing,dimensions,slot);pose=placement(drawing,slot)
        l,w,h=p['length_mm'],p['width_mm'],p['height_mm']
        if kind=='pocket':points=[(10+x,10+.66*w,h+.5) for x in np.linspace(.3*l,.7*l,24)]
        elif kind=='channel':points=[(10+x,10+.64*w,h+.5) for x in np.linspace(.12*l,.88*l,30)]
        else:points=[(10+x,10+8,h+.5) for x in np.linspace(.2*l,.8*l,24)]
        return np.array([[v.x,v.y,v.z] for v in (pose.multVec(App.Vector(*point)) for point in points)])
    curves=[curve(0,'pocket'),curve(4,'channel'),curve(3,'distractor')]
    cube=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
    tris=np.array([(0,1,2),(0,2,3),(4,6,5),(4,7,6),(0,4,5),(0,5,1),(1,5,6),(1,6,2),(2,6,7),(2,7,3),(3,7,4),(3,4,0)])
    def beads(image,cam,frame):
        pixels,depth,owners=image
        masks=[raster.bead(pixels,depth,curves[0],cam,(245,190+int(25*math.sin(frame/9)),87),3.0),
               raster.bead(pixels,depth,curves[1],cam,(244,197+int(22*math.cos(frame/11)),95),3.0)]
        distractor=raster.bead(pixels,depth,curves[2],cam,(238,207,110),2.7)
        masks[0] &= ~masks[1] & ~distractor;masks[1] &= ~distractor
        return masks
    for frame in (0,163,359,360,481,899):
        angle=frame/95;orbit=math.pi*frame/899
        eye=center+np.array([480*math.sin(orbit),690*math.cos(orbit),390+45*math.sin(angle/4)])
        cam=raster.camera(eye,center+np.array([20*math.sin(angle/5),0,8*math.cos(angle/4)]),focal=485)
        occluder=cube*np.array([17,8,110])+center+.35*(eye-center)+np.array([190*math.sin(frame/51),0,0])
        scene=meshes+[(occluder,tris,(70,89,91))]
        tick=time.monotonic();image=raster_native.render(scene,cam,include_object_ids=True);seconds=time.monotonic()-tick
        original_rgb=image[0].copy();tick=time.monotonic();masks=beads(image,cam,frame);bead_seconds=time.monotonic()-tick
        cached['frame'+str(frame)]=(scene,cam,(original_rgb,image[1],image[2]),image[0].copy(),masks)
        chosen=masks[0 if frame<360 else 1];masked=image[0].copy();masked[chosen]=0
        unoccluded=raster.bead(np.zeros_like(image[0]),np.full(image[1].shape,np.inf),curves[0 if frame<360 else 1],cam,radius_px=3.0)
        row={'source_frame':frame,'native_seconds':seconds,'bead_seconds':bead_seconds,'selected_visible_pixels':int(chosen.sum()),
            'active_foreground_occluded_target_pixels':int(np.count_nonzero(unoccluded & ~chosen & (image[2]==6)))}
        for label,pixels in [('source',image[0]),('masked',masked)]:
            path=args.out/(f'frame_{frame}_{label}.mkv')
            command=['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','rgb24','-s','640x360','-r','30','-i','pipe:0',
                '-an','-frames:v','1','-c:v','ffv1','-level','3','-pix_fmt','bgr0','-threads','1',str(path)]
            tick=time.monotonic();result=subprocess.run(command,input=pixels.tobytes(),capture_output=True,timeout=5)
            if result.returncode:raise ValueError('FFV1 sample failed: '+result.stderr.decode()[-1000:])
            row[label+'_encoding_seconds']=time.monotonic()-tick;row[label+'_encoded_bytes']=path.stat().st_size
        report['media_samples'].append(row);save();print(json.dumps(row),flush=True)
    report['sample_extrapolation_not_full_media_proof']={
        '900_native_plus_bead_seconds':900*max(row['native_seconds']+row['bead_seconds'] for row in report['media_samples']),
        '2160_encoded_frame_bytes_including_single_frame_overhead':900*max(row['source_encoded_bytes'] for row in report['media_samples'])+1260*max(row['masked_encoded_bytes'] for row in report['media_samples']),
        'known_mask_arrays_peak_bytes':2*900*360*80+900*360*80+900*360*640,
        'note':'Actual900 quality/output/memory remain unproven; sample bounds are estimates only.'};save()
    comparisons=('elevation','axon','frame0','frame163','frame359','frame481','frame899') if args.remaining_only else ('plan','frame360')
    for name in comparisons:
        scene,cam,new=cached[name][:3];tick=time.monotonic();old=raster.render(scene,cam,include_object_ids=True)
        row={'name':name,'original_seconds':time.monotonic()-tick,'rgb_exact':bool(np.array_equal(old[0],new[0])),
             'depth_exact':bool(np.array_equal(old[1],new[1])),'owners_exact':bool(np.array_equal(old[2],new[2]))}
        if name.startswith('frame'):
            masks=beads(old,cam,int(name.removeprefix('frame')));row['bead_rgb_exact']=bool(np.array_equal(old[0],cached[name][3]))
            row['target_masks_exact']=[bool(np.array_equal(a,b)) for a,b in zip(masks,cached[name][4])]
        report['baseline_comparisons'].append(row);save();print(json.dumps(row),flush=True)
    report['completed_declared_scope']=True;save()


if __name__=='__main__':main()
