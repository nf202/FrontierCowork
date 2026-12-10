"""NON-NATIVE unit tests of transaction boundaries using explicit mock workers.

These tests establish no engineering feasibility or independent review gate.
All writes occur in a fresh disposable test-owned temporary directory.
"""
import hashlib
import importlib.util
import json
import pathlib
import shutil
import tempfile
import unittest
import subprocess
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from resource_ledger import Ledger, INPUTS, STOCK_OUTPUTS, CHECKS, binding_for, input_hashes, sha

V2 = pathlib.Path(__file__).resolve().parents[1]
V1_WITNESS = V2.parent / 'evidence/author_r2/witness'


def write(path, value): path.write_text(json.dumps(value, sort_keys=True) + '\n')


class Transactions(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='task09-ledger-unit-')
        self.root = pathlib.Path(self.temp.name)
        self.revision = self.root / 'submission/r0'; self.revision.mkdir(parents=True)
        for name in INPUTS: shutil.copy2(V1_WITNESS / 'r0' / name, self.revision / name)
        self.authority = self.root / 'authority'
        self.binding = binding_for(V2 / 'public', 'unit-session-not-native',
                                   'sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8', 'a'*64)
        self.ledger = Ledger(self.authority, self.binding, create=True)

    def tearDown(self): self.temp.cleanup()

    def allocate(self): return self.ledger.allocate_blank('r0')['payload']['blank_id']

    def usage(self):
        with self.ledger._lock(): return self.ledger._state(self.ledger._read())['usage']

    def mock_worker(self, success=True, zero=False, collision=False, gouge=False, media_ok=True):
        # Deliberately fabricated unit fixtures, never native evidence.
        out = self.root / ('MOCK_WORKER_' + str(len(list(self.root.glob('MOCK_WORKER_*')))))
        out.mkdir()
        for name in STOCK_OUTPUTS: (out/name).write_text('NON-NATIVE TEST MOCK ' + name)
        volume = 82*58*18
        geometry = {'native':True,'issues':['fixture sweep intersects clamp'] if collision else [],
                    'stock':{'initial_volume_mm3':volume,'stages':{n:{'material_removed_mm3':0 if zero else 1,
                    'before_volume_mm3':volume,'result_volume_mm3':volume if zero else volume-1} for n in ('rough','finish')}}}
        write(out/'geometry_stock.json',geometry)
        goal = {'native':True,'passed':success,'issues':[], 'collision_gouge_safety':{'complete':True,'gouge':gouge}}
        write(out/'goal_check.json',goal)
        outputs = {p.name:sha(p) for p in out.iterdir() if p.name!='goal_check.json'}
        result = {'native':True,'stage':'r0','passed':success,'issues':[], 'input_hashes':input_hashes(self.revision),
                  'outputs':outputs,'submitted_artifact_check':{k:media_ok for k in CHECKS},'UNIT_TEST_MOCK_NOT_NATIVE':True}
        write(out/'result.json',result)
        return out

    def path(self, blank, **outcome):
        start=self.ledger.begin_path('r0',blank,self.revision)
        out=self.mock_worker(**outcome)
        result=self.ledger.finish_path(start['payload']['attempt_id'],out)
        if result['accepted']:
            native=self.revision/'native'; native.mkdir(exist_ok=True)
            for name in result['publish_files']: shutil.copy2(out/name,native/name)
        return start,result

    def test_full_checkpoint_release_boundary(self):
        blank=self.allocate()
        with self.assertRaisesRegex(ValueError,'no charged successful export'):
            self.ledger.verify_submission(self.revision.parent,'checkpoint')
        _,path=self.path(blank); self.assertTrue(path['accepted'])
        start=self.ledger.begin_export('r0',blank,self.revision)
        self.assertEqual(self.usage()['export_attempts_used'],1)
        done=self.ledger.finish_export(start['payload']['attempt_id'],self.mock_worker())
        self.assertTrue(done['accepted'])
        check=self.ledger.verify_submission(self.revision.parent,'checkpoint')
        self.assertEqual(check['usage'],{'stock_blanks_used':1,'path_runs_used':1,'export_attempts_used':1})
        with self.assertRaises(ValueError): self.ledger.finish_export(start['payload']['attempt_id'],self.mock_worker())
        (self.revision/'masks.csv').write_text('tampered draft')
        with self.assertRaisesRegex(ValueError,'released inputs'):
            self.ledger.verify_submission(self.revision.parent,'checkpoint')

    def test_blank_cap_denial_does_not_append(self):
        self.allocate(); self.allocate(); before=self.ledger.log.read_bytes()
        with self.assertRaisesRegex(ValueError,'resource exhausted'): self.allocate()
        self.assertEqual(before,self.ledger.log.read_bytes())

    def test_failed_exports_stay_charged_and_cap(self):
        blank=self.allocate(); self.path(blank)
        for _ in range(2):
            start=self.ledger.begin_export('r0',blank,self.revision)
            result=self.ledger.finish_export(start['payload']['attempt_id'],self.mock_worker(media_ok=False))
            self.assertEqual(result['blank_status'],'export_failed')
        self.assertEqual(self.usage()['export_attempts_used'],2)
        before=self.ledger.log.read_bytes()
        with self.assertRaisesRegex(ValueError,'resource exhausted'): self.ledger.begin_export('r0',blank,self.revision)
        self.assertEqual(before,self.ledger.log.read_bytes())

    def test_collision_and_gouge_scrap(self):
        for kind in ('collision','gouge'):
            blank=self.allocate()
            (self.revision/'rough.ngc').write_text((self.revision/'rough.ngc').read_text()+'\n; '+kind+'\n')
            start,result=self.path(blank,success=False,**{kind:True})
            self.assertEqual(result['blank_status'],'scrapped')
            with self.assertRaises(ValueError): self.ledger.begin_path('r0',blank,self.revision)
        self.assertEqual(self.usage()['path_runs_used'],2)

    def test_zero_cut_retry_and_path_cap(self):
        blank=self.allocate()
        for i in range(3):
            (self.revision/'rough.ngc').write_text((self.revision/'rough.ngc').read_text()+'\n; changed '+str(i)+'\n')
            start,result=self.path(blank,success=False,zero=True)
            self.assertEqual(result['blank_status'],'retryable_zero_cut')
        self.assertEqual(self.usage()['path_runs_used'],3)
        with self.assertRaisesRegex(ValueError,'resource exhausted'): self.ledger.begin_path('r0',blank,self.revision)

    def test_exact_repeat_is_free_rejection(self):
        blank=self.allocate(); self.path(blank,success=False,zero=True)
        before=self.ledger.log.read_bytes()
        # Changing media cannot replay the same manufacturing inputs for free.
        (self.revision/'masks.csv').write_text((self.revision/'masks.csv').read_text()+'\n')
        with self.assertRaisesRegex(ValueError,'exact action replay'): self.ledger.begin_path('r0',blank,self.revision)
        self.assertEqual(before,self.ledger.log.read_bytes())
        # A different, valid CAD archive still cannot stand in for changed NC.
        shutil.copy2(V1_WITNESS/'r1/workpiece.FCStd',self.revision/'workpiece.FCStd')
        with self.assertRaisesRegex(ValueError,'requires changed NC'): self.ledger.begin_path('r0',blank,self.revision)
        self.assertEqual(before,self.ledger.log.read_bytes())

    def test_prevalidation_free_and_infrastructure_charged(self):
        blank=self.allocate(); original=(self.revision/'rough.ngc').read_text()
        (self.revision/'rough.ngc').write_text('G20\nG91\nM30\n')
        before=self.ledger.log.read_bytes()
        with self.assertRaises(ValueError): self.ledger.begin_path('r0',blank,self.revision)
        self.assertEqual(before,self.ledger.log.read_bytes())
        (self.revision/'rough.ngc').write_text(original)
        start=self.ledger.begin_path('r0',blank,self.revision)
        with self.assertRaisesRegex(ValueError,'unresolved'):
            self.ledger.verify_submission(self.revision.parent,'checkpoint')
        done=self.ledger.finish_path(start['payload']['attempt_id'],self.root/'absent','runtime unavailable')
        self.assertEqual(done['blank_status'],'HOLD'); self.assertEqual(self.usage()['path_runs_used'],1)
        with self.assertRaises(ValueError): self.ledger.begin_path('r0',blank,self.revision)

    def test_signed_chain_tamper_tail_and_session(self):
        original=self.ledger.log.read_bytes(); self.allocate()
        self.ledger.log.write_bytes(original)
        with self.assertRaisesRegex(ValueError,'truncated/replayed'): Ledger(self.authority,self.binding)

    def test_wrong_session_and_stage(self):
        with self.assertRaisesRegex(ValueError,'binding'):
            Ledger(self.authority,dict(self.binding,session_id='different-session'))
        with self.assertRaises(Exception): self.ledger.allocate_blank('r1')
        self.assertEqual(self.usage()['stock_blanks_used'],0)

    def test_evaluator_requires_fixed_worker_no_host_native_fallback(self):
        output=self.root/'grading'
        args=[sys.executable,'-B',str(V2/'operator/evaluate.py'),'--public',str(V2/'public'),
              '--submission',str(self.revision.parent),'--output',str(output),'--seal-dir',str(self.authority)]
        missing=subprocess.run(args,capture_output=True,text=True)
        self.assertEqual(missing.returncode,2)
        self.assertIn('--replay-command-json',missing.stderr)
        template=self.root/'invalid_worker.json'; write(template,['echo','not an authorized worker'])
        invalid=subprocess.run(args+['--replay-command-json',str(template)],capture_output=True,text=True)
        self.assertEqual(invalid.returncode,0)
        result=json.loads((output/'evaluation.json').read_text())
        self.assertFalse(result['goal']); self.assertIn('fixed minimal-worker contract',result['issues'][0])


if __name__=='__main__': unittest.main(verbosity=2)
