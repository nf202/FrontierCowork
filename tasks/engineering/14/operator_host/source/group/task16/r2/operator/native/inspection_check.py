"""Verify every decoded candidate frame, mask and timestamp against source truth."""
import hashlib
from fractions import Fraction
import math
import json
from pathlib import Path
import subprocess
import stat
import zipfile
import numpy as np


def probe(path):
    result=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries',
        'stream=codec_name,width,height,avg_frame_rate:frame=best_effort_timestamp_time,width,height','-of','json',str(path)],capture_output=True,text=True,timeout=120)
    if result.returncode:raise ValueError('media probe failed')
    data=json.loads(result.stdout)
    if len(data.get('streams',[]))!=1:raise ValueError('one video stream required')
    return data['streams'][0],data.get('frames',[])


def decoder(path):
    return subprocess.Popen(['ffmpeg','-v','error','-nostdin','-i',str(path),'-f','rawvideo','-pix_fmt','rgb24','-threads','1','pipe:1'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)




def mask_archive_limit(frames):
    if type(frames) is not int or not 1<=frames<=900:raise ValueError('bounded mask frame count required')
    # One one-byte NPY array, <=1024 header bytes, zlib's conservative
    # compressBound allowance, and maximal ordinary ZIP comments/extra fields.
    raw=frames*360*640+1024
    deflated=raw+(raw>>12)+(raw>>14)+(raw>>25)+13
    zip_overhead=4*65535+512
    return deflated+zip_overhead


def masks(path,frames):
    if path.is_symlink() or not path.is_file() or path.stat().st_size>mask_archive_limit(frames):raise ValueError('unsafe mask archive')
    with zipfile.ZipFile(path) as archive:
        if archive.namelist()!=['masks.npy']:raise ValueError('mask archive member contract')
        info=archive.getinfo('masks.npy')
        if (info.flag_bits&1 or info.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED)
                or stat.S_IFMT(info.external_attr>>16) not in (0,stat.S_IFREG)):
            raise ValueError('unsupported mask archive encoding/member type')
        if info.file_size>frames*360*640+1024:raise ValueError('mask decompression bounds')
        with archive.open('masks.npy') as file:
            version=np.lib.format.read_magic(file)
            if version==(1,0):shape,fortran,dtype=np.lib.format.read_array_header_1_0(file,max_header_size=1024)
            elif version==(2,0):shape,fortran,dtype=np.lib.format.read_array_header_2_0(file,max_header_size=1024)
            else:raise ValueError('unsupported NPY header')
            header_bytes=file.tell()
            if shape!=(frames,360,640) or dtype not in (np.dtype('uint8'),np.dtype('bool')):raise ValueError('mask shape/type contract')
            if header_bytes>1024 or info.file_size!=header_bytes+frames*360*640:
                raise ValueError('mask payload size differs from exact declared array')
    with np.load(path,allow_pickle=False) as data:result=data['masks']
    if result.dtype!=np.dtype('bool') and np.any(result>1):raise ValueError('mask must be binary')
    return result


def verify_inspection(public,submission,reference,phase,event,out):
    frames=360 if phase=='checkpoint' else 900
    video=submission/'r0/inspection.mkv' if phase=='checkpoint' else submission/'inspection.mkv'
    maskfile=submission/'r0/masks.npz' if phase=='checkpoint' else submission/'masks.npz'
    if video.is_symlink() or not video.is_file():raise ValueError('candidate inspection missing or symlink')
    source=public/'inputs/inspection_source.mkv'
    source_stream,source_frames=probe(source);candidate_stream,candidate_frames=probe(video)
    if len(source_frames)!=900 or len(candidate_frames)!=frames:raise ValueError('time-preserving frame count')
    if source_stream.get('codec_name')!='ffv1' or (source_stream.get('width'),source_stream.get('height'))!=(640,360):raise ValueError('source codec/resolution differs from authenticated inspection contract')
    if candidate_stream.get('codec_name')!='ffv1' or (candidate_stream.get('width'),candidate_stream.get('height'))!=(640,360):raise ValueError('lossless inspection codec/resolution')
    if Fraction(source_stream.get('avg_frame_rate','0/1'))!=30 or Fraction(candidate_stream.get('avg_frame_rate','0/1'))!=30:raise ValueError('actual source/candidate frame rate must be 30 fps')
    all_source_pts=[float(frame['best_effort_timestamp_time']) for frame in source_frames]
    if any(not math.isfinite(value) or abs(value-round(index/30*1000)/1000)>1e-6 for index,value in enumerate(all_source_pts)):
        raise ValueError('source PTS must be the 900-frame 30 fps millisecond Matroska timeline')
    source_pts=all_source_pts[:frames]
    candidate_pts=[float(frame['best_effort_timestamp_time']) for frame in candidate_frames]
    if any(not math.isfinite(b) or abs(a-b)>1e-6 for a,b in zip(source_pts,candidate_pts)):raise ValueError('frame timestamps changed')
    submitted=masks(maskfile,frames)
    with np.load(reference,allow_pickle=False) as data:
        truth0=data['target0_packed'];truth1=data['target1_packed']
    if truth0.shape!=(900,360,80) or truth1.shape!=truth0.shape:raise ValueError('private mask reference malformed')
    if phase=='final' and (event.get('frame_start')!=360 or event.get('inspection_target_id')!='P2_saddle_lip'):raise ValueError('unexpected operator event binding')
    src=decoder(source);cand=decoder(video);issues=[];metrics=[];prefix_hashes=[]
    size=640*360*3
    try:
        for frame in range(frames):
            original=src.stdout.read(size);actual=cand.stdout.read(size)
            if len(original)!=size or len(actual)!=size:raise ValueError('short media decode')
            original=np.frombuffer(original,dtype=np.uint8).reshape(360,640,3)
            actual=np.frombuffer(actual,dtype=np.uint8).reshape(360,640,3)
            expected=np.unpackbits(truth0[frame] if frame<360 else truth1[frame],axis=1).astype(bool)
            selected=submitted[frame].astype(bool)
            tp=int(np.count_nonzero(selected & expected));ntruth=int(expected.sum());nselected=int(selected.sum())
            recall=tp/ntruth if ntruth else 1.;precision=tp/nselected if nselected else (1. if not ntruth else 0.)
            background=int(np.count_nonzero(np.any(actual!=original,axis=2)&~expected))
            black=bool(np.all(actual[selected]==0))
            if (ntruth==0 and nselected) or recall<.97 or precision<.96 or background>2 or not black:
                if len(issues)<30:issues.append(f'inspection frame {frame}: target/background/black mask mismatch')
            if not np.array_equal(actual[~selected],original[~selected]):
                if len(issues)<30:issues.append(f'inspection frame {frame}: edited pixels outside submitted mask')
            if frame<360:prefix_hashes.append(hashlib.sha256(actual.tobytes()+selected.tobytes()).hexdigest())
            metrics.append({'frame':frame,'target_pixels':ntruth,'selected_pixels':nselected,'recall':recall,'precision':precision,'changed_background_pixels':background})
    finally:
        for process in (src,cand):
            process.stdout.close();process.terminate();process.wait(timeout=30)
    if phase=='final':
        baseline_masks=masks(submission/'r0/masks.npz',360)
        if not np.array_equal(submitted[:360],baseline_masks):issues.append('protected mask prefix changed')
        base=decoder(submission/'r0/inspection.mkv')
        try:
            for frame in range(360):
                raw=base.stdout.read(size)
                if len(raw)!=size or hashlib.sha256(raw+baseline_masks[frame].astype(bool).tobytes()).hexdigest()!=prefix_hashes[frame]:
                    issues.append('protected decoded media prefix changed');break
        finally:base.stdout.close();base.terminate();base.wait(timeout=30)
    (out/'inspection_frames.json').write_text(json.dumps(metrics)+'\n')
    return {'passed':not issues,'issues':issues,'frames_decoded':frames,'source_frames':900,'pts_preserved':True,
            'per_frame_evidence':'inspection_frames.json','prefix_frame_hashes':prefix_hashes,
            'private_reference_sha256':hashlib.sha256(reference.read_bytes()).hexdigest()}
