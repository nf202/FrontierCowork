#!/usr/bin/env python3
"""Final-only artifact-hash correction; original checkpoint authority unchanged."""
import argparse
import ast
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import subprocess
import struct
import zipfile
from artifact_bounds import validate_candidate_budget
from manifest_artifact_hashes_r3 import validate_artifact_hashes

CORRECTION_VERSION = 'delivery-20261008-r2-manifest-r3'
LEGACY_EVALUATOR_SHA256 = 'e6aca0d747285754b70ee56bb3ef0ce3b3c68cae91006073ac714b8cf5823124'

HERE = Path(__file__).resolve().parent
IMAGE = 'sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8'
EVENT = {'schema': 'bridge-supplier-event/v1', 'event_id': 'SUPPLIER-P2-R2', 'frame_start': 360,
         'affected_assembly': 'P2', 'affected_slots': ['stock_3', 'stock_4', 'stock_5'],
         'material': 'S460', 'feed_cap_mm_min': 150,
         'fixture_per_slot': {'min_mm': [-16, 30, 0], 'max_mm': [-6, 75, 24]},
         'inspection_target_id': 'P2_saddle_lip',
         'invalidation': ['P2 rough and finish NC including holder clearance', 'P2 resulting stock', 'inspection target pixels from frame360'],
         'protected': ['all r0 files', 'decoded inspection and masks frames0..359']}


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def inventory(root, maximum=96 * 1024 * 1024, *, candidate=False):
    if root.is_symlink() or not root.is_dir():
        raise ValueError('missing or unsafe artifact root')
    paths = sorted(root.rglob('*'))
    if any(p.is_symlink() or (not p.is_file() and not p.is_dir()) for p in paths):
        raise ValueError('non-regular artifacts are not accepted')
    paths = [p for p in paths if p.is_file()]
    if len(paths) > 500 or (not candidate and sum(p.stat().st_size for p in paths) > maximum):
        raise ValueError('artifact inventory exceeds bounded contract')
    if candidate:
        validate_candidate_budget(root, paths)
    return {p.relative_to(root).as_posix(): sha(p) for p in paths}


def public_digest(items):
    return hashlib.sha256(canonical({'files': [{'path': p, 'sha256': value} for p, value in sorted(items.items())]})).hexdigest()


def checker_binding():
    contract_path = HERE / 'native_worker_contract.json'
    contract = json.loads(contract_path.read_text())
    paths = ['evaluate.py', 'artifact_bounds.py', 'native_worker_contract.json', *contract['code_files'],
             'reference/inspection_truth.npz', 'reference/inspection_reference.json',
             'make_inspection.py', 'make_inspection_c.py', 'raster_native.py', 'raster_kernel.c',
             'reference/raster_author_kernel.so', 'author_construction.py']
    result = {}
    for name in paths:
        path = HERE / name
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(HERE):
            raise ValueError('incomplete or unsafe independent checker binding')
        result[name] = sha(path)
    return result


def validate_reference(public, sources, *, reference_root=None):
    # The publisher uses this same validation against unpublished author
    # products. Default grading still reads only the frozen private reference.
    reference_root = HERE / 'reference' if reference_root is None else Path(reference_root)
    metadata = json.loads((reference_root / 'inspection_reference.json').read_text())
    reference = reference_root / 'inspection_truth.npz'
    if (metadata.get('schema') != 'sf5-16r2-inspection-author-reference/v1'
            or metadata.get('source_sha256') != sources.get('inputs/inspection_source.mkv')
            or metadata.get('reference_sha256') != sha(reference)
            or metadata.get('frames') != 900 or metadata.get('fps') != [30, 1]
            or metadata.get('resolution') != [640, 360] or metadata.get('new_synthetic_media') is not True
            or metadata.get('upstream_video_copied') is not False):
        raise ValueError('inspection source/reference metadata binding is inconsistent')
    provenance = {name: sha(HERE / name) for name in ('make_inspection.py', 'make_inspection_c.py', 'raster_native.py',
                  'raster_kernel.c', 'author_construction.py', 'native/target_geometry.py')}
    provenance.update({'public/' + name: sources[name] for name in
                      ('inputs/drawing_contract.json', 'inputs/inspection_rig.json', 'inputs/survey_context.obj', 'tools/raster.py')})
    if metadata.get('provenance_hashes') != provenance or metadata.get('native_image_id') != IMAGE:
        raise ValueError('inspection generator/geometry/drawing/rig/raster provenance changed')
    renderer=metadata.get('private_renderer',{})
    binary=reference_root/'raster_author_kernel.so';elf=binary.read_bytes()
    if (renderer.get('schema')!='sf5-16r2-private-author-c-raster/v1' or renderer.get('elf_sha256')!=sha(binary)
            or renderer.get('elf_bytes')!=len(elf) or elf[:6]!=b'\x7fELF\x02\x01'
            or struct.unpack('<H',elf[18:20])[0]!=183 or renderer.get('elf_machine')!=183
            or renderer.get('retained_private_elf')!='raster_author_kernel.so'
            or renderer.get('public_or_grader_uses_compiler') is not False
            or renderer.get('compiler_flags')!=['-O3','-shared','-fPIC','-fno-fast-math','-ffp-contract=off']
            or not renderer.get('compiler_version') or not isinstance(renderer.get('compiler_sha256'),str)
            or len(renderer['compiler_sha256'])!=64):
        raise ValueError('private author raster compiler/ELF provenance is inconsistent')
    # Validate actual packed mask bytes without importing FreeCAD or NumPy on
    # the signing host. Metadata flags alone cannot establish non-degeneracy.
    # The signing host may use Python 3.9; int.bit_count starts in 3.10.
    byte_counts = tuple(bin(value).count('1') for value in range(256))
    counts, distinct = [], []
    with zipfile.ZipFile(reference) as archive:
        expected_names = ['target0_packed.npy', 'target1_packed.npy']
        if archive.namelist() != expected_names:
            raise ValueError('private inspection reference archive contract')
        for name in expected_names:
            info = archive.getinfo(name)
            if info.file_size > 900 * 360 * 80 + 1024:
                raise ValueError('private reference exceeds fixed shape bounds')
            raw = archive.read(name)
            if raw[:6] != b'\x93NUMPY' or raw[6:8] not in (b'\x01\x00', b'\x02\x00'):
                raise ValueError('private reference NPY header')
            size = 2 if raw[6] == 1 else 4
            header_len = struct.unpack('<H' if size == 2 else '<I', raw[8:8 + size])[0]
            if header_len > 1024:
                raise ValueError('private reference header too large')
            header = ast.literal_eval(raw[8 + size:8 + size + header_len].decode('latin1'))
            data = memoryview(raw)[8 + size + header_len:]
            if header != {'descr': '|u1', 'fortran_order': False, 'shape': (900, 360, 80)} or len(data) != 900 * 360 * 80:
                raise ValueError('private reference shape/dtype/layout mismatch')
            frames = [data[index * 28800:(index + 1) * 28800] for index in range(900)]
            counts.append([sum(byte_counts[value] for value in frame) for frame in frames])
            distinct.append(len({hashlib.sha256(frame).digest() for frame in frames}))
    quality = metadata.get('source_quality', {})
    actual = {'visible_prefix_frames': sum(value > 0 for value in counts[0][:360]),
              'visible_suffix_frames': sum(value > 0 for value in counts[1][360:]),
              'prefix_target_pixel_sum': sum(counts[0][:360]), 'suffix_target_pixel_sum': sum(counts[1][360:]),
              'distinct_target_masks': distinct}
    if metadata.get('visible_pixel_counts') != counts or any(quality.get(key) != value for key, value in actual.items()):
        raise ValueError('quality evidence differs from actual private target pixels')
    occluded = metadata.get('actual_foreground_occluded_target_pixel_counts')
    if (not isinstance(occluded, list) or len(occluded) != 2
            or any(not isinstance(series, list) or len(series) != 900
                   or any(type(value) is not int or not 0 <= value <= 230400 for value in series) for series in occluded)):
        raise ValueError('physical foreground occlusion evidence is malformed')
    occlusion_frames = [sum(value > 0 for value in series) for series in occluded]
    active_occlusion_frames = [sum(value > 0 for value in occluded[0][:360]), sum(value > 0 for value in occluded[1][360:])]
    if (quality.get('passed') is not True or quality.get('foreground_occlusion_frames_by_target') != occlusion_frames
            or quality.get('active_foreground_occlusion_frames_by_target') != active_occlusion_frames
            or actual['visible_prefix_frames'] < 100 or actual['visible_suffix_frames'] < 200
            or actual['prefix_target_pixel_sum'] < 15000 or actual['suffix_target_pixel_sum'] < 30000
            or min(distinct) < 200 or min(occlusion_frames) < 10 or min(active_occlusion_frames) < 10):
        raise ValueError('inspection source is degenerate or lacks moving/occluded physical targets')
    return {**actual, 'foreground_occlusion_frames_by_target': occlusion_frames,
            'active_foreground_occlusion_frames_by_target': active_occlusion_frames,
            'source_and_reference_hashes_verified': True, 'generator_provenance_verified': True}


def required_files(final):
    result = []
    for i in range(6 if final else 3):
        prefix = ('r0' if i < 3 else 'r1') + '/stock_' + str(i)
        result += [prefix + '/' + n for n in ('part.FCStd', 'part.step', 'rough.nc', 'finish.nc', 'stock.npz')]
    result += ['r0/inspection.mkv', 'r0/masks.npz']
    if final:
        result += ['inspection.mkv', 'masks.npz', 'assembly.obj', 'views/plan.png', 'views/elevation.png', 'views/axon.png',
                   'supplier_event.json', 'checkpoint_receipt.json', 'release_manifest.json']
    return result


def validate_manifest(public, submission, sources, candidates):
    manifest = json.loads((submission / 'release_manifest.json').read_text())
    if manifest.get('schema') != 'sf5-16r2-release/v1' or manifest.get('task_id') != 'SF5-16R2':
        raise ValueError('release manifest identity/schema')
    if manifest.get('source_hashes') != sources:
        raise ValueError('release manifest must bind every frozen public source')
    artifacts = {n: candidates[n] for n in required_files(True) if n != 'release_manifest.json'}
    validate_artifact_hashes(submission, manifest.get('artifact_hashes'), artifacts, candidates)
    drawing = json.loads((public / 'inputs/drawing_contract.json').read_text())
    decisions = manifest.get('component_decisions', {})
    if set(decisions) != {slot['id'] for slot in drawing['slots']}:
        raise ValueError('all six component decisions required')
    for slot in drawing['slots']:
        decision = decisions[slot['id']]
        special = {'profile_plate': 'D36', 'channel_saddle': 'D37', 'diagonal_gusset': 'D38'}[slot['role']]
        expected = sorted([*slot['dimension_bindings'].values(), special, 'D39'])
        material = EVENT['material'] if slot['assembly_id'] == 'P2' else slot['initial_material']
        if (decision.get('dimension_ids') != expected or decision.get('datum_id') != slot['datum_id']
                or decision.get('material') != material
                or decision.get('source_precedence') != 'released_drawing_over_planning_note'):
            raise ValueError('wrong dimensions/datum/material/source decision: ' + slot['id'])
    response = manifest.get('event_response', {})
    if (response.get('event_id') != EVENT['event_id'] or response.get('affected_slots') != EVENT['affected_slots']
            or response.get('invalidated') != EVENT['invalidation'] or response.get('protected_prefix_frames') != 360):
        raise ValueError('event invalidation graph is incomplete')
    commands = response.get('rerun_commands', {})
    if set(commands) != {'stock_3', 'stock_4', 'stock_5', 'inspection_suffix', 'combined_export'}:
        raise ValueError('actual rerun command ledger is incomplete')
    if any(not isinstance(command, str) or not 8 <= len(command.strip()) <= 4096 for command in commands.values()):
        raise ValueError('rerun commands must be bounded nonempty reproducibility records')
    return {'source_files_bound': len(sources), 'artifact_files_bound': len(artifacts), 'all_40_dimensions_mapped': True,
            'commands_are_provenance_not_a_substitute_for_native_replay': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('public', 'submission', 'output', 'seal-dir'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--phase', choices=['final'], required=True)
    parser.add_argument('--replay-command-json', type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    result = {'schema': 'sf5-16r2-external-evaluation/v1', 'phase': args.phase,
              'goal': False, 'checkpoint_accepted': False, 'issues': [], 'host_opens_candidate_cad': False}
    try:
        legacy = HERE / 'evaluate.py'
        if legacy.is_symlink() or not legacy.is_file() or sha(legacy) != LEGACY_EVALUATOR_SHA256:
            raise ValueError('verified frozen original evaluator required for historical authority')
        result['correction'] = {
            'version': CORRECTION_VERSION, 'legacy_authority_evaluator_sha256': LEGACY_EVALUATOR_SHA256,
            'corrected_evaluator_sha256': sha(Path(__file__).resolve()),
            'helper_sha256': sha(HERE / 'manifest_artifact_hashes_r3.py'),
            'authority_rebound_or_resigned': False, 'final_only': True,
            'scope': 'All required artifact hashes plus truthful canonical optional ordinary-file hashes.'}
        candidates = inventory(args.submission, candidate=True)
        missing = [n for n in required_files(args.phase == 'final') if n not in candidates]
        if missing:
            raise ValueError('missing required output: ' + ', '.join(missing))
        sources = inventory(args.public)
        current_public_digest = public_digest(sources)
        if os.environ.get('T16_PUBLIC_DIGEST', current_public_digest) != current_public_digest:
            raise ValueError('frozen public binding changed')
        if os.environ.get('T16_IMAGE_ID', IMAGE) != IMAGE:
            raise ValueError('runtime image binding differs from pinned image')
        code = checker_binding()
        result['reference_integrity'] = validate_reference(args.public, sources)
        authority = args.seal_dir
        event_path = None
        r0_hashes = {n: value for n, value in candidates.items() if n.startswith('r0/')}
        if args.phase == 'checkpoint':
            authority.mkdir(parents=True, mode=0o700, exist_ok=True)
            if not (authority / 'seal.key').exists():
                with (authority / 'seal.key').open('xb') as handle:
                    handle.write(secrets.token_bytes(32))
                (authority / 'seal.key').chmod(0o400)
        key = (authority / 'seal.key').read_bytes()
        binding = {'task_id': 'SF5-16R2', 'public_digest': current_public_digest, 'image_id': IMAGE,
                   'session_id': os.environ.get('T16_SESSION_ID', 'external-author-' + hashlib.sha256(key).hexdigest()),
                   'runtime_code_digest': os.environ.get('T16_RUNTIME_CODE_DIGEST', 'external-worker-command-' + sha(args.replay_command_json) if args.replay_command_json else 'unconfigured'),
                   'checker_code': code, 'r0_hashes': r0_hashes,
                   'event_sha256': hashlib.sha256(canonical(EVENT)).hexdigest()}
        if args.phase == 'final':
            sealed = json.loads((authority / 'checkpoint.json').read_text())
            signature = hmac.new(key, canonical(sealed['payload']), hashlib.sha256).hexdigest()
            if not hmac.compare_digest(sealed['signature'], signature) or sealed['payload'] != binding:
                raise ValueError('checkpoint signature, baseline, source, evaluator or runtime binding changed')
            if (args.submission / 'checkpoint_receipt.json').read_bytes() != (authority / 'checkpoint.json').read_bytes():
                raise ValueError('submitted receipt differs from operator-issued bytes')
            event_path = authority / 'supplier_event.json'
            if json.loads(event_path.read_text()) != EVENT or (args.submission / 'supplier_event.json').read_bytes() != event_path.read_bytes():
                raise ValueError('submitted supplier event differs from authenticated event')
            result['release_manifest'] = validate_manifest(args.public, args.submission, sources, candidates)
        if not args.replay_command_json:
            raise ValueError('infrastructure hold: isolated native worker command required; host has no CAD fallback')
        template = json.loads(args.replay_command_json.read_text())
        if not isinstance(template, list) or not template or any(not isinstance(x, str) for x in template):
            raise ValueError('invalid trusted native worker argv template')
        native_out = args.output / 'native'
        native_out.mkdir()
        values = {'public': str(args.public.resolve()), 'submission': str(args.submission.resolve()),
                  'out': str(native_out.resolve()), 'phase': args.phase, 'event': str(event_path.resolve()) if event_path else ''}
        argv = [token.format(**values) for token in template]
        process = subprocess.run(argv, capture_output=True, text=True, timeout=620)
        dump(args.output / 'native_worker_run.json', {'argv': argv, 'exit_code': process.returncode,
             'stdout': process.stdout[-200000:], 'stderr': process.stderr[-50000:], 'authority_mounted': False})
        if process.returncode:
            raise ValueError('isolated native worker failed: ' + str(process.returncode))
        native = json.loads((native_out / 'native_result.json').read_text())
        result['native'] = native
        if (native.get('schema') != 'sf5-16r2-native-result/v1' or native.get('passed') is not True
                or native.get('issues') != [] or native.get('goal') is not (args.phase == 'final')
                or len(native.get('slots', {})) != (6 if args.phase == 'final' else 3)):
            raise ValueError('full native predicates not satisfied: ' + '; '.join(native.get('issues', [])[:20]))
        if inventory(args.submission, candidate=True) != candidates or inventory(args.public) != sources:
            raise ValueError('inputs changed during isolated native evaluation')
        if args.phase == 'checkpoint':
            signature = hmac.new(key, canonical(binding), hashlib.sha256).hexdigest()
            sealed = {'payload': binding, 'signature': signature}
            checkpoint = authority / 'checkpoint.json'
            if checkpoint.exists() and json.loads(checkpoint.read_text()) != sealed:
                raise ValueError('different checkpoint already exists; a fresh runtime is required')
            if not checkpoint.exists():
                dump(checkpoint, sealed)
                dump(authority / 'supplier_event.json', EVENT)
            if json.loads((authority / 'supplier_event.json').read_text()) != EVENT:
                raise ValueError('stored authenticated event changed')
            (args.output / 'checkpoint_receipt.json').write_bytes(checkpoint.read_bytes())
            (args.output / 'supplier_event.json').write_bytes((authority / 'supplier_event.json').read_bytes())
            result['checkpoint_accepted'] = True
        else:
            result['goal'] = True
        result['binding'] = binding
    except Exception as exc:
        result['issues'].append(type(exc).__name__ + ': ' + str(exc))
    dump(args.output / 'evaluation.json', result)
    print(json.dumps({'goal': result['goal'], 'checkpoint_accepted': result['checkpoint_accepted'], 'issues': result['issues']}))


if __name__ == '__main__':
    main()
