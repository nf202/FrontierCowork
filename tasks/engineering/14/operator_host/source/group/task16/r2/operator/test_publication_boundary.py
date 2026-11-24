#!/usr/bin/env python3
"""Host-only publication ordering regressions; no native run or media claim."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import evaluate
import publish_media


class PublicationBoundary(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='task16-publication-test-')
        self.addCleanup(self.temporary.cleanup)
        base = Path(self.temporary.name).resolve()
        self.root, self.author = base/'task', base/'author'
        self.public = self.root/'public'
        self.source = self.author/'source/inspection_source.mkv'
        self.reference = self.author/'reference'
        self.reference.mkdir(parents=True)
        self.source.parent.mkdir()
        self.source.write_bytes(b'unit fixture, not actual media')
        (self.reference/'inspection_truth.npz').write_bytes(b'unit fixture, not an NPZ')
        elf = bytearray(32)
        elf[:6] = b'\x7fELF\x02\x01'
        elf[18:20] = (183).to_bytes(2, 'little')
        (self.reference/'raster_author_kernel.so').write_bytes(elf)
        for name in ('inputs/drawing_contract.json', 'inputs/inspection_rig.json',
                     'inputs/survey_context.obj', 'tools/raster.py'):
            path = self.public/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('unit public fixture '+name)
        (self.author/'media_c_run.json').write_text(json.dumps(
            {'exit_code': 0, 'failure': None, 'container_closed': True}))
        self.metadata = {
            'schema': 'sf5-16r2-inspection-author-reference/v1',
            'source_sha256': evaluate.sha(self.source),
            'reference_sha256': evaluate.sha(self.reference/'inspection_truth.npz'),
            'frames': 900, 'fps': [30, 1], 'resolution': [640, 360],
            'new_synthetic_media': True, 'upstream_video_copied': False,
            'source_quality': {'passed': True}, 'native_image_id': evaluate.IMAGE,
            'provenance_hashes': {
                name: evaluate.sha(evaluate.HERE/name) for name in (
                    'make_inspection.py', 'make_inspection_c.py', 'raster_native.py',
                    'raster_kernel.c', 'author_construction.py', 'native/target_geometry.py')},
            'private_renderer': {
                'schema': 'sf5-16r2-private-author-c-raster/v1',
                'elf_sha256': evaluate.sha(self.reference/'raster_author_kernel.so'),
                'elf_bytes': 32, 'elf_machine': 183,
                'retained_private_elf': 'raster_author_kernel.so',
                'public_or_grader_uses_compiler': False,
                'compiler_flags': ['-O3', '-shared', '-fPIC', '-fno-fast-math', '-ffp-contract=off'],
                'compiler_version': 'fixture only', 'compiler_sha256': '0'*64}}
        self.metadata['provenance_hashes'].update({
            'public/'+name: value for name, value in evaluate.inventory(self.public).items()})
        self.save_metadata()

    def save_metadata(self):
        (self.reference/'inspection_reference.json').write_text(json.dumps(self.metadata))

    def assert_unpublished(self):
        self.assertFalse((self.public/'inputs/inspection_source.mkv').exists())
        self.assertFalse((self.root/'operator/reference/inspection_truth.npz').exists())
        self.assertFalse((self.author/'media_publication.json').exists())

    def test_invalid_provenance_writes_nothing(self):
        self.metadata['provenance_hashes']['raster_kernel.c'] = 'f'*64
        self.save_metadata()
        with self.assertRaisesRegex(ValueError, 'provenance changed'):
            publish_media.publish(self.author, self.root)
        self.assert_unpublished()
        self.assertFalse((self.root/'operator').exists())

    def test_invalid_elf_writes_nothing(self):
        (self.reference/'raster_author_kernel.so').write_bytes(b'not an ELF')
        with self.assertRaisesRegex(ValueError, 'ELF provenance'):
            publish_media.publish(self.author, self.root)
        self.assert_unpublished()

    def test_invalid_npz_writes_nothing(self):
        with self.assertRaises(evaluate.zipfile.BadZipFile):
            publish_media.publish(self.author, self.root)
        self.assert_unpublished()

    def test_all_destinations_preflight_before_source_copy(self):
        destination = self.root/'operator/reference/raster_author_kernel.so'
        destination.parent.mkdir(parents=True)
        destination.write_bytes(b'prior valid publication to preserve')
        with patch.object(publish_media, 'validate_reference', return_value={'unit_only': True}):
            with self.assertRaisesRegex(ValueError, 'preserve existing publication'):
                publish_media.publish(self.author, self.root)
        self.assertEqual(destination.read_bytes(), b'prior valid publication to preserve')
        self.assert_unpublished()

    def test_successful_copy_requires_prior_staged_validation(self):
        def validated(public, sources, *, reference_root):
            self.assert_unpublished()
            self.assertEqual(public, self.public)
            self.assertEqual(reference_root, self.reference)
            self.assertEqual(sources['inputs/inspection_source.mkv'], evaluate.sha(self.source))
            return {'unit_only': True, 'not_a_media_quality_claim': True}
        with patch.object(publish_media, 'validate_reference', side_effect=validated) as validate:
            result = publish_media.publish(self.author, self.root)
        self.assertEqual(validate.call_count, 1)
        self.assertEqual(len(result['published_files']), 4)
        self.assertFalse(result['full_task_goal'])
        self.assertEqual(evaluate.sha(self.public/'inputs/inspection_source.mkv'), evaluate.sha(self.source))


if __name__ == '__main__':
    unittest.main(verbosity=2)
