"""Versioned private-C author generation; original scene and public helper preserved."""
import hashlib
import argparse
import json
import math
import shutil
import struct
from pathlib import Path
import subprocess
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).parent/'native'))
from target_geometry import load,expected_shape,placement,parameters,App


def encoder(path,frames):
    path.parent.mkdir(parents=True,exist_ok=True)
    return subprocess.Popen(['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','rgb24','-s','640x360','-r','30','-i','pipe:0',
        '-an','-frames:v',str(frames),'-c:v','ffv1','-level','3','-pix_fmt','bgr0','-threads','1',str(path)],stdin=subprocess.PIPE)


def generate(public,reference,witness,source_path=None):
    sys.path.insert(0,str(public/'tools'))
    from raster import camera,bead
    from raster_native import render,library
    if __import__("os").environ.get("T16_RASTER_LIBRARY"):
        raise ValueError("author generation requires its own pinned-source native compile")
    compiled=Path(library()._name)
    elf=compiled.read_bytes()
    if elf[:6]!=b"\x7fELF\x02\x01" or struct.unpack("<H",elf[18:20])[0]!=183:
        raise ValueError("author raster must be native ELF64 little-endian AArch64")
    compiler=next((shutil.which(name) for name in ("cc","gcc","clang") if shutil.which(name)),None)
    compiler_path=Path(compiler).resolve()
    compiler_version=subprocess.run([str(compiler_path),"--version"],capture_output=True,text=True,timeout=5)
    if compiler_version.returncode:raise ValueError("compiler provenance query failed")
    contract,dimensions=load(public);meshes=[]
    colors=[(122,151,168),(145,161,170),(95,121,140),(132,147,166),(159,166,173),(105,133,151)]
    for i,slot in enumerate(contract['slots']):
        shape=expected_shape(contract,dimensions,slot);shape.Placement=placement(contract,slot)
        vertices,triangles=shape.tessellate(1.2)
        meshes.append((np.array([[p.x,p.y,p.z] for p in vertices]),np.array(triangles),colors[i]))
    all_vertices=np.concatenate([mesh[0] for mesh in meshes]);center=(all_vertices.min(0)+all_vertices.max(0))/2
    def world_curve(index,kind):
        slot=contract['slots'][index];p=parameters(contract,dimensions,slot);pose=placement(contract,slot)
        l,w,h=p['length_mm'],p['width_mm'],p['height_mm']
        if kind=='pocket':xy=[(10+x,10+.66*w,h+.5) for x in np.linspace(.3*l,.7*l,24)]
        elif kind=='channel':xy=[(10+x,10+.64*w,h+.5) for x in np.linspace(.12*l,.88*l,30)]
        else:xy=[(10+x,10+8,h+.5) for x in np.linspace(.2*l,.8*l,24)]
        return np.array([[v.x,v.y,v.z] for v in [pose.multVec(App.Vector(*p)) for p in xy]])
    curves=[world_curve(0,'pocket'),world_curve(4,'channel'),world_curve(3,'distractor')]
    packed=np.zeros((2,900,360,80),dtype=np.uint8)
    reference.mkdir(parents=True,exist_ok=True);witness.mkdir(parents=True,exist_ok=True)
    source_path=source_path or public/'inputs/inspection_source.mkv'
    output0=encoder(source_path,900);output1=encoder(witness/'inspection.mkv',900);prefix=encoder(witness/'r0/inspection.mkv',360)
    cube=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
    tris=np.array([(0,1,2),(0,2,3),(4,6,5),(4,7,6),(0,4,5),(0,5,1),(1,5,6),(1,6,2),(2,6,7),(2,7,3),(3,7,4),(3,4,0)])
    visible_counts=[[],[]];occluder_counts=[[],[]]
    try:
        for frame in range(900):
            angle=frame/95
            orbit=math.pi*frame/899
            eye=center+np.array([480*math.sin(orbit),690*math.cos(orbit),390+45*math.sin(angle/4)])
            cam=camera(eye,center+np.array([20*math.sin(angle/5),0,8*math.cos(angle/4)]),focal=485)
            occluder=cube*np.array([17,8,110])+center+.35*(eye-center)+np.array([190*math.sin(frame/51),0,0])
            pixels,depth,owners=render(meshes+[(occluder,tris,(70,89,91))],cam,include_object_ids=True)
            # Spatial steel highlights vary with scene time, not text or labels.
            masks=[]
            color0=(245,190+int(25*math.sin(frame/9)),87)
            color1=(244,197+int(22*math.cos(frame/11)),95)
            masks.append(bead(pixels,depth,curves[0],cam,color0,3.0))
            masks.append(bead(pixels,depth,curves[1],cam,color1,3.0))
            distractor=bead(pixels,depth,curves[2],cam,(238,207,110),2.7)
            masks[0] &= ~masks[1] & ~distractor
            masks[1] &= ~distractor
            for index,mask in enumerate(masks):
                packed[index,frame]=np.packbits(mask,axis=1)
                visible_counts[index].append(int(mask.sum()))
                unoccluded=bead(np.zeros_like(pixels),np.full(depth.shape,np.inf),curves[index],cam,radius_px=3.0)
                occluder_counts[index].append(int(np.count_nonzero(unoccluded & ~mask & (owners==len(meshes)))))
            output0.stdin.write(pixels.tobytes())
            selected=masks[0 if frame<360 else 1]
            masked=pixels.copy();masked[selected]=0
            output1.stdin.write(masked.tobytes())
            if frame<360:prefix.stdin.write(masked.tobytes())
            if frame%90==0:print(json.dumps({'inspection_frame':frame,'visible_pixels':[int(m.sum()) for m in masks]}),flush=True)
    finally:
        for process in (output0,output1,prefix):
            process.stdin.close()
        statuses=[process.wait(timeout=120) for process in (output0,output1,prefix)]
    if any(statuses):raise RuntimeError('FFmpeg encoding failed')
    (reference/'raster_author_kernel.so').write_bytes(elf)
    np.savez_compressed(reference/'inspection_truth.npz',target0_packed=packed[0],target1_packed=packed[1])
    final_packed=packed[1].copy();final_packed[:360]=packed[0,:360]
    np.savez_compressed(witness/'masks.npz',masks=np.unpackbits(final_packed,axis=2))
    np.savez_compressed(witness/'r0/masks.npz',masks=np.unpackbits(packed[0,:360],axis=2))
    metadata={'schema':'sf5-16r2-inspection-author-reference/v1','source_sha256':hashlib.sha256(source_path.read_bytes()).hexdigest(),
        'reference_sha256':hashlib.sha256((reference/'inspection_truth.npz').read_bytes()).hexdigest(),
        'frames':900,'fps':[30,1],'resolution':[640,360],'geometry':'all six native authored target solids with survey-derived poses',
        'moving_camera':True,'perspective_projection':True,'moving_depth_occluder':True,'non_target_luminous_weld':True,
        'visible_pixel_counts':visible_counts,'actual_foreground_occluded_target_pixel_counts':occluder_counts,
        'new_synthetic_media':True,'upstream_video_copied':False}
    operator=Path(__file__).resolve().parent
    metadata['provenance_hashes']={name:hashlib.sha256((operator/name).read_bytes()).hexdigest() for name in
         ('make_inspection.py','make_inspection_c.py','raster_native.py','raster_kernel.c','author_construction.py','native/target_geometry.py')}
    metadata['provenance_hashes'].update({'public/'+name:hashlib.sha256((public/name).read_bytes()).hexdigest() for name in
         ('inputs/drawing_contract.json','inputs/inspection_rig.json','inputs/survey_context.obj','tools/raster.py')})
    metadata['private_renderer']={'schema':'sf5-16r2-private-author-c-raster/v1',
        'compiler_path':str(compiler_path),'compiler_sha256':hashlib.sha256(compiler_path.read_bytes()).hexdigest(),
        'compiler_version':compiler_version.stdout.strip(),'compiler_flags':['-O3','-shared','-fPIC','-fno-fast-math','-ffp-contract=off'],
        'elf_sha256':hashlib.sha256(elf).hexdigest(),'elf_bytes':len(elf),'elf_machine':183,
        'retained_private_elf':'raster_author_kernel.so','public_or_grader_uses_compiler':False,
        'geometry_mesh_source':'direct full-precision native expected_shape(...).tessellate(1.2), not serialized OBJ'}
    metadata['native_image_id']='sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8'
    active0=np.array(visible_counts[0][:360]);active1=np.array(visible_counts[1][360:])
    metadata['source_quality']={'visible_prefix_frames':int(np.count_nonzero(active0)),
         'visible_suffix_frames':int(np.count_nonzero(active1)),
         'prefix_target_pixel_sum':int(active0.sum()),'suffix_target_pixel_sum':int(active1.sum()),
         'foreground_occlusion_frames_by_target':[sum(value>0 for value in series) for series in occluder_counts],
         'active_foreground_occlusion_frames_by_target':[sum(value>0 for value in occluder_counts[0][:360]),sum(value>0 for value in occluder_counts[1][360:])],
         'distinct_target_masks':[len({hashlib.sha256(mask.tobytes()).digest() for mask in target}) for target in packed]}
    metadata['source_quality']['passed']=(np.count_nonzero(active0)>=100 and np.count_nonzero(active1)>=200
         and active0.sum()>=15000 and active1.sum()>=30000
         and all(count>=10 for count in metadata['source_quality']['foreground_occlusion_frames_by_target'])
         and all(count>=10 for count in metadata['source_quality']['active_foreground_occlusion_frames_by_target'])
         and all(count>=200 for count in metadata['source_quality']['distinct_target_masks']))
    (reference/'inspection_reference.json').write_text(json.dumps(metadata,indent=2)+'\n')
    if not metadata['source_quality']['passed']:raise ValueError('authored source lacks required visible/occluded moving geometry; inspect reference quality report')
    return metadata


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('public','reference','witness'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--source-video',type=Path)
    args=parser.parse_args()
    report=generate(args.public,args.reference,args.witness,args.source_video)
    print(json.dumps({'source_quality':report['source_quality'],'frames':report['frames'],'new_synthetic_media':True}),flush=True)
