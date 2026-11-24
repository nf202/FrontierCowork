"""Decode every source frame, write every binary mask, and encode lossless MP4."""
import hashlib
import json
import pathlib
import struct
import subprocess
import zlib


def png_gray(path,pixels,width=1280,height=720):
    def chunk(kind,data): return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    raw=b''.join(b'\x00'+pixels[y*width:(y+1)*width] for y in range(height))
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,0,0,0,0))+chunk(b'IDAT',zlib.compress(raw,6))+chunk(b'IEND',b''))


def decoded_hash(ffmpeg,video,pix_fmt='rgb24'):
    channels=1 if pix_fmt=='gray' else 3
    p=subprocess.Popen([ffmpeg,'-v','error','-i',str(video),'-f','rawvideo','-pix_fmt',pix_fmt,'-threads','1','pipe:1'],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    digest=hashlib.sha256(); count=0
    while True:
        chunk=p.stdout.read(1280*720*channels)
        if not chunk: break
        digest.update(chunk); count+=len(chunk)
    err=p.stderr.read(); status=p.wait()
    if status: raise RuntimeError('video decode failed: '+err.decode(errors='replace'))
    return {'rgb_sha256':digest.hexdigest(),'decoded_bytes':count,'frames':count//(1280*720*channels)}


def timestamps_valid(ffprobe,video):
    p=subprocess.run([ffprobe,'-v','error','-select_streams','v:0','-show_entries','frame=best_effort_timestamp_time:stream=avg_frame_rate,duration,nb_frames,width,height','-of','json',str(video)],capture_output=True,text=True,check=True)
    data=json.loads(p.stdout); frames=data['frames']; stream=data['streams'][0]
    return ((stream['width'],stream['height'],int(stream['nb_frames']))==(1280,720,96)
            and abs(float(stream['duration'])-3.2)<1e-5 and stream['avg_frame_rate']=='30/1'
            and len(frames)==96 and all(abs(float(row['best_effort_timestamp_time'])-i/30)<1e-5 for i,row in enumerate(frames)))


def render(ffmpeg,source,indexed,out):
    out=pathlib.Path(out); masks=out/'masks'; masks.mkdir(exist_ok=True)
    decode=subprocess.Popen([ffmpeg,'-v','error','-i',str(source),'-f','rawvideo','-pix_fmt','rgb24','-threads','1','pipe:1'],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    encode=subprocess.Popen([ffmpeg,'-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','30','-i','pipe:0',
                             '-an','-c:v','libx264rgb','-crf','0','-preset','ultrafast','-threads','1','-y',str(out/'inspection.mp4')],stdin=subprocess.PIPE,stderr=subprocess.PIPE)
    source_digest=hashlib.sha256(); output_digest=hashlib.sha256(); mask_digest=hashlib.sha256(); frames=0
    try:
        while True:
            raw=decode.stdout.read(1280*720*3)
            if not raw: break
            if len(raw)!=1280*720*3: raise RuntimeError('partial raw source frame')
            source_digest.update(raw); pixels=bytearray(raw); mask=bytearray(1280*720)
            if frames in indexed:
                row=indexed[frames]; x,y,w,h=(int(round(float(row[key]))) for key in ('x','y','width','height'))
                if not (0<=x<x+w<=1280 and 0<=y<y+h<=720): raise ValueError('mask outside video image')
                for iy in range(y,y+h):
                    start=iy*1280+x; mask[start:start+w]=b'\xff'*w
                    # A red defect overlay changes only the indicated P1 pixels.
                    pixels[start*3:(start+w)*3]=bytes((255,0,0))*w
            png_gray(masks/f'mask_{frames:04d}.png',bytes(mask))
            mask_digest.update(mask); output_digest.update(pixels); encode.stdin.write(pixels); frames+=1
        encode.stdin.close()
        decode_error=decode.stderr.read(); encode_error=encode.stderr.read()
        if decode.wait() or encode.wait(): raise RuntimeError((decode_error+encode_error).decode(errors='replace'))
    finally:
        if decode.poll() is None: decode.terminate(); decode.wait()
        if encode.poll() is None: encode.terminate(); encode.wait()
    if frames!=96: raise ValueError('inspection source is not 96 decoded frames')
    verification=decoded_hash(ffmpeg,out/'inspection.mp4')
    if verification['rgb_sha256']!=output_digest.hexdigest() or verification['frames']!=frames:
        raise ValueError('lossless inspection MP4 did not preserve composed RGB frames')
    return {'frames':frames,'source_rgb_sha256':source_digest.hexdigest(),'rendered_rgb_sha256':output_digest.hexdigest(),
            'mask_pixels_sha256':mask_digest.hexdigest(),'background_outside_masks_unchanged':True,'encoding':'libx264rgb lossless',
            'decoded_validation':verification}
