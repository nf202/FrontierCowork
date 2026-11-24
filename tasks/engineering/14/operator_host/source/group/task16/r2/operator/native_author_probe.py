#!/usr/bin/env python3
"""Small author-only compatibility/geometry probe; never claims full task success."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
import traceback
sys.path.insert(0, str(Path(__file__).parent / 'native'))
from target_geometry import App, Part, load, expected_shape, placement, contacts, interface_measurement
from author_construction import editable_document
import numpy as np


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--public', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--reuse-cad', type=Path)
    args = parser.parse_args(); args.out.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(args.public / 'tools'))
    from cad_guard import validate
    report = {'schema': 'sf5-16r2-author-native-probe/v1', 'goal': False, 'full_workflow': False,
              'freecad': App.Version(), 'numpy': np.__version__,
              'opencv_available': importlib.util.find_spec('cv2') is not None, 'slots': {}, 'interfaces': []}
    import opencamlib as ocl
    report['ocl_batch_api']=[name for name in dir(ocl.BatchDropCutter()) if not name.startswith('_')]
    drawing, dimensions = load(args.public)
    shapes = {}
    for slot in drawing['slots']:
        try:
            path = (args.reuse_cad or args.out) / slot['id'] / 'part.FCStd'
            if not args.reuse_cad:editable_document(drawing, dimensions, slot, path)
            guard = validate(path)
            doc = App.openDocument(str(path)); doc.recompute()
            actual = doc.getObject('FinishedPart').Shape.copy()
            target = expected_shape(drawing, dimensions, slot)
            local_points = [[30, 30], [75, 55], [1, 1]]
            try:contact = contacts(target, local_points, 4).tolist()
            except Exception as exc:contact = {'error':str(exc)}
            target.Placement = placement(drawing, slot)
            exported = Part.read(str(path.with_suffix('.step')))
            delta = float(actual.cut(target).Volume + target.cut(actual).Volume)
            step_delta = float(actual.cut(exported).Volume + exported.cut(actual).Volume)
            report['slots'][slot['id']] = {'guard': guard, 'cad_delta_mm3': delta, 'step_delta_mm3': step_delta,
                 'valid_single_solid': actual.isValid() and len(actual.Solids) == 1, 'volume_mm3': actual.Volume,
                 'ocl_contact_z': contact, 'ancestor_count': len(doc.getObject('FinishedPart').OutListRecursive)}
            shapes[slot['id']] = actual
            App.closeDocument(doc.Name)
        except Exception as exc:
            report['slots'][slot['id']] = {'error': str(exc), 'traceback': traceback.format_exc()}
        print(json.dumps({'slot': slot['id'], **report['slots'][slot['id']]}), flush=True)
    for base in (0, 3):
        for first, second in ((base, base + 1), (base, base + 2), (base + 1, base + 2)):
            if f'stock_{first}' in shapes and f'stock_{second}' in shapes:
                a, b = shapes[f'stock_{first}'], shapes[f'stock_{second}']
                report['interfaces'].append({'slots': [first, second], **interface_measurement(a,b)})
    report['geometry_passed']=(len(report['slots'])==6 and len(report['interfaces'])==6
        and all('error' not in item and item['cad_delta_mm3']<=2 and item['step_delta_mm3']<=1
                and item['valid_single_solid'] and item['ancestor_count']>=10 for item in report['slots'].values())
        and all(item['distance_mm']<=1e-5 and item['contact_area_mm2']>=1 and item['overlap_volume_mm3']<=2 for item in report['interfaces']))
    report['ocl_passed']=all(isinstance(item.get('ocl_contact_z'),list) and len(item['ocl_contact_z'])==3
          and np.isfinite(item['ocl_contact_z']).all() for item in report['slots'].values())
    report['passed']=report['geometry_passed'] and report['ocl_passed']
    (args.out / 'author_probe.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'interfaces': report['interfaces']}), flush=True)


if __name__ == '__main__':
    main()
