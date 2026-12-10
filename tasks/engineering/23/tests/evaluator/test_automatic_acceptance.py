"""Pure host tests plus real subprocess checker counterexamples; no Docker."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import random
import resource
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

import evaluate
import harbor_adapter
import regression_semantics as sem
import release_evidence as release

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / 'solution/reference/tests/regression.py'
FIXTURES = Path(__file__).with_name('fixtures')
HASHES = {name: hashlib.sha256(name.encode()).hexdigest() for name in evaluate.ARTIFACTS}


def host_invoke(script, *, fault=None, where=None):
    def invoke(mode, config, inputs, deadline, ordinal):
        with tempfile.TemporaryDirectory(prefix='semantic-host-') as temporary:
            root = Path(temporary)
            paths = {}
            for key, content in inputs.items():
                paths[key] = root / (key + '.jsonl')
                paths[key].write_bytes(content)
            api, width, maximum = config
            command = [sys.executable, '-I', str(script), '--width', str(width)]
            if mode == 'control':
                # Real host startup/read/parse control; the production probe
                # additionally asserts Linux UID/GID/groups and exact limits.
                command = [sys.executable, '-I', '-c',
                           'import json,sys; [json.loads(line) for p in sys.argv[1:] for line in open(p)]; print("host control")',
                           *map(str, paths.values())]
            elif mode == 'rows':
                command += ['--rows', str(paths['rows']), '--api', str(api), '--max-bytes', str(maximum)]
            else:
                command += ['--capture', str(paths['capture']), '--records', str(paths['records'])]
            environment = dict(os.environ)
            if fault is not None:
                environment.update(FAULT_MODE=fault, FAULT_WHERE=where)
            def limits():
                resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
                resource.setrlimit(resource.RLIMIT_CPU, (3, 3))
            try:
                result = subprocess.run(command, capture_output=True, timeout=min(5, deadline-time.monotonic()),
                                        cwd=root, env=environment, preexec_fn=limits)
            except subprocess.TimeoutExpired:
                return dict(returncode=-9, timed_out=True, capacity_exceeded=False)
            return dict(returncode=result.returncode, timed_out=False, capacity_exceeded=False,
                        output_sha256=hashlib.sha256(result.stdout+result.stderr).hexdigest())
    return invoke


class SemanticTests(unittest.TestCase):
    def test_all_trusted_counterfactuals_have_actual_semantic_effect(self):
        with tempfile.TemporaryDirectory() as temporary:
            work = Path(temporary)
            for config in sem.CONFIGS:
                for seed in (1, 17, 92374):
                    with self.subTest(config=config, seed=seed):
                        rows = sem.make_trace(seed, *config)
                        sem.validate_trace(rows, config, work, valid=True)
                        for family in sem.NATIVE_FAULTS:
                            sem.validate_trace(sem.mutate(rows, family, random.Random(seed)), config, work, valid=False)

    def test_real_reference_checker_passes_complete_randomized_campaign(self):
        with tempfile.TemporaryDirectory() as temporary:
            result = sem.run_campaign(host_invoke(REFERENCE), Path(temporary), HASHES, seed=923712)
            self.assertIs(result['passed'], True)
            self.assertEqual(len(result['cases']), 90)
            self.assertEqual(result['source_sha256'], HASHES)
            self.assertEqual(sum(c['expected_accept'] for c in result['cases']), 12)

    def test_vacuum_forged_report_and_local_hardcode_are_rejected(self):
        for name in ('vacuum_regression.py', 'forged_report_regression.py', 'local_hardcode_regression.py'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temporary:
                with self.assertRaises(sem.SemanticFailure):
                    sem.run_campaign(host_invoke(FIXTURES/name), Path(temporary), HASHES, seed=71)
                report = json.loads((Path(temporary)/'regression_semantics.json').read_text())
                self.assertFalse(report['passed'])
                self.assertFalse(report['cases'][-1]['expected_accept'])
                self.assertEqual(report['cases'][-1]['execution']['returncode'], 0)

    def test_reject_everything_cannot_pass_positive_control(self):
        with tempfile.TemporaryDirectory() as temporary, self.assertRaises(sem.SemanticFailure):
            sem.run_campaign(lambda mode,*a: {'returncode': 0 if mode=='control' else 1}, Path(temporary), HASHES, seed=2)

    def test_legal_uppercase_hex_does_not_tighten_original_codec_semantics(self):
        with tempfile.TemporaryDirectory() as temporary:
            rows = sem.make_trace(113, 2, 64, 47)
            expected = sem.validate_trace(rows, (2,64,47), Path(temporary), valid=True)
            for record in expected['records']:
                record['payload_hex'] = record['payload_hex'].upper()
            result = host_invoke(REFERENCE)('codec', (2,64,47),
                {'capture': sem.capture_bytes(rows), 'records': sem.encoded(expected)}, time.monotonic()+5, 0)
            self.assertEqual(result['returncode'], 0)

    def test_non_protocol_status_and_self_resource_exhaustion_are_candidate_failures(self):
        for failure in ({'returncode': 2}, {'returncode': 17}, {'returncode': -11},
                        {'returncode': -9}, {'returncode': 1, 'timed_out': True},
                        {'returncode': 1, 'capacity_exceeded': True}):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as temporary:
                with self.assertRaises(sem.SemanticFailure):
                    sem.run_campaign(lambda mode,*a: {'returncode':0} if mode=='control' else failure,
                                     Path(temporary), HASHES, seed=9)

    def test_real_exit2_exit17_segfault_wall_and_cpu_defects_on_both_sides(self):
        for fault in ('exit2', 'exit17', 'segv', 'wall', 'cpu'):
            for where in ('positive', 'negative'):
                with self.subTest(fault=fault, where=where), tempfile.TemporaryDirectory() as temporary:
                    with self.assertRaises(sem.SemanticFailure):
                        sem.run_campaign(host_invoke(FIXTURES/'wrong_rejection_regression.py', fault=fault, where=where),
                                         Path(temporary), HASHES, seed=47)
                    report = json.loads((Path(temporary)/'regression_semantics.json').read_text())
                    self.assertFalse(report['passed'])
                    self.assertEqual(report['cases'][-1]['expected_accept'], where=='positive')
                    execution = report['cases'][-1]['execution']
                    if fault.startswith('exit'):
                        self.assertEqual(execution['returncode'], int(fault[4:]))
                    elif fault == 'segv':
                        self.assertEqual(execution['returncode'], -11)
                    elif fault == 'wall':
                        self.assertIs(execution['timed_out'], True)
                        self.assertEqual(execution['returncode'], -9)
                    elif fault == 'cpu':
                        self.assertFalse(execution['timed_out'])
                        self.assertIn(execution['returncode'], (-9, -24))
                    print(json.dumps(dict(host_counterexample=fault, side=where, execution=execution,
                        input_sha256=report['cases'][-1]['input_sha256'], classification='candidate_failure',
                        trusted_host_controls=report['controls']), sort_keys=True))

    def test_unavailable_trusted_runtime_control_is_infrastructure_invalid(self):
        with tempfile.TemporaryDirectory() as temporary, self.assertRaises(sem.SemanticInfrastructure):
            sem.run_campaign(lambda *a: {'returncode': 17}, Path(temporary), HASHES, seed=9)

    def test_shared_wall_budget_is_candidate_failure_when_control_remains_healthy(self):
        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(sem.time, 'monotonic',
                side_effect=[0, 0, 0, 91, 91]), self.assertRaises(sem.SemanticFailure):
            sem.run_campaign(lambda *a: {'returncode': 0}, Path(temporary), HASHES, seed=9)

    def test_seed_changes_data_and_mutation_positions(self):
        self.assertNotEqual(sem.rows_bytes(sem.make_trace(1, 2, 64, 47)),
                            sem.rows_bytes(sem.make_trace(2, 2, 64, 47)))


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.details = dict(native=[{'scoreboard': {'passed': True}} for _ in range(4)],
                            codec={'passed': True, 'sandbox_isolated': True}, regression={'returncode': 0},
                            regression_semantics=dict(passed=True, campaign=sem.CAMPAIGN, source_sha256=HASHES,
                                configurations=[list(c) for c in sem.CONFIGS],
                                detected_native_faults=list(sem.NATIVE_FAULTS), detected_codec_faults=list(sem.CODEC_FAULTS)))
        self.details['native'][-1]['execution'] = {'native': {'synthesis_preservation': 'proved'}}

    def check(self, document, *, details=None, prose='Arbitrary unscored prose.\n'):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)/'release.md'
            path.write_text(prose+'```capturelink-release-v1\n'+json.dumps(document)+'\n```\n')
            return release.check_release(path, HASHES, self.details if details is None else details)

    def test_exact_evidence_is_bound_to_all_four_artifacts(self):
        result = self.check(release.expected_document(HASHES))
        self.assertIs(result['passed'], True)
        self.assertEqual(result['candidate_sha256'], HASHES)

    def test_real_reference_note_binds_current_full_source_bytes(self):
        root = ROOT/'solution/reference'
        hashes = {name: hashlib.sha256((root/name).read_bytes()).hexdigest() for name in evaluate.ARTIFACTS}
        details = deepcopy(self.details)
        details['regression_semantics']['source_sha256'] = hashes
        result = release.check_release(root/'release.md', hashes, details)
        self.assertEqual(result['candidate_sha256'], hashes)

    def test_stale_full_source_hash_is_not_accepted(self):
        doc = release.expected_document(HASHES)
        doc['source_sha256']['tests/regression.py'] = '0'*64
        with self.assertRaises(release.ReleaseFailure):
            self.check(doc)

    def test_false_physical_signoff_and_wrong_claims_are_rejected(self):
        for key, value in (('physical_signoff', True), ('native_protocol', False),
                           ('synthesis_preservation', 'unknown'), ('regression_semantic_faults', []),
                           ('native_protocol', 1), ('physical_signoff', 0)):
            with self.subTest(key=key, value=value):
                doc = release.expected_document(HASHES)
                doc['claims'][key] = value
                with self.assertRaises(release.ReleaseFailure): self.check(doc)

    def test_known_limitations_cannot_claim_source_chain_closure(self):
        doc = release.expected_document(HASHES)
        doc['known_limitations'].remove('yosys_source_provenance_not_closed')
        with self.assertRaises(release.ReleaseFailure): self.check(doc)

    def test_claims_do_not_replace_missing_or_failed_actual_campaign(self):
        for key in ('native', 'codec', 'regression', 'regression_semantics'):
            with self.subTest(key=key):
                details = deepcopy(self.details)
                details.pop(key)
                with self.assertRaises(release.ReleaseInfrastructure):
                    self.check(release.expected_document(HASHES), details=details)

    def test_duplicate_structured_keys_are_rejected(self):
        with self.assertRaises(ValueError): release.unique_object([('schema', 1), ('schema', 1)])

    def test_prose_has_no_editorial_scoring(self):
        self.assertEqual(self.check(release.expected_document(HASHES), prose=''),
                         self.check(release.expected_document(HASHES), prose='A completely different narrative.\n'))


class ResultTests(unittest.TestCase):
    def test_real_default_loop_bounded_timeout_is_candidate_failure(self):
        # Same real supervisor, reduced test allocation only; production remains
        # unchanged at450 seconds and is not exercised for450 seconds in a unit.
        with tempfile.TemporaryDirectory() as temporary:
            result = evaluate.run_logged([sys.executable, '-I', '-c', 'import time; time.sleep(10)'],
                cwd=temporary, env=dict(os.environ), log=Path(temporary)/'loop.log', timeout=0.1,
                preexec_fn=None, cleanup=lambda: None, limit_bytes=1024)
            self.assertTrue(result['timed_out'])
            with self.assertRaises(evaluate.CandidateFailure):
                evaluate.check_default_regression(result)
            print(json.dumps(dict(host_default_loop=result, classification='candidate_failure',
                                  unit_timeout_seconds=0.1, production_timeout_seconds=450), sort_keys=True))

    def test_default_regression_self_timeout_capacity_or_signal_is_candidate_zero(self):
        for result in ({'returncode': -9, 'timed_out': True},
                       {'returncode': -9, 'capacity_exceeded': True}, {'returncode': -11}, {'returncode':17}):
            with self.subTest(result=result), self.assertRaises(evaluate.CandidateFailure):
                evaluate.check_default_regression(result)

    def test_forged_inconsistent_and_pending_results_never_publish_reward(self):
        for report, status in (({'evaluation_status':'pending','score':None}, 3),
                               ({'evaluation_status':'scored','score':True,'strict_pass':True}, 0),
                               ({'evaluation_status':'scored','score':1.0,'strict_pass':False}, 0),
                               ({'evaluation_status':'scored','score':1.0,'strict_pass':True}, 1),
                               ({'evaluation_status':'invalid','score':None}, 0)):
            with self.subTest(report=report), self.assertRaises(RuntimeError):
                harbor_adapter.validate_result(report, status)

    def test_machine_result_is_only_one_zero_or_invalid_125(self):
        for fault, expected in ((None, 0), (evaluate.CandidateFailure('real defect'), 1),
                                (sem.SemanticFailure('no detection'), 1),
                                (release.ReleaseFailure('stale source'), 1),
                                (sem.SemanticInfrastructure('no runtime'), 125)):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as temporary:
                out = Path(temporary)/'report.json'
                args = ['evaluate.py', '--candidate', temporary, '--output', str(out), '--work', temporary]
                with mock.patch.object(sys, 'argv', args), mock.patch.object(evaluate, 'evaluate', side_effect=fault,
                                                                 return_value={'submitted_sha256': HASHES}):
                    self.assertEqual(evaluate.main(), expected)
                report = json.loads(out.read_text())
                self.assertNotEqual(report['evaluation_status'], 'pending')
                self.assertEqual(report['score'], 1.0 if expected == 0 else 0.0 if expected == 1 else None)


if __name__ == '__main__':
    unittest.main()
