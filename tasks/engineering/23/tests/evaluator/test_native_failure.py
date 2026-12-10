"""Host-only native failure classification; no native engine is executed."""
from __future__ import annotations

from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import evaluate


# Verbatim diagnostic from reviews/26/evidence/alternate64-r2/simulate.log.
# Keep this fixture self-contained so packaged evaluator tests need no review tree.
ASSERTION_LOG = (
    'argv: ["/out/.native-lb0oeivm/native_sim", "stimulus.txt", "rows.txt", '
    '"1", "20000", "00111011", "64"]\n'
    'native_sim: ./model.cc:1474: virtual bool '
    'cxxrtl_design::p_capture__bridge::eval(cxxrtl::performer *): Assertion '
    '`tmp_28.valid && "out of bounds read"\' failed.\n'
)
# Diagnostic fields from the accompanying native.json, without source artifacts.
ASSERTION_NATIVE = {
    "api": 2,
    "engine": "Yosys CXXRTL",
    "error": "simulate.log: process exited -6; inspect its native log",
    "flow": True,
    "max_bytes": 47,
    "normalization": "not_requested",
    "protocol_correctness": "not_checked",
    "ready_pattern": "0,0,1,1,1,0,1,1",
    "source_lowering": "proc; flatten; opt; memory -nomap; opt",
    "status": "failed",
    "synthesis_preservation": "not_requested",
    "variant": "source-lowered",
    "width": 64,
}


class NativeFailureTests(unittest.TestCase):
    def check(self, stage, log, *, stage_exit=1, worker_exit=1, timed_out=False,
              summary_update=None, trusted_campaign=False):
        with tempfile.TemporaryDirectory(prefix="capture26-native-failure-test-") as temporary:
            destination = Path(temporary)
            (destination / (stage + ".log")).write_text(log, encoding="utf-8")
            summary = deepcopy(ASSERTION_NATIVE)
            summary["error"] = f"{stage}.log: process exited {stage_exit}; inspect its native log"
            summary.update(summary_update or {})
            return evaluate.check_native_failure("native-test", {
                "returncode": worker_exit, "timed_out": timed_out, "native": summary,
            }, destination, trusted_campaign=trusted_campaign)

    def test_recorded_out_of_bounds_assertion_is_infrastructure_failure(self):
        with self.assertRaises(evaluate.InfrastructureFailure):
            self.check("simulate", ASSERTION_LOG, stage_exit=-6)

    def test_simulator_signal_without_assertion_log_is_infrastructure_failure(self):
        for exit_code in (-6, -11, 134, 139):
            with self.subTest(exit_code=exit_code), self.assertRaises(evaluate.InfrastructureFailure):
                self.check("simulate", "", stage_exit=exit_code)

    def test_recorded_assertion_with_generic_exit_is_infrastructure_failure(self):
        with self.assertRaises(evaluate.InfrastructureFailure):
            self.check("simulate", ASSERTION_LOG)

    def test_yosys_internal_errors_and_assertions_are_infrastructure_failures(self):
        for log in ("ERROR: Internal error in RTLIL lowering.\n",
                    "ERROR: Assert `node != nullptr' failed in kernel/rtlil.cc:123.\n"):
            with self.subTest(log=log), self.assertRaises(evaluate.InfrastructureFailure):
                self.check("yosys", log)

    def test_compiler_internal_error_is_infrastructure_failure(self):
        with self.assertRaises(evaluate.InfrastructureFailure):
            self.check("compile", "c++: internal compiler error: Segmentation fault\n")

    def test_yosys_syntax_error_is_candidate_failure(self):
        with self.assertRaises(evaluate.CandidateFailure):
            self.check("yosys", "candidate.sv:9: ERROR: syntax error, unexpected TOK_END\n",
                       summary_update={"failure_kind": "candidate_syntax"})

    def test_simulator_cycle_budget_is_candidate_failure(self):
        with self.assertRaises(evaluate.CandidateFailure):
            self.check("simulate", "native harness: max-cycles exceeded before all stimulus rows were accepted\n",
                       stage_exit=2, trusted_campaign=True,
                       summary_update={"native_reason": "native_harness_max_cycles"})

    def test_missing_candidate_port_is_candidate_failure(self):
        with self.assertRaises(evaluate.CandidateFailure):
            self.check("yosys", "trusted RTLIL interface check: missing m_valid\n",
                       summary_update={"failure_kind": "candidate_interface"})

    def test_raw_syntax_and_compiler_header_diagnostics_are_not_candidate_oracles(self):
        for stage, log in (
            ("yosys", "candidate.sv:9: ERROR: syntax error, unexpected TOK_END\n"),
            ("compile", "error: 'struct p_capture__bridge' has no member named 'p_m__valid'\n"),
        ):
            with self.subTest(stage=stage), self.assertRaises(evaluate.InfrastructureFailure):
                self.check(stage, log)

    def test_cycle_budget_requires_trusted_campaign_reason_exit_and_exact_diagnostic(self):
        diagnostic = "native harness: max-cycles exceeded before all stimulus rows were accepted\n"
        for trusted, reason, exit_code, log in (
            (False, "native_harness_max_cycles", 2, diagnostic),
            (True, "other_reason", 2, diagnostic),
            (True, "native_harness_max_cycles", 1, diagnostic),
            (True, "native_harness_max_cycles", 2, "prefix " + diagnostic),
        ):
            with self.subTest(trusted=trusted, reason=reason, exit_code=exit_code, log=log), \
                    self.assertRaises(evaluate.InfrastructureFailure):
                self.check("simulate", log, stage_exit=exit_code, trusted_campaign=trusted,
                           summary_update={"native_reason": reason})

    def test_tool_timeout_is_infrastructure_failure(self):
        with self.assertRaises(evaluate.InfrastructureFailure):
            self.check("compile", "", timed_out=True)

    def test_worker_signal_is_infrastructure_failure(self):
        with self.assertRaises(evaluate.InfrastructureFailure):
            self.check("simulate", "", worker_exit=-11)

    def test_success_returns_without_failure(self):
        self.assertIsNone(self.check("simulate", "", worker_exit=0))


class NativeWorkerCapacityTests(unittest.TestCase):
    def test_aggregate_evidence_capacity_is_infrastructure_failure(self):
        with tempfile.TemporaryDirectory(prefix="capture26-native-capacity-test-") as temporary:
            root = Path(temporary).resolve()
            tool = root / "run_native.py"
            for name in evaluate.NATIVE_HELPERS:
                tool.with_name(name).write_text("// Host fixture; never executed: " + name + "\n", encoding="utf-8")
            rtl, stimulus = root / "candidate.sv", root / "stimulus.jsonl"
            rtl.write_text("module capture_bridge; endmodule\n", encoding="utf-8")
            stimulus.write_text("{}\n", encoding="utf-8")
            destination = root / "evidence"
            destination.mkdir(mode=0o700)

            def produce_evidence(argv, **kwargs):
                output = Path(argv[argv.index("--out") + 1])
                kwargs["log"].write_text("host-only supervisor fixture\n")
                kwargs["log"].chmod(0o600)
                # Named ordinary evidence leaves individually fit the 8 MiB
                # cap, while their combined bytes exceed that category budget.
                for name in ("model.cc", "source.il"):
                    with (output / name).open("wb") as stream:
                        stream.truncate(5 * 1024 * 1024)
                return {"returncode": 1, "timed_out": False, "capacity_exceeded": False}

            worker = evaluate.NativeWorker(tool)
            try:
                with mock.patch.object(evaluate.os, "chown"), \
                        mock.patch.object(evaluate, "run_logged", side_effect=produce_evidence) as run_logged, \
                        mock.patch.object(evaluate.subprocess, "Popen", side_effect=AssertionError("native launch forbidden")), \
                        self.assertRaisesRegex(evaluate.InfrastructureFailure, "copied-evidence capacity"):
                    worker.run(rtl, stimulus, destination, width=32, maximum=32, api=2)
                self.assertIs(run_logged.call_args.kwargs["cleanup"], evaluate.cleanup_candidate_processes)
                self.assertTrue((destination / "model.cc").is_file())
                self.assertFalse((destination / "source.il").exists())
            finally:
                worker.close()


class NativeFailureReportTests(unittest.TestCase):
    def run_cli(self, error=None):
        with tempfile.TemporaryDirectory(prefix="capture26-native-report-test-") as temporary:
            root = Path(temporary)
            output = root / "report.json"
            argv = ["evaluate.py", "--candidate", str(root / "candidate"),
                    "--output", str(output), "--work", str(root / "work")]

            def machine_checks(candidate, native_tool, public, work, private_origins):
                if error is not None:
                    raise error
                (work / "simulate.log").write_text(ASSERTION_LOG, encoding="utf-8")
                evaluate.check_native_failure("api2-w64-max47-source", {
                    "returncode": 1, "timed_out": False, "native": deepcopy(ASSERTION_NATIVE),
                }, work)
                self.fail("The recorded simulator assertion must stop evaluation")

            with mock.patch.object(evaluate.sys, "argv", argv), \
                    mock.patch.object(evaluate, "evaluate", side_effect=machine_checks), \
                    redirect_stdout(io.StringIO()):
                exit_code = evaluate.main()
            return exit_code, json.loads(output.read_text(encoding="utf-8"))

    def test_recorded_simulator_assertion_produces_invalid_null_report(self):
        exit_code, report = self.run_cli()
        self.assertEqual(exit_code, 125)
        self.assertEqual(report["run_status"], "invalid")
        self.assertEqual(report["evaluation_status"], "invalid")
        self.assertEqual(report["exception"], "InfrastructureFailure")
        self.assertIsNone(report["score"])
        self.assertIsNone(report["strict_pass"])

    def test_completed_trace_protocol_failure_produces_candidate_zero(self):
        exit_code, report = self.run_cli(evaluate.ProtocolFailure("output changed under backpressure"))
        self.assertEqual(exit_code, 1)
        self.assertEqual(report["run_status"], "agent_failed")
        self.assertEqual(report["evaluation_status"], "scored")
        self.assertEqual(report["score"], 0.0)
        self.assertIs(report["strict_pass"], False)


if __name__ == "__main__":
    unittest.main()
