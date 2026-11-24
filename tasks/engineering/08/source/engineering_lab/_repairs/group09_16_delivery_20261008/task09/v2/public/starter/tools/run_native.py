#!/usr/bin/env python3
"""Replay one submitted revision with native FreeCAD, ffprobe and ffmpeg."""
import argparse
import csv
import hashlib
import json
import math
import os
import pathlib
import shutil
import subprocess
import sys

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from inspection_video import render, decoded_hash, timestamps_valid
from cad_guard import validate
INPUTS=['workpiece.FCStd','workpiece.step','workpiece.obj','rough.ngc','finish.ngc','timeline.csv','masks.csv','collision_ledger.csv']


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def csvrows(path):
    with path.open(newline='') as f: return list(csv.DictReader(f))


def interpolation(rows,frame,key):
    if frame<=int(rows[0]['frame']): return float(rows[0][key])
    for a,b in zip(rows,rows[1:]):
        fa,fb=int(a['frame']),int(b['frame'])
        if fa<=frame<=fb: return float(a[key])+(frame-fa)/(fb-fa)*(float(b[key])-float(a[key]))
    return float(rows[-1][key])


def replay(revision,stage,out,bulletin=None):
    revision=pathlib.Path(revision).resolve(); out=pathlib.Path(out).resolve(); out.mkdir(parents=True,exist_ok=True)
    issues=[]
    for name in INPUTS:
        p=revision/name
        if not p.is_file() or p.is_symlink(): issues.append('missing or symlinked revision input: '+name)
    result={'schema':'sf5-09-native-replay/v1','stage':stage,'native':False,'passed':False,'issues':issues}
    if issues:
        (out/'result.json').write_text(json.dumps(result,indent=2)+'\n'); return result
    validate(revision/'workpiece.FCStd')
    depth=5.0; interval=(0,84)
    if stage=='r1':
        if bulletin is None: raise ValueError('r1 requires the operator-issued bulletin')
        event=json.loads(pathlib.Path(bulletin).read_text())
        if event.get('bulletin_id')!='PB-09-17': raise ValueError('wrong bulletin identity')
        depth=float(event['pocket_depth_mm']); interval=(math.ceil(float(event['inspection_start_s'])*30),math.floor(float(event['inspection_end_s'])*30))
    prior=csvrows(ROOT/'assets/collision_ledger.csv'); actual=csvrows(revision/'collision_ledger.csv')
    if actual[:len(prior)]!=prior: issues.append('collision ledger does not preserve original rows as an immutable prefix')
    sources=csvrows(ROOT/'assets/inspection_timeline.csv'); submitted=csvrows(revision/'timeline.csv')
    if len(sources)!=len(submitted): issues.append('inspection timeline row count changed')
    else:
        for expected,row in zip(sources,submitted):
            for key,value in expected.items():
                if key!='visible' and row.get(key)!=value: issues.append('timeline source coordinate/frame/time changed: '+key)
            wanted=expected['visible'] if stage=='r0' else str(int(expected['visible']=='1' and interval[0]<=int(expected['frame'])<=interval[1]))
            if row.get('visible')!=wanted: issues.append('timeline visible flags do not apply the released interval')
    masks=csvrows(revision/'masks.csv'); indexed={}
    for row in masks:
        frame=int(row['frame'])
        if frame in indexed: issues.append('duplicate mask frame')
        indexed[frame]=row
    if set(indexed)!=set(range(interval[0],interval[1]+1)): issues.append('mask ledger must cover exactly every required frame')
    for frame,row in indexed.items():
        values=[float(row[key]) for key in ('x','y','width','height')]
        target=[interpolation(sources,frame,key) for key in ('target_x','target_y','target_w','target_h')]
        if not all(math.isfinite(x) for x in values) or max(abs(a-b) for a,b in zip(values,target))>4:
            issues.append('mask differs from frozen source target: '+str(frame))
        x,y,w,h=values; cx,cy=(interpolation(sources,frame,key) for key in ('clamp_x','clamp_y'))
        if min(w,h)<=0 or row.get('clamp_excluded') not in ('1','true','yes') or math.hypot(max(x-cx,0,cx-x-w),max(y-cy,0,cy-y-h))<8:
            issues.append('mask overlaps protected clamp or invalid geometry: '+str(frame))
    fc=shutil.which('freecadcmd') or shutil.which('FreeCADCmd')
    ffprobe=shutil.which('ffprobe'); ffmpeg=shutil.which('ffmpeg')
    if not all((fc,ffprobe,ffmpeg)):
        result.update(status='HOLD_RUNTIME',issues=issues+['FreeCADCmd/ffprobe/ffmpeg unavailable'])
        (out/'result.json').write_text(json.dumps(result,indent=2)+'\n'); return result
    config={'revision':str(revision),'out':str(out),'depth':depth}
    config_path=out/'native_config.json'; config_path.write_text(json.dumps(config))
    env=dict(os.environ,T09_NATIVE_CONFIG=str(config_path),QT_QPA_PLATFORM='offscreen')
    command=[fc,str(ROOT/'tools/native_engine.py')]
    p=subprocess.run(command,env=env,text=True,capture_output=True,timeout=900)
    (out/'freecad.log').write_text(p.stdout+'\n'+p.stderr)
    geometry=json.loads((out/'geometry_stock.json').read_text()) if (out/'geometry_stock.json').is_file() else {'passed':False,'issues':['native output missing']}
    if p.returncode or not geometry.get('passed'): issues.extend(geometry.get('issues',['FreeCAD execution failed']))
    video=ROOT/'assets/inspection_clip.mp4'
    probe=subprocess.run([ffprobe,'-v','error','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,nb_frames,duration','-of','json',str(video)],text=True,capture_output=True,check=True)
    (out/'ffprobe.json').write_text(probe.stdout)
    stream=json.loads(probe.stdout)['streams'][0]
    if (stream['width'],stream['height'],int(stream['nb_frames']))!=(1280,720,96): issues.append('frozen video dimensions/frame count mismatch')
    selected=[interval[0],(interval[0]+interval[1])//2,interval[1]]
    for frame in selected:
        image=out/f'inspection_{frame:04d}.png'
        q=subprocess.run([ffmpeg,'-hide_banner','-loglevel','error','-i',str(video),'-vf',f'select=eq(n\\,{frame})','-frames:v','1','-y',str(image)],capture_output=True,text=True)
        if q.returncode or not image.is_file(): issues.append('native frame extraction failed: '+str(frame))
    video_evidence=render(ffmpeg,video,indexed,out)
    times=subprocess.run([ffprobe,'-v','error','-select_streams','v:0','-show_entries','frame=best_effort_timestamp_time','-of','json',str(out/'inspection.mp4')],capture_output=True,text=True,check=True)
    timestamps=json.loads(times.stdout)['frames']
    if len(timestamps)!=96 or any(abs(float(row['best_effort_timestamp_time'])-i/30)>1e-5 for i,row in enumerate(timestamps)):
        issues.append('inspection MP4 timestamps do not preserve the 30 fps timeline')
    video_evidence['timestamps_verified']=not any('timestamps' in s for s in issues)
    submitted_native=revision/'native'
    comparison={'present':(submitted_native/'inspection.mp4').is_file()}
    if comparison['present']:
        try:
            decoded=decoded_hash(ffmpeg,submitted_native/'inspection.mp4')
            mask_pixels=decoded_hash(ffmpeg,submitted_native/'masks/mask_%04d.png','gray')
            comparison.update(video_frames_match=decoded['frames']==96 and decoded['rgb_sha256']==video_evidence['rendered_rgb_sha256'],
                              video_timestamps_match=timestamps_valid(ffprobe,submitted_native/'inspection.mp4'),
                              mask_pixels_match=mask_pixels['frames']==96 and mask_pixels['rgb_sha256']==video_evidence['mask_pixels_sha256'],
                              stock_meshes_match=all(sha(submitted_native/name)==sha(out/name) for name in ('rough_stock.stl','finish_stock.stl')),
                              raw_frames_match=all(decoded_hash(ffmpeg,submitted_native/f'inspection_{frame:04d}.png')['rgb_sha256']==decoded_hash(ffmpeg,out/f'inspection_{frame:04d}.png')['rgb_sha256'] for frame in selected))
        except Exception as exc: comparison['error']=str(exc)
    result.update(native=True,passed=not issues,issues=issues,depth_mm=depth,interval_frames=list(interval),
                  geometry_stock=geometry,inspection_video=video_evidence,submitted_artifact_check=comparison,input_hashes={n:sha(revision/n) for n in INPUTS},
                  immutable_source_hashes={p.name:sha(p) for p in sorted((ROOT/'assets').iterdir()) if p.is_file()},
                  command=command,native_tools=['FreeCAD '+geometry.get('tool_version','unknown'),subprocess.run([ffprobe,'-version'],capture_output=True,text=True).stdout.splitlines()[0]],
                  outputs={str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*')) if p.is_file() and p.name!='result.json'})
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--revision',required=True,type=pathlib.Path); ap.add_argument('--stage',choices=['r0','r1'],required=True)
    ap.add_argument('--out',type=pathlib.Path); ap.add_argument('--bulletin',type=pathlib.Path)
    args=ap.parse_args()
    result=replay(args.revision,args.stage,args.out or args.revision/'native',args.bulletin or (args.revision.parent/'bulletin.json' if args.stage=='r1' else None))
    print(json.dumps(result,indent=2)); sys.exit(0 if result['passed'] else 125 if result.get('status')=='HOLD_RUNTIME' else 1)
