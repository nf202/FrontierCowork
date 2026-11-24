#!/usr/bin/env python3
"""Private feasible author witness construction; never included in public export."""
import argparse
import hashlib
import faulthandler
import json
from pathlib import Path
import sys
import shutil
sys.path.insert(0,str(Path(__file__).parent/'native'))
from target_geometry import load,expected_shape,parameters,placement
from machining import replay
from author_construction import editable_document,make_programs
faulthandler.enable()

EVENT={'schema':'bridge-supplier-event/v1','event_id':'SUPPLIER-P2-R2','frame_start':360,
       'affected_assembly':'P2','affected_slots':['stock_3','stock_4','stock_5'],
       'material':'S460','feed_cap_mm_min':150,
       'fixture_per_slot':{'min_mm':[-16,30,0],'max_mm':[-6,75,24]},
       'inspection_target_id':'P2_saddle_lip',
       'invalidation':['P2 rough and finish NC including holder clearance','P2 resulting stock','inspection target pixels from frame360'],
       'protected':['all r0 files','decoded inspection and masks frames0..359']}


def make(public,out,reference,include_media=True,selected_slots=None,reuse_cad_root=None):
    contract,dimensions=load(public)
    manufacturing=json.loads((public/'inputs/manufacturing.json').read_text())
    evidence={}
    for slot in contract['slots']:
        if selected_slots is not None and int(slot['id'].split('_')[1]) not in selected_slots:continue
        directory=out/slot['candidate_directory'];directory.mkdir(parents=True,exist_ok=True)
        if reuse_cad_root:
            for name in ('part.FCStd','part.step'):shutil.copy2(reuse_cad_root/slot['id']/name,directory/name)
        else:editable_document(contract,dimensions,slot,directory/'part.FCStd')
        print(json.dumps({'witness_slot':slot['id'],'stage':'native_target'}),flush=True)
        shape=expected_shape(contract,dimensions,slot)
        print(json.dumps({'witness_slot':slot['id'],'stage':'author_native_ocl_programs'}),flush=True)
        make_programs(directory,shape,slot,manufacturing,parameters(contract,dimensions,slot),EVENT)
        print(json.dumps({'witness_slot':slot['id'],'stage':'actual_nc_stock_replay'}),flush=True)
        evidence[slot['id']]=replay(directory,shape,slot,manufacturing,contract,dimensions,EVENT,write_stock=True)
        print(json.dumps({'witness_slot':slot['id'],'passed':evidence[slot['id']]['passed'],'issues':evidence[slot['id']]['issues'][:8]}),flush=True)
        (out.parent/'author_witness_evidence.json').write_text(json.dumps(evidence,indent=2)+'\n')
        if not evidence[slot['id']]['passed']:raise RuntimeError('author machining witness is not feasible: '+slot['id'])
    if include_media:
        from make_inspection import generate
        evidence['inspection_authoring']=generate(public,reference,out)
    if selected_slots is None:
        sys.path.insert(0,str(public/'tools'))
        from render_submission import generate
        evidence['combined_model_views']=generate(public,out,out)
    (out.parent/'author_witness_evidence.json').write_text(json.dumps(evidence,indent=2)+'\n')
    return evidence


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for key in ('public','out','reference'):parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--skip-media',action='store_true')
    parser.add_argument('--slots',type=int,nargs='+')
    parser.add_argument('--reuse-cad-root',type=Path)
    args=parser.parse_args()
    if args.slots is not None and not args.skip_media:parser.error('--slots requires --skip-media')
    make(args.public,args.out,args.reference,not args.skip_media,args.slots,args.reuse_cad_root)
