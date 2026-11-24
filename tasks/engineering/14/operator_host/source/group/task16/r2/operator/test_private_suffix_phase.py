"""Host-only unit checks; no Docker, actual candidate or signing-key reads."""
import copy
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).with_name('run_private_suffix_phase.py')
spec = importlib.util.spec_from_file_location('suffix_outer_tested', SOURCE)
outer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(outer)


class OuterTests(unittest.TestCase):
    def test_shared_deadline(self):
        with patch.object(outer.time, 'monotonic', return_value=100):
            budget = outer.Deadline()
        with patch.object(outer.time, 'monotonic', return_value=650):
            self.assertEqual(budget.remaining(100), 47)
            budget.work()
        with patch.object(outer.time, 'monotonic', return_value=655):
            with self.assertRaises(TimeoutError): budget.work()
        with patch.object(outer.time, 'monotonic', return_value=697):
            with self.assertRaises(TimeoutError): budget.remaining(1)

    def test_aggregate_includes_three_roots(self):
        with tempfile.TemporaryDirectory(prefix='task16-suffix-unit-') as tmp:
            bases = [Path(tmp)/name for name in ('session', 'flow', 'setup')]
            for i, base in enumerate(bases):
                base.mkdir(); (base/'file').write_bytes(b'x'*(i+1))
            self.assertEqual(outer.aggregate_bytes(bases, outer.Deadline()), 6)
            (bases[1]/'unexpected').symlink_to(bases[0]/'file')
            with self.assertRaises(ValueError): outer.aggregate_bytes(bases, outer.Deadline())

    def test_exact_mount_ownership(self):
        mounts = {'/work/output': ('/test/candidate', True), '/public': ('/test/public', False)}
        value = {'Name': '/'+outer.SIDECAR, 'Config': {'Labels': {'task16r2-private-author': outer.SESSION}},
                 'Mounts': [{'Type': 'bind', 'Destination': d, 'Source': s, 'RW': rw}
                            for d, (s, rw) in mounts.items()]}
        outer.require_sidecar(value, mounts)
        for mode in ('label', 'name', 'authority', 'rw', 'duplicate'):
            bad = copy.deepcopy(value)
            if mode == 'label': bad['Config']['Labels']['task16r2-private-author'] = 'other'
            elif mode == 'name': bad['Name'] = '/other'
            elif mode == 'authority': bad['Mounts'].append({'Type':'bind','Destination':'/secret','Source':'/authority','RW':False})
            elif mode == 'rw': bad['Mounts'][1]['RW'] = True
            else: bad['Mounts'].append(copy.deepcopy(bad['Mounts'][0]))
            with self.subTest(mode=mode), self.assertRaises(ValueError): outer.require_sidecar(bad, mounts)

    def test_participant_ownership(self):
        session = {'container': 'private-session'}
        good = {'Name':'/private-session','Config':{'Labels':{'delivery-broker':outer.SESSION}}}
        outer.require_participant(good, session)
        good['Config']['Labels']['delivery-broker'] = 'foreign'
        with self.assertRaises(ValueError): outer.require_participant(good, session)

    def test_completion_needs_all_evidence(self):
        run = {'container':outer.SIDECAR,'exit_code':0,'failure':None,'container_absent':True,'authority_mounted':False}
        life = {'pause_confirmed':True,'unpause_confirmed':True}
        completed = {'protected_r0_unchanged':True,'owned_sidecar_absent':True,'private_author_only':True}
        outer.check_completion(run, life, completed)
        for key, value in (('exit_code',1),('failure','timeout'),('container_absent',False),('authority_mounted',True)):
            bad = dict(run); bad[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError): outer.check_completion(bad,life,completed)
        with self.assertRaises(ValueError): outer.check_completion(run,{'unpause_confirmed':False},completed)
        with self.assertRaises(ValueError): outer.check_completion(run,dict(life, unpause_error='timeout'),completed)
        with self.assertRaises(ValueError): outer.check_completion(run,life,dict(completed,protected_r0_unchanged=False))


if __name__ == '__main__':
    unittest.main()
