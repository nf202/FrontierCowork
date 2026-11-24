"""NON-NATIVE r0/event/r1 ledger integration test; no feasibility claim."""
import json
import hashlib
import hmac
import pathlib
import shutil
import sys
import unittest
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_resource_ledger import Transactions, V1_WITNESS, write
from resource_ledger import INPUTS, canonical


class SignedEventFlow(Transactions):
    def test_r0_event_r1_resource_extension(self):
        blank0=self.allocate(); self.path(blank0)
        export0=self.ledger.begin_export('r0',blank0,self.revision)
        self.assertTrue(self.ledger.finish_export(export0['payload']['attempt_id'],self.mock_worker())['accepted'])
        prefix=self.ledger.verify_submission(self.revision.parent,'checkpoint')['prefix']
        event={'bulletin_id':'UNIT_MOCK_NOT_NATIVE','depth':5.6}
        write(self.authority/'bulletin.json',event)
        key=b'UNIT_TEST_ONLY_NO_PRODUCTION_AUTHORITY'
        (self.authority/'seal.key').write_bytes(key)
        payload=dict(self.binding,resource_checkpoint_prefix=prefix)
        checkpoint={'payload':payload,'signature':hmac.new(key,canonical(payload),hashlib.sha256).hexdigest()}
        write(self.authority/'checkpoint.json',checkpoint)
        self.revision=self.revision.parent/'r1'; self.revision.mkdir()
        for name in INPUTS: shutil.copy2(V1_WITNESS/'r1'/name,self.revision/name)
        blank1=self.ledger.allocate_blank('r1')['payload']['blank_id']
        path1=self.ledger.begin_path('r1',blank1,self.revision)
        def worker():
            output=self.mock_worker()
            result=json.loads((output/'result.json').read_text()); result['stage']='r1'
            write(output/'result.json',result)
            return output
        output=worker(); path_result=self.ledger.finish_path(path1['payload']['attempt_id'],output)
        self.assertTrue(path_result['accepted'])
        native=self.revision/'native'; native.mkdir()
        for name in path_result['publish_files']: shutil.copy2(output/name,native/name)
        export1=self.ledger.begin_export('r1',blank1,self.revision)
        self.assertTrue(self.ledger.finish_export(export1['payload']['attempt_id'],worker())['accepted'])
        final=self.ledger.verify_submission(self.revision.parent,'final',prefix)
        self.assertEqual(final['usage'],{'stock_blanks_used':2,'path_runs_used':2,'export_attempts_used':2})
        self.assertEqual(set(final['release_receipts']),{'r0','r1'})
        self.assertGreater(final['prefix']['seq'],prefix['seq'])
        # Changing even the operator event invalidates the signed action chain.
        write(self.authority/'bulletin.json',dict(event,depth=6.0))
        with self.assertRaisesRegex(ValueError,'stage/event mismatch'):
            self.ledger.verify_submission(self.revision.parent,'final',prefix)


if __name__=='__main__':
    suite=unittest.TestSuite([SignedEventFlow('test_r0_event_r1_resource_extension')])
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
