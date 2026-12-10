#!/usr/bin/env python3
"""Author the synthetic SF5-16R2 drawing, datum and manufacturing inputs."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def build(root, source):
    public = root / 'public'
    inputs = public / 'inputs'
    inputs.mkdir(parents=True, exist_ok=True)
    survey = source / 'starter/site/site_mesh.obj'
    vertices = [list(map(float, line.split()[1:4])) for line in survey.read_text().splitlines() if line.startswith('v ')]
    shutil.copy2(survey, inputs / 'survey_context.obj')
    stocks = json.loads((source / 'starter/cam/stock_setup.json').read_text())['plates']
    values = [
        [140, 90, 18, 12, 8, 100], [144, 93, 20, 10, 6, 102], [148, 96, 22, 8, 8, 108],
        [152, 99, 21, 11, 10, 110], [156, 102, 22, 9, 8, 114], [160, 105, 24, 10, 10, 118],
    ]
    fields = ['length_mm', 'width_mm', 'height_mm', 'corner_radius_mm', 'hole_diameter_mm', 'hole_x_pitch_mm']
    kinds = ['profile_plate', 'channel_saddle', 'diagonal_gusset']
    angles = [[0, 0, 0], [90, 0, 0], [0, 90, 0]]
    slots = []
    dims = []
    frames = []
    for index, (stock, parameters) in enumerate(zip(stocks, values)):
        assembly = 'P1' if index < 3 else 'P2'
        kind = kinds[index % 3]
        sid = f'stock_{index}'
        did = f'datum_{index}'
        vertex_id = 511 if index < 3 else 512
        plate_height = values[0 if index < 3 else 3][2]
        offset = ([0, 0, 100] if index % 3 == 0 else
                  [0, 40, 100 + plate_height - 10] if index % 3 == 1 else
                  [60, 30, 100 + plate_height + parameters[0] + 10])
        origin = [round(v * 1000 + delta, 6) for v, delta in zip(vertices[vertex_id - 1], offset)]
        frames.append({'id': did, 'survey_vertex_id_1based': vertex_id, 'offset_in_survey_mm': offset,
                       'origin_in_survey_mm': origin, 'euler_xyz_degrees': angles[index % 3],
                       'convention': 'Rz @ Ry @ Rx; local stock mm to survey mm; source survey is metres'})
        mapping = {field: f'D{index * 6 + j:02d}' for j, field in enumerate(fields)}
        slots.append({'id': sid, 'assembly_id': assembly, 'role': kind, 'datum_id': did,
                      'stock_size_mm': stock['size_mm'], 'initial_material': stock['material'],
                      'dimension_bindings': mapping, 'target_origin_in_stock_mm': [10, 10, 0],
                      'nc_frame': 'local_stock', 'candidate_directory': f"{'r0' if index < 3 else 'r1'}/{sid}",
                      'weld_target_id': 'P1_plate_rim' if index == 0 else 'P2_saddle_lip' if index == 4 else None})
        for j, (field, value) in enumerate(zip(fields, parameters)):
            dims.append({'id': mapping[field], 'value_mm': value, 'feature': f'{sid}.{field}', 'tolerance_mm': 0.00001})
    for did, value, feature in [('D36', 5, 'profile_plate.pocket_depth_mm'), ('D37', 7, 'channel_saddle.channel_depth_mm'),
                                ('D38', 22, 'diagonal_gusset.corner_clip_mm'), ('D39', 44, 'all.hole_y_pitch_mm')]:
        dims.append({'id': did, 'value_mm': value, 'feature': feature, 'tolerance_mm': 0.00001})
    contract = {
        'schema': 'synthetic-bridge-repair-drawing/v1', 'task_id': 'SF5-16R2', 'units': 'mm',
        'authorship': 'New synthetic numeric drawing and datum mapping authored for 16R2; not recovered upstream data.',
        'source_precedence': ['operator-issued authenticated supplier event for its declared suffix fields',
                              'this drawing contract and dimensions.csv', 'manufacturing.json', 'superseded planning_note.json'],
        'survey': {'file': 'survey_context.obj', 'sha256': hashlib.sha256(survey.read_bytes()).hexdigest(),
                   'units': 'm', 'world_axes': 'E,N,Z', 'role': 'immutable surveyed coordinate context; not a finished bridge',
                   'origin_rule': 'Every datum origin must equal the numbered source OBJ vertex times 1000 plus its declared offset.'},
        'frames': frames, 'slots': slots, 'dimensions': dims,
        'construction': {
            'all': 'At XY=(10,10), create a rounded rectangle L by W, external corner radius R, height H; remove four full-depth cylindrical bores at (10+L/2 +/- Xpitch/2,10+W/2 +/- D39/2), diameter HoleD.',
            'profile_plate': 'Additionally cut a rounded rectangular pocket centered at (10+L/2,10+W/2), length 0.40L, width 0.32W, corner radius 4 mm, depth D36 measured from top H.',
            'channel_saddle': 'Additionally cut an open channel from x=10-1 to x=10+L+1, y=10+0.36W to y=10+0.64W, floor H-D37. Leave both side rails and all four bores.',
            'diagonal_gusset': 'Additionally remove the upper-right XY corner above x+y=(10+L)+(10+W)-D38, for full height. This straight diagonal clips the rounded perimeter and is an actual support profile, not an annotation.',
            'assembly': 'P1 and P2 are two repair assemblies, each containing one profile plate, a perpendicular channel saddle, and a perpendicular gusset. Place each slot in its declared survey-derived datum. No arbitrary translations or unit conversion are permitted.'},
        'editable_graph': 'Use built-in Part::Box, Part::Cylinder, Part::Cut and Part::MultiFuse with local links and explicit dimensional properties. Final object name FinishedPart; apply the datum transform only to that final object. Python Feature, custom extensions, expressions and external references are rejected. Standard primitive AttachExtension/PrismExtension is accepted only with empty Support and deactivated MapMode.',
        'acceptance': {'cad_symmetric_difference_mm3': 2.0, 'step_symmetric_difference_mm3': 1.0,
                       'minimum_parametric_primitives': 10, 'native_roundoff_mm': 0.00001,
                       'cad_nominal_is_exact': True,
                       'note': 'CAD is the exact released nominal design. The 1e-5 mm dimension allowance and Boolean-volume limits cover representation roundoff, not manufacturing tolerance. Physical stock residual/gouge limits are stated separately in manufacturing.json.'},
    }
    write_json(inputs / 'drawing_contract.json', contract)
    with (inputs / 'dimensions.csv').open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=['id', 'value_mm', 'feature', 'tolerance_mm'])
        writer.writeheader(); writer.writerows(dims)
    tools = [{'id': 'T0', 'diameter_mm': 4, 'cutting_length_mm': 32, 'stickout_mm': 42, 'holder_radius_mm': 8},
             {'id': 'T1', 'diameter_mm': 6, 'cutting_length_mm': 28, 'stickout_mm': 32, 'holder_radius_mm': 9},
             {'id': 'T2', 'diameter_mm': 8, 'cutting_length_mm': 18, 'stickout_mm': 18, 'holder_radius_mm': 8},
             {'id': 'T3', 'diameter_mm': 10, 'cutting_length_mm': 18, 'stickout_mm': 18, 'holder_radius_mm': 10}]
    manufacturing = {'schema': 'bridge-manufacturing/v1', 'tools': tools, 'safe_z_mm': 60,
        'spindle_rpm': 9000, 'coolant': 'M8', 'initial_feed_cap_mm_min': 360,
        'rough_tools': ['T2', 'T3'], 'finish_tools': ['T0', 'T1'],
        'initial_fixture_per_slot': {'min_mm': [-28, 30, 0], 'max_mm': [-18, 75, 24]},
        'minimum_fixture_clearance_mm': 2, 'machine_limits_mm': [[-10, 200], [-10, 150], [-0.5, 80]],
        'stock_simulation': {'method': '1 mm XY top-down stock heightfield using continuous segment capsule footprints and minimum cutter Z over each cell encounter. Native OCL uses a midpoint cylinder inflated by half the full XY segment length at minimum segment Z, conservatively enclosing every cutter location. Fixture clearance uses continuous cutter/holder AABB envelopes; split long/diagonal paths if that declared envelope is too conservative.',
                             'xy_pitch_mm': 1, 'maximum_gouge_mm': 0.18, 'maximum_residual_mean_mm': 0.5,
                             'maximum_residual_height_mm': 1.1, 'all_boundary_cells_checked': True,
                             'native_surface_tessellation_mm': 0.025,
                             'native_contact_rule': 'Add the declared 0.025 mm surface tessellation allowance to measured native gouge/holder penetration before comparison, so meshing error is not spent twice.',
                             'through_holes_must_open': True, 'critical_bore_sampling_mm': 0.15,
                             'critical_bore_inner_margin_mm': 0.18, 'critical_bore_coverage_min': 0.995,
                             'minimum_removed_fraction': 0.15,
                             'minimum_rough_removed_fraction': 0.03, 'minimum_finish_new_removed_mm3': 20,
                             'minimum_total_engaged_cut_points': 8000},
        'requirements': ['Both rough.nc and finish.nc must remove material on every slot.',
                         'Holder radius begins at tool-tip Z plus stickout_mm and extends 40 mm. Cylindrical shank shares cutter diameter; only cutting_length_mm above the tip may remove material. Holder must clear target CAD and evolving stock. Continuous midpoint-enclosing disks conservatively check those collisions; stock checks use every 1 mm cell center.',
                         'Submit stock.npz with x_mm, y_mm, z_mm of the 1 mm cell-center grid; independent replay must match within 0.02 mm.',
                         'NC subset: G21 G90 G0 G1 F S M3 M5 M8 M9 M30 and Tn M6. XYZ fully explicit on every motion; no macros, arcs, relative mode, expressions, or subprograms.',
                         'All lateral rapids occur at or above safe_z_mm. Every plunge/sweep is checked; reports and filenames never override actual geometry.']}
    write_json(inputs / 'manufacturing.json', manufacturing)
    write_json(inputs / 'planning_note.json', {'status': 'SUPERSEDED PLANNING ESTIMATE; not manufacturing authority',
        'all_finished_heights_mm': 16, 'all_hole_diameters_mm': 6, 'nominal_feed_mm_min': 480,
        'note': 'These pre-survey estimates conflict with the released D00-D39 drawing. Reconcile source precedence before machining.'})
    write_json(inputs / 'event_contract.json', {'schema': 'bridge-supplier-event-protocol/v1',
        'release_trigger': 'Operator accepts all P1 CAD, NC, stock and first 360 inspection frames, then freezes their hashes.',
        'protected': ['r0/**', 'inspection frames 0 through 359'], 'affected': ['P2 stock_3, stock_4, stock_5', 'inspection frames 360 through 899'],
        'event_fields': ['material', 'feed_cap_mm_min', 'fixture_per_slot', 'inspection_target_id', 'frame_start'],
        'event_is_not_authoritative_without_operator_receipt': True, 'early_final_submission_is_invalid': True})
    write_json(inputs / 'inspection_rig.json', {'schema': 'bridge-inspection-rig/v1', 'authorship': 'Own procedural 3D geometry and lighting; no upstream footage reused.',
        'video': 'inspection_source.mkv', 'width': 640, 'height': 360, 'fps': [30, 1], 'frame_count': 900,
        'prefix_frames': 360, 'units': 'mm', 'camera_model': 'pinhole',
        'source_objects': ['all six drawing-bound 3D parts in survey datum', 'moving foreground occluder', 'non-target luminous seam'],
        'initial_target_id': 'P1_plate_rim',
        'target_definitions': {'P1_plate_rim': 'Visible weld bead along the upper long edge of the recessed pocket on stock_0.',
                               'P2_saddle_lip': 'Visible weld bead along the positive-local-Y lip of the open channel on stock_4.'},
        'output': 'Lossless FFV1 Matroska at the exact source PTS. Replace visible target bead pixels with black; retain every other decoded RGB pixel. Occluder pixels are non-target and must be preserved.',
        'mask_file': 'masks.npz; uint8 array masks with shape (frames,360,640), binary 0 or 1. Prefix360 frames for r0; full900 for final.',
        'acceptance': {'per_frame_recall_min': 0.97, 'per_frame_precision_min': 0.96, 'background_changed_pixels_max': 2,
                       'pts_tolerance_s': 0.000001, 'empty_visible_target_requires_empty_mask': True},
        'camera_and_lighting': 'Camera orbits and changes perspective continuously; the source itself is the observation. No target-coordinate CSV or pixel masks are supplied.'})
    # Annotated 3D-feature projections carry the same forty released dimensions.
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="1320" viewBox="0 0 1200 1320">',
           '<rect width="1200" height="1320" fill="white"/><text x="30" y="32" font-size="22">SF5-16R2 authored bridge repair drawing: P1 + P2, all dimensions mm</text>']
    for i, slot in enumerate(slots):
        x, y = 30 + (i % 2) * 590, 75 + (i // 2) * 370
        l, w, h, r, hd, pitch = values[i]
        scale = 2
        svg.append(f'<g transform="translate({x},{y})"><text font-size="17">{slot["assembly_id"]} / {slot["id"]} / {slot["role"]} / {slot["datum_id"]}</text>')
        svg.append(f'<rect x="35" y="30" width="{l*scale}" height="{w*scale}" rx="{r*scale}" fill="#e4e9ed" stroke="#17293c" stroke-width="2"/>')
        if i % 3 == 0:
            svg.append(f'<rect x="{35+.3*l*scale}" y="{30+.34*w*scale}" width="{.4*l*scale}" height="{.32*w*scale}" rx="8" fill="#fff" stroke="#264963"/>')
        elif i % 3 == 1:
            svg.append(f'<rect x="35" y="{30+.36*w*scale}" width="{l*scale}" height="{.28*w*scale}" fill="#a5bfd1" stroke="#264963"/>')
        else:
            svg.append(f'<path d="M {35+l*scale-44} {30+w*scale} L {35+l*scale} {30+w*scale-44} L {35+l*scale} {30+w*scale} Z" fill="white" stroke="#264963"/>')
        for sx in (-1, 1):
            for sy in (-1, 1):
                svg.append(f'<circle cx="{35+(l/2+sx*pitch/2)*scale}" cy="{30+(w/2+sy*22)*scale}" r="{hd}" fill="white" stroke="#264963"/>')
        for j, dim in enumerate(dims[i*6:i*6+6]):
            svg.append(f'<text x="{(j%2)*270}" y="{260+(j//2)*24}" font-size="14">{dim["id"]}: {fields[j]} = {dim["value_mm"]}</text>')
        svg.append('</g>')
    for j, dim in enumerate(dims[36:]):
        svg.append(f'<text x="30" y="{1220+j*24}" font-size="16">{dim["id"]}: {dim["feature"]} = {dim["value_mm"]}; exact feature rules and datum coordinates: drawing_contract.json</text>')
    svg.append('</svg>')
    (inputs / 'released_drawing.svg').write_text('\n'.join(svg) + '\n')
    write_json(public / 'source_attribution.json', {'schema': 'source-attribution/v1', 'identity': 'SF5-16R2',
        'original_identity': 'SF5-16@sha256:091583269234cf4c9da62ab3fc91227dc582d2b251478acb719448a99cf08670',
        'preserved': ['Original survey OBJ bytes and six stock blank sizes/materials, used explicitly as context and blank inventory.'],
        'newly_authored': ['Forty physically mapped dimensional targets', 'six source-vertex-derived datum frames', 'six nontrivial machined parts forming two repair assemblies', 'manufacturing/fixture/tool/acceptance contract', '900-frame procedural 3D inspection sequence', 'supplier suffix consequences and external checkpoint protocol'],
        'not_recovered_data': True,
        'helper_authorship': {'tools/cad_guard.py': 'New SF5-16R2 guard adapted from the independently reviewed SF5-09 repair guard, including narrowly permitted FreeCAD 0.20.2 native attachment markers. It contains no reference shapes or solution generator.', 'tools/raster.py': 'Own NumPy triangle z-buffer renderer.', 'tools/render_submission.py': 'Own renderer/exporter of submitted actual native CAD, not an expected-target constructor.'},
        'upstream_assets_not_copied': ['ALE original bridge posters/site', 'PowerMill original target workpiece', 'OSWorld gameplay video/support bracket'],
        'source_mechanisms': ['datum-preserving native CAD and fixed-view verification', 'candidate NC native tool/stock and collision verification', 'moving masks with unchanged temporal/background content', 'late authority with immutable baseline']})
    return contract


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--source', type=Path, required=True)
    args = parser.parse_args()
    result = build(args.root.resolve(), args.source.resolve())
    print(json.dumps({'task': result['task_id'], 'dimensions': len(result['dimensions']), 'slots': len(result['slots']), 'frames': len(result['frames'])}))
