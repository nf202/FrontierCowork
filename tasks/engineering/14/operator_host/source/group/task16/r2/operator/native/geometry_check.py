#!/usr/bin/env python3
"""Minimal native checker; no authority keys, witness scripts or signing state."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import traceback
import numpy as np
from target_geometry import App,Part,load,expected_shape,placement,interface_measurement
from machining import replay


def editable_final(doc, minimum_primitives):
    """Permit both public boolean forms; count real reachable primitives."""
    obj=doc.getObject('FinishedPart')
    if obj is None or obj.TypeId not in ('Part::Cut','Part::MultiFuse'):
        raise ValueError('editable parametric FinishedPart required')
    ancestors={child.Name:child for child in obj.OutListRecursive}
    primitives=sum(child.TypeId in ('Part::Box','Part::Cylinder') for child in ancestors.values())
    if primitives<minimum_primitives:
        raise ValueError('too few reachable parametric primitives in FinishedPart')
    return obj,primitives


def main():
    parser=argparse.ArgumentParser()
    for name in ('public','submission','out'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--phase',choices=['checkpoint','final'],required=True)
    parser.add_argument('--event',type=Path)
    parser.add_argument('--inspection-reference',type=Path,required=True)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    result={'schema':'sf5-16r2-native-result/v1','passed':False,'goal':False,'issues':[],'slots':{},'native_tools':['FreeCAD','OpenCAMLib','FFmpeg'],'scope':'full_task' if args.phase=='final' else 'baseline_checkpoint'}
    try:
        sys.path.insert(0,str(args.public/'tools'))
        from cad_guard import validate
        from render_submission import generate
        from inspection_check import verify_inspection
        contract,dimensions=load(args.public)
        manufacturing=json.loads((args.public/'inputs/manufacturing.json').read_text())
        event=json.loads(args.event.read_text()) if args.event else None
        if args.phase=='final' and event is None:raise ValueError('issued event required')
        originals=[list(map(float,line.split()[1:4])) for line in (args.public/'inputs/survey_context.obj').read_text().splitlines() if line.startswith('v ')]
        for frame in contract['frames']:
            actual=np.array(originals[frame['survey_vertex_id_1based']-1])*1000+frame['offset_in_survey_mm']
            if not np.allclose(actual,frame['origin_in_survey_mm'],atol=1e-8):raise ValueError('survey-derived datum is inconsistent')
        world_shapes={};engaged=0
        selected=contract['slots'] if args.phase=='final' else contract['slots'][:3]
        for slot in selected:
            directory=args.submission/slot['candidate_directory']
            for filename in ('part.FCStd','part.step','rough.nc','finish.nc','stock.npz'):
                file=directory/filename
                if file.is_symlink() or not file.is_file() or file.stat().st_size>25*1024*1024:raise ValueError('missing or unsafe '+str(file))
            guard=validate(directory/'part.FCStd')
            doc=App.openDocument(str(directory/'part.FCStd'));doc.recompute()
            obj,primitive_count=editable_final(doc,contract['acceptance']['minimum_parametric_primitives'])
            actual=obj.Shape.copy()
            if not actual.isValid() or len(actual.Solids)!=1:raise ValueError('candidate is not a valid single solid')
            local_target=expected_shape(contract,dimensions,slot)
            target=local_target.copy();target.Placement=placement(contract,slot)
            error=float(actual.cut(target).Volume+target.cut(actual).Volume)
            imported=Part.read(str(directory/'part.step'))
            export_error=float(actual.cut(imported).Volume+imported.cut(actual).Volume)
            if error>contract['acceptance']['cad_symmetric_difference_mm3']:result['issues'].append(slot['id']+': native target/datum difference')
            if not imported.isValid() or export_error>contract['acceptance']['step_symmetric_difference_mm3']:result['issues'].append(slot['id']+': STEP differs from editable CAD')
            local_actual=actual.copy();local_actual.Placement=placement(contract,slot).inverse().multiply(actual.Placement)
            machining=replay(directory,local_actual,slot,manufacturing,contract,dimensions,event)
            if not machining['passed']:result['issues'].extend(slot['id']+': '+issue for issue in machining['issues'])
            engaged+=machining['engaged_cut_points']
            result['slots'][slot['id']]={'guard':guard,'parametric_primitives':primitive_count,'native_volume_mm3':actual.Volume,'cad_difference_mm3':error,'step_difference_mm3':export_error,'machining':machining}
            world_shapes[slot['id']]=actual
            App.closeDocument(doc.Name)
            print(json.dumps({'slot':slot['id'],'cad_delta':error,'stock_passed':machining['passed'],'issues':machining['issues'][:5]}),flush=True)
        interfaces=[]
        for base in (0,3) if args.phase=='final' else (0,):
            for first,second in ((base,base+1),(base,base+2),(base+1,base+2)):
                a,b=world_shapes[f'stock_{first}'],world_shapes[f'stock_{second}']
                contact=interface_measurement(a,b)
                interfaces.append({'a':first,'b':second,**contact})
                if contact['distance_mm']>1e-5 or contact['contact_area_mm2']<1 or contact['overlap_volume_mm3']>2:
                    result['issues'].append(f'assembly interface {first}/{second} is disconnected or penetrates')
        result['native_interfaces']=interfaces
        if args.phase=='final':
            if engaged<manufacturing['stock_simulation']['minimum_total_engaged_cut_points']:result['issues'].append('less than 8000 engaged cutting points')
            rendered=generate(args.public,args.submission,args.out/'actual_candidate_views')
            if hashlib.sha256((args.submission/'assembly.obj').read_bytes()).hexdigest()!=rendered['assembly_obj_sha256']:result['issues'].append('combined OBJ differs from native candidate/context')
            for name,value in rendered['view_sha256'].items():
                if hashlib.sha256((args.submission/'views'/name).read_bytes()).hexdigest()!=value:result['issues'].append('canonical actual-candidate view mismatch: '+name)
            result['rendered_views']=rendered
        inspection=verify_inspection(args.public,args.submission,args.inspection_reference,args.phase,event,args.out)
        result['inspection']=inspection
        if not inspection['passed']:result['issues'].extend(inspection['issues'])
        result['engaged_cut_points']=engaged
        result['passed']=not result['issues'];result['goal']=result['passed'] and args.phase=='final'
    except Exception as exc:
        result['issues'].append(f'{type(exc).__name__}: {exc}')
        (args.out/'native_error.log').write_text(traceback.format_exc())
    result['checker_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    (args.out/'native_result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'passed':result['passed'],'goal':result['goal'],'issues':result['issues'][:20]}),flush=True)


if __name__=='__main__':main()
