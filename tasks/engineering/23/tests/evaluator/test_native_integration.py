"""Host-only evaluator integration tests; native and submitted code never runs."""
from contextlib import nullcontext
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest import mock

import evaluate


HELPERS = (
    "run_native.py", "native_harness.cc", "preservation.py", "preservation_prepare.ys",
    "validate_state_boundary.py", "partition_boundary.py", "group_partition_boundary.py",
)


class NativeIntegrationFixture(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="capture26-native-integration-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.tools = self.root / "tools"
        self.tools.mkdir()
        self.make_helpers(self.tools)
        self.tool = self.tools / "run_native.py"
        self.rtl, self.stimulus = self.root / "candidate.sv", self.root / "stimulus.jsonl"
        self.rtl.write_text("module capture_bridge; endmodule\n")
        self.stimulus.write_text("{}\n")
        for patcher in (
            mock.patch.object(evaluate.subprocess, "Popen", side_effect=AssertionError("native/child launch forbidden")),
            mock.patch.object(evaluate.os, "chown"),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def make_helpers(self, directory):
        for name in HELPERS:
            (directory / name).write_text("trusted host-only fixture for " + name + "\n")

    def worker(self):
        worker = evaluate.NativeWorker(self.tool)
        self.addCleanup(worker.close)
        return worker

    def destination(self, name="evidence"):
        destination = self.root / name
        destination.mkdir(mode=0o700)
        return destination

    def logged_failure(self, argv, **kwargs):
        kwargs["log"].write_text("host-only supervisor fixture\n")
        kwargs["log"].chmod(0o600)
        return {"returncode": 1, "timed_out": False, "capacity_exceeded": False}


class HelperSnapshotTests(NativeIntegrationFixture):
    def test_all_seven_helpers_are_staged_read_only_and_hashed(self):
        self.assertEqual(evaluate.NATIVE_HELPERS, HELPERS)
        worker = self.worker()
        self.assertEqual(set(worker.tool_hashes), set(HELPERS))
        for name in HELPERS:
            source, staged = self.tools / name, worker.root / name
            self.assertEqual(staged.read_bytes(), source.read_bytes())
            self.assertEqual(stat.S_IMODE(staged.stat().st_mode), 0o444)
            self.assertEqual(worker.tool_hashes[name], hashlib.sha256(source.read_bytes()).hexdigest())

    def test_each_helper_is_required(self):
        for name in HELPERS:
            path = self.tools / name
            content = path.read_bytes()
            path.unlink()
            try:
                with self.subTest(name=name), self.assertRaisesRegex(evaluate.InfrastructureFailure, name):
                    evaluate.NativeWorker(self.tool)
            finally:
                path.write_bytes(content)

    def test_each_helper_symlink_is_rejected(self):
        other = self.root / "other-helper"
        other.write_text("foreign helper bytes\n")
        for name in HELPERS:
            path = self.tools / name
            content = path.read_bytes()
            path.unlink()
            path.symlink_to(other)
            try:
                with self.subTest(name=name), self.assertRaisesRegex(evaluate.InfrastructureFailure, "symbolic-link"):
                    evaluate.NativeWorker(self.tool)
            finally:
                path.unlink()
                path.write_bytes(content)

    def test_oversized_empty_and_hardlinked_helpers_are_rejected(self):
        path = self.tools / "preservation.py"
        for size in (0, evaluate.HELPER_BYTES + 1):
            with path.open("wb") as stream:
                stream.truncate(size)
            with self.subTest(size=size), self.assertRaisesRegex(evaluate.InfrastructureFailure, "bounded single-link"):
                evaluate.NativeWorker(self.tool)
        path.write_text("fixture\n")
        os.link(path, self.root / "second-helper-link")
        with self.assertRaisesRegex(evaluate.InfrastructureFailure, "bounded single-link"):
            evaluate.NativeWorker(self.tool)

    def test_missing_helper_failure_cleans_up_native_staging_directory(self):
        (self.tools / HELPERS[-1]).unlink()
        stage = tempfile.TemporaryDirectory(prefix="capture26-native-staging-test-")
        self.addCleanup(stage.cleanup)
        stage_path = Path(stage.name)
        with mock.patch.object(evaluate.tempfile, "TemporaryDirectory", return_value=stage):
            with self.assertRaises(evaluate.InfrastructureFailure):
                evaluate.NativeWorker(self.tool)
        self.assertFalse(stage_path.exists())


class NativeWorkerIntegrationTests(NativeIntegrationFixture):
    def test_native_default_waits_are_145_and_280_with_32mib_files_12mib_log(self):
        worker = self.worker()
        with mock.patch.object(evaluate, "run_logged", side_effect=self.logged_failure) as logged:
            for proof, timeout in ((False, 145), (True, 280)):
                with self.subTest(proof=proof):
                    result = worker.run(self.rtl, self.stimulus, self.destination("proof" if proof else "source"),
                                        width=64, maximum=47, api=2, synth=proof, equivalence=proof)
                    self.assertEqual(result["returncode"], 1)
                    self.assertEqual(result["artifact_export"]["status"], "completed")
                    self.assertEqual(logged.call_args.kwargs["timeout"], timeout)
                    self.assertEqual(logged.call_args.kwargs["limit_bytes"], 12 * 1024 * 1024)
                    self.assertIs(logged.call_args.kwargs["preexec_fn"], evaluate.native_child_limits)
                    self.assertIs(logged.call_args.kwargs["cleanup"], evaluate.cleanup_candidate_processes)
                    argv = logged.call_args.args[0]
                    self.assertEqual("--equivalence" in argv, proof)
                    self.assertEqual("--synth" in argv, proof)
        with mock.patch.object(evaluate, "child_limits") as limits:
            evaluate.native_child_limits()
        limits.assert_called_once_with(32 * 1024 * 1024,
                                       address_space=(1024 ** 3, 2 * 1024 ** 3))

    def test_explicit_timeout_is_preserved(self):
        with mock.patch.object(evaluate, "run_logged", side_effect=self.logged_failure) as logged:
            self.worker().run(self.rtl, self.stimulus, self.destination(), width=32, maximum=32,
                              api=2, equivalence=True, timeout=17)
        self.assertEqual(logged.call_args.kwargs["timeout"], 17)

    def test_successful_native_run_requires_complete_binding_validation(self):
        worker = self.worker()
        destination = self.destination()
        def successful_log(argv, **kwargs):
            result = self.logged_failure(argv, **kwargs)
            result["returncode"] = 0
            output = Path(argv[argv.index("--out") + 1])
            (output / "native.json").write_text(json.dumps({"synthesis_preservation": "proved"}))
            return result
        with mock.patch.object(evaluate, "run_logged", side_effect=successful_log), \
                mock.patch.object(evaluate, "validate_native_binding", return_value={"status": "validated"}) as binding:
            result = worker.run(self.rtl, self.stimulus, destination, width=64, maximum=47, api=2,
                                equivalence=True, synth=True)
        self.assertEqual(result["binding_validation"], {"status": "validated"})
        binding.assert_called_once_with(
            destination, {"synthesis_preservation": "proved"},
            rtl_binding={"sha256": evaluate.sha(self.rtl), "bytes": self.rtl.stat().st_size},
            stimulus_sha256=evaluate.sha(self.stimulus), config={"width": 64, "max_bytes": 47, "api": 2},
            helpers=worker.tool_hashes, proof=True, synth=True)

    def test_binding_rejection_is_infrastructure_failure(self):
        def successful_log(argv, **kwargs):
            result = self.logged_failure(argv, **kwargs)
            result["returncode"] = 0
            return result
        with mock.patch.object(evaluate, "run_logged", side_effect=successful_log), \
                mock.patch.object(evaluate, "validate_native_binding", side_effect=evaluate.NativeBindingError("missing proof binding")), \
                self.assertRaisesRegex(evaluate.InfrastructureFailure, "binding/preservation is invalid"):
            self.worker().run(self.rtl, self.stimulus, self.destination(), width=32, maximum=32, api=2)

    def test_supervisor_failure_is_infrastructure_failure(self):
        with mock.patch.object(evaluate, "run_logged", side_effect=evaluate.RegressionWorkerError("UID cleanup failed")), \
                self.assertRaisesRegex(evaluate.InfrastructureFailure, "supervision/evidence failure"):
            self.worker().run(self.rtl, self.stimulus, self.destination(), width=32, maximum=32, api=2)


class SubmittedRegressionIntegrationTests(NativeIntegrationFixture):
    def test_regression_stages_all_helpers_and_uses_450_seconds_with_bounded_log(self):
        public, sealed, work = self.root / "public", self.root / "sealed", self.root / "work"
        for directory in (public, sealed, work):
            directory.mkdir()
        (public / "tools").mkdir()
        self.make_helpers(public / "tools")
        for name in evaluate.ARTIFACTS:
            for root in (public, sealed):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(("submitted" if root == sealed else "public") + " fixture: " + name + "\n")
        helpers = evaluate.helper_snapshot(public / "tools/run_native.py")
        stage = self.root / "regression-stage"
        stage.mkdir()
        def check_regression(argv, **kwargs):
            project = stage / "project"
            self.assertEqual(kwargs["cwd"], project)
            self.assertEqual(argv, [evaluate.sys.executable, str(project / "tests/regression.py")])
            self.assertEqual(kwargs["timeout"], 450)
            self.assertEqual(kwargs["limit_bytes"], 12 * 1024 * 1024)
            self.assertIs(kwargs["preexec_fn"], evaluate.native_child_limits)
            self.assertIs(kwargs["cleanup"], evaluate.cleanup_candidate_processes)
            self.assertEqual(kwargs["log"], work / "submitted-regression.log")
            self.assertEqual(evaluate.helper_snapshot(project / "tools/run_native.py"), helpers)
            for name in evaluate.ARTIFACTS:
                self.assertEqual((project / name).read_bytes(), (sealed / name).read_bytes())
            return {"returncode": 0, "timed_out": False, "capacity_exceeded": False}
        with mock.patch.object(evaluate.tempfile, "TemporaryDirectory", return_value=nullcontext(str(stage))), \
                mock.patch.object(evaluate, "run_logged", side_effect=check_regression):
            result = evaluate.run_regression(sealed, public, work)
        self.assertEqual(result["helper_sha256"], helpers)
        self.assertEqual(set(result["helper_sha256"]), set(HELPERS))

    def test_final_synthesis_nonproved_is_infrastructure_failure_before_scoring(self):
        work = self.root / "work"
        work.mkdir()
        worker = mock.Mock(tool_hashes={name: "a" * 64 for name in HELPERS})
        def source_result(rtl, fixture, destination, **kwargs):
            destination.mkdir()
            (destination / "rows.jsonl").write_text("{}\n")
            (destination / "capture.jsonl").write_text("{}\n")
            return {"returncode": 0, "timed_out": False,
                    "native": {"synthesis_preservation": "not_proved"}}
        worker.run.side_effect = source_result
        with mock.patch.object(evaluate, "snapshot", return_value={}), \
                mock.patch.object(evaluate.os, "geteuid", return_value=0), \
                mock.patch.object(evaluate.sys, "platform", "linux"), \
                mock.patch.object(evaluate, "NativeWorker", return_value=worker), \
                mock.patch.object(evaluate, "isolation_probe", return_value={"passed": True}), \
                mock.patch.object(evaluate, "health_probe", return_value={"passed": True}), \
                mock.patch.object(evaluate, "CONFIGURATIONS", ((2, 64, 47, True),)), \
                mock.patch.object(evaluate, "write_scenario", return_value=[]), \
                mock.patch.object(evaluate, "score_rows") as score, \
                mock.patch.object(evaluate, "cleanup_candidate_processes"), \
                self.assertRaisesRegex(evaluate.InfrastructureFailure, "missing or non-proved"):
            evaluate.evaluate(self.root / "candidate", self.tool, self.root / "public", work)
        score.assert_not_called()
        worker.close.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
