"""Host-only reproduction of the root entrypoint's restrictive umask boundary."""
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest import mock

import evaluate


class NativeStagingPermissionsTests(unittest.TestCase):
    def test_uid_staging_is_traversable_under_private_umask_without_exposing_evidence(self):
        with tempfile.TemporaryDirectory(prefix="capture26-native-permissions-test-") as temporary:
            private = Path(temporary).resolve()
            tool = private / "run_native.py"
            for name in evaluate.NATIVE_HELPERS:
                tool.with_name(name).write_text("// Fixture; never executed: " + name + "\n")
            rtl, stimulus = private / "candidate.sv", private / "stimulus.jsonl"
            rtl.write_text("module capture_bridge; endmodule\n")
            stimulus.write_text("{}\n")
            evidence = private / "private-evidence"

            def mode(path):
                return stat.S_IMODE(path.stat().st_mode)

            def check_staging(argv, **kwargs):
                output = Path(argv[argv.index("--out") + 1])
                case = output.parent
                self.assertEqual(mode(case.parent), 0o755)
                self.assertEqual(mode(case), 0o755)
                self.assertEqual(mode(output), 0o700)
                for path in (case / "candidate.sv", case / "input.jsonl",
                             *(case.parent / name for name in evaluate.NATIVE_HELPERS)):
                    self.assertEqual(mode(path), 0o444)
                self.assertEqual(kwargs["cwd"], case)
                self.assertIs(kwargs["preexec_fn"], evaluate.native_child_limits)
                self.assertIs(kwargs["cleanup"], evaluate.cleanup_candidate_processes)
                self.assertEqual(kwargs["limit_bytes"], 12 * 1024 * 1024)
                kwargs["log"].write_text("host-only supervisor fixture\n")
                kwargs["log"].chmod(0o600)
                self.assertEqual(mode(private), 0o700)
                self.assertEqual(mode(evidence), 0o700)
                self.assertEqual(mode(evidence / "worker.log"), 0o600)
                return {"returncode": 1, "timed_out": False, "capacity_exceeded": False}

            old_mask = os.umask(0o077)
            worker = None
            try:
                worker = evaluate.NativeWorker(tool)
                with mock.patch.object(evaluate.os, "chown") as chown, \
                        mock.patch.object(evaluate.subprocess, "Popen", side_effect=AssertionError("native launch forbidden")), \
                        mock.patch.object(evaluate, "run_logged", side_effect=check_staging):
                    result = worker.run(rtl, stimulus, evidence, width=32, maximum=32, api=2)
                self.assertEqual(result["returncode"], 1)
                chown.assert_called_once_with(worker.root / "case-1/output", 65534, 65534)
                self.assertEqual(mode(private), 0o700)
                self.assertEqual(mode(evidence), 0o700)
            finally:
                os.umask(old_mask)
                if worker is not None:
                    worker.close()


if __name__ == "__main__":
    unittest.main()
