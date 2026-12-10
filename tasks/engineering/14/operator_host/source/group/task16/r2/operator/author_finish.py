#!/usr/bin/env python3
"""Private sequential witness suffix: consume issued event; never sign a receipt."""
import argparse
import faulthandler
faulthandler.enable()
import hashlib
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import numpy as np
import make_witness
from make_inspection import encoder


def sha(path):
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):digest.update(block)
    return digest.hexdigest()


def tree(root):
    if any(path.is_symlink() for path in root.rglob('*')):raise ValueError('symlink in author inputs')
    return {path.relative_to(root).as_posix():sha(path) for path in sorted(root.rglob('*')) if path.is_file()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('public','submission','reference','event','receipt','prior-cad'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();out=args.submission
    event=json.loads(args.event.read_text());receipt=json.loads(args.receipt.read_text())
    protected={name:value for name,value in tree(out).items() if name.startswith('r0/')}
    if protected!=receipt['payload']['r0_hashes']:raise ValueError('candidate baseline differs from issued checkpoint')
    if event.get('frame_start')!=360 or event.get('inspection_target_id')!='P2_saddle_lip':
        raise ValueError('unexpected issued inspection event')
    for source,name in ((args.event,'supplier_event.json'),(args.receipt,'checkpoint_receipt.json')):
        shutil.copy2(source,out/name)
    # Actual issued fields, not the author's precomputed default event, drive NC.
    make_witness.EVENT=event
    make_witness.make(args.public,out,args.reference,include_media=False,selected_slots=[3,4,5],reuse_cad_root=args.prior_cad)
    with np.load(args.reference/'inspection_truth.npz',allow_pickle=False) as data:
        packed=data['target1_packed'];packed[:360]=data['target0_packed'][:360]
    source=args.public/'inputs/inspection_source.mkv'
    decode=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-i',str(source),'-f','rawvideo','-pix_fmt','rgb24','-threads','1','pipe:1'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    encode=encoder(out/'inspection.mkv',900)
    size=640*360*3
    try:
        for frame in range(900):
            raw=decode.stdout.read(size)
            if len(raw)!=size:raise ValueError('short source while regenerating issued suffix')
            pixels=np.frombuffer(raw,dtype=np.uint8).reshape(360,640,3).copy()
            mask=np.unpackbits(packed[frame],axis=1).astype(bool)
            pixels[mask]=0;encode.stdin.write(pixels.tobytes())
    finally:
        decode.stdout.close();decode.terminate();decode.wait(timeout=15)
        encode.stdin.close()
        if encode.wait(timeout=30):raise ValueError('issued suffix encoder failed')
    np.savez_compressed(out/'masks.npz',masks=np.unpackbits(packed,axis=2))
    sys.path.insert(0,str(args.public/'tools'))
    from render_submission import generate
    generate(args.public,out,out)
    if {name:value for name,value in tree(out).items() if name.startswith('r0/')}!=protected:
        raise ValueError('author suffix modified immutable baseline')
    drawing=json.loads((args.public/'inputs/drawing_contract.json').read_text())
    decisions={};required=[]
    for slot in drawing['slots']:
        feature={'profile_plate':'D36','channel_saddle':'D37','diagonal_gusset':'D38'}[slot['role']]
        decisions[slot['id']]={'dimension_ids':sorted([*slot['dimension_bindings'].values(),feature,'D39']),
             'datum_id':slot['datum_id'],'material':event['material'] if slot['assembly_id']=='P2' else slot['initial_material'],
             'source_precedence':'released_drawing_over_planning_note'}
        required += [slot['candidate_directory']+'/'+name for name in ('part.FCStd','part.step','rough.nc','finish.nc','stock.npz')]
    required+=['r0/inspection.mkv','r0/masks.npz','inspection.mkv','masks.npz','assembly.obj',
               'views/plan.png','views/elevation.png','views/axon.png','supplier_event.json','checkpoint_receipt.json']
    actual_command=shlex.join(['/usr/bin/python3',*sys.argv])
    manifest={'schema':'sf5-16r2-release/v1','task_id':'SF5-16R2','source_hashes':tree(args.public),
              'artifact_hashes':{name:sha(out/name) for name in required},'component_decisions':decisions,
              'event_response':{'event_id':event['event_id'],'affected_slots':event['affected_slots'],
                   'invalidated':event['invalidation'],'protected_prefix_frames':360,
                   'rerun_commands':{name:actual_command for name in ['stock_3','stock_4','stock_5','inspection_suffix','combined_export']}}}
    (out/'release_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    report={'schema':'sf5-16r2-private-issued-suffix/v1','actual_command':actual_command,'issued_event_sha256':sha(args.event),
            'protected_r0_unchanged':True,'source_frames_consumed':900,'native_p2_rerun':True,
            'candidate_bytes':sum(path.stat().st_size for path in out.rglob('*') if path.is_file()),'full_task_goal':False,
            'external_final_grade_required':True}
    (out.parent/'issued_suffix_authoring.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report),flush=True)


if __name__=='__main__':main()
