#!/usr/bin/env python3
"""Host-only authority/baseline gate tests; no Docker, real session or native CAD."""
import hashlib
import hmac
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import private_author_flow as flow


class CheckpointGate(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='task16-private-gate-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.authority = self.root/'operator/authority'
        self.authority.mkdir(parents=True)
        self.event = self.root/'event';self.event.mkdir()
        self.candidate = self.root/'submission/output'
        (self.candidate/'r0').mkdir(parents=True)
        (self.candidate/'r0/small.txt').write_bytes(b'not real geometry, tiny authority fixture')
        self.baseline = flow.evaluate.inventory(self.candidate, candidate=True)
        self.key = b'unit fixture, not live authority'
        (self.authority/'seal.key').write_bytes(self.key)
        self.state = {'baseline': self.baseline, 'binding': {'session': 'a'*32,
                      'public_digest': 'b'*64, 'runtime_code': []}}
        self.payload = {'r0_hashes': self.baseline, 'session_id': 'a'*32,
                        'public_digest': 'b'*64, 'image_id': flow.IMAGE,
                        'runtime_code_digest': hashlib.sha256(flow.evaluate.canonical([])).hexdigest(),
                        'checker_code': {}}
        self.receipt = {'payload': self.payload,
                        'signature': hmac.new(self.key, flow.evaluate.canonical(self.payload), hashlib.sha256).hexdigest()}
        receipt = json.dumps(self.receipt).encode()
        (self.authority/'checkpoint.json').write_bytes(receipt)
        (self.event/'checkpoint_receipt.json').write_bytes(receipt)
        event = json.dumps(flow.evaluate.EVENT).encode()
        (self.authority/'supplier_event.json').write_bytes(event)
        (self.event/'supplier_event.json').write_bytes(event)
        self.result = self.root/'operator/checkpoint-test/grading/evaluation.json'
        self.result.parent.mkdir(parents=True)
        self.result.write_text(json.dumps({'checkpoint_accepted': True, 'goal': False,
                                         'issues': [], 'binding': self.payload}))
        self.session = {'event_root': str(self.event)}

    def gate(self):
        with patch.object(flow.evaluate, 'checker_binding', return_value={}):
            return flow.accepted_checkpoint(self.root, self.session, self.state, self.candidate)

    def test_genuine_unit_receipt_and_actual_acceptance_evidence(self):
        _, _, evidence = self.gate()
        self.assertEqual(evidence['accepted_evaluations'], [str(self.result)])

    def test_receipt_rewrite_rejected(self):
        (self.event/'checkpoint_receipt.json').write_text('{}')
        with self.assertRaises(ValueError): self.gate()

    def test_bad_signature_rejected(self):
        self.receipt['signature'] = '0'*64
        raw = json.dumps(self.receipt)
        (self.authority/'checkpoint.json').write_text(raw)
        (self.event/'checkpoint_receipt.json').write_text(raw)
        with self.assertRaises(ValueError): self.gate()

    def test_baseline_mutation_rejected(self):
        (self.candidate/'r0/small.txt').write_bytes(b'changed')
        with self.assertRaises(ValueError): self.gate()

    def test_preexisting_suffix_rejected(self):
        (self.candidate/'prospective-p2.txt').write_bytes(b'not an accepted baseline')
        with self.assertRaises(ValueError): self.gate()

    def test_missing_actual_checkpoint_evidence_rejected(self):
        self.result.unlink()
        with self.assertRaises(ValueError): self.gate()

    def test_failing_actual_checkpoint_evidence_rejected(self):
        value = json.loads(self.result.read_text());value['issues'] = ['real engineering failed']
        self.result.write_text(json.dumps(value))
        with self.assertRaises(ValueError): self.gate()

    def test_event_mutation_rejected(self):
        (self.event/'supplier_event.json').write_text('{}')
        with self.assertRaises(ValueError): self.gate()

    def test_private_runtime_binding_mutation_rejected(self):
        self.state['binding']['runtime_code'] = [{'changed': True}]
        with self.assertRaises(ValueError): self.gate()

    def test_applied_pause_then_client_timeout_attempts_restore(self):
        calls=[]
        def checked(argv,timeout):
            calls.append(argv)
            if argv[0]=='pause':raise TimeoutError('applied but response timed out')
        with self.assertRaises(TimeoutError):
            with flow.paused_participant(SimpleNamespace(checked=checked),{'container':'owned-fixture'},self.root):
                self.fail('body must not execute after failed pause client')
        self.assertEqual(calls,[['pause','owned-fixture'],['unpause','owned-fixture']])
        evidence=json.loads((self.root/'participant_pause_lifecycle.json').read_text())
        self.assertTrue(evidence['unpause_confirmed'])
        self.assertIn('pause_error',evidence)

    def test_unpause_failure_is_preserved_and_blocks(self):
        def checked(argv,timeout):
            if argv[0]=='unpause':raise TimeoutError('unpause outcome unknown')
        with self.assertRaisesRegex(RuntimeError,'restoration unproven'):
            with flow.paused_participant(SimpleNamespace(checked=checked),{'container':'owned-fixture'},self.root):
                pass
        evidence=json.loads((self.root/'participant_pause_lifecycle.json').read_text())
        self.assertTrue(evidence['pause_confirmed'])
        self.assertFalse(evidence['unpause_confirmed'])
        self.assertIn('unpause_error',evidence)


if __name__ == '__main__':
    unittest.main(verbosity=2)
