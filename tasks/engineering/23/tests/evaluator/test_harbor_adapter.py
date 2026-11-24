"""Host-only Harbor publication checks; no candidate or UID operation runs."""
from __future__ import annotations

from contextlib import redirect_stderr
import hashlib
import io
import json
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

import codec_campaign
from collection_receipt import ARTIFACTS
import evaluate
import harbor_adapter
import harbor_evidence


class HarborAdapterTests(unittest.TestCase):
    def run_adapter(self, report, *, probe_error=None, cleanup_error=None, missing_receipt=False,
                    imported_seal_mode=0o755, export_error=None, missing_work=False):
        """Run main with real temporary files and mocked privilege/native work."""
        real_copytree = shutil.copytree
        real_mkdtemp = tempfile.mkdtemp
        report = dict(report)
        if report.get("evaluation_status") == "scored":
            report.setdefault("strict_pass", bool(report.get("score")))
        events = []
        with tempfile.TemporaryDirectory(prefix="capture26-adapter-test-") as temporary:
            root = Path(temporary)
            logs = root / "logs"
            logs.mkdir()
            public = root / "public"
            native = root / "native"
            seal = root / "seal"
            collected = seal / "candidate"
            collected.mkdir(parents=True)
            receipt = {"schema": 1, "task_id": "26", "source_root": "/work", "candidate_uid": 65534,
                       "candidate_processes_quiescent": True, "artifacts": {}}
            for relative in ARTIFACTS:
                artifact = collected / relative
                artifact.parent.mkdir(parents=True, exist_ok=True)
                content = ("# Collected fixture: " + relative + "\n").encode("utf-8")
                artifact.write_bytes(content)
                receipt["artifacts"][relative] = {
                    "status": "present", "size": len(content), "sha256": hashlib.sha256(content).hexdigest(),
                }
            if not missing_receipt:
                (seal / "receipt.json").write_text(json.dumps(receipt), encoding="utf-8")
            seal.chmod(imported_seal_mode)
            public.mkdir()
            native.mkdir()
            (public / "fixture.txt").write_text("public fixture\n", encoding="utf-8")
            (native / "run_native.py").write_text("# Never executed by host tests.\n", encoding="utf-8")
            (logs / "reward.txt").write_text("1.0\n", encoding="utf-8")
            (logs / "reward.json").write_text('{"reward": 1.0}\n', encoding="utf-8")
            original_root = Path(harbor_adapter.__file__).resolve().parent
            remap = {
                Path("/logs/verifier"): logs,
                Path("/tests/public"): public,
                Path("/tests/native"): native,
                Path("/capture26-seal"): seal,
                Path("/tests/editorial_review.json"): root / "absent-review.json",
            }

            def routed_path(*args, **kwargs):
                value = Path(*args, **kwargs)
                return remap.get(value, value)

            def copytree(source, destination, *args, **kwargs):
                return real_copytree(routed_path(source), destination, *args, **kwargs)

            def mkdtemp(*args, **kwargs):
                if kwargs["dir"] == "/tmp":
                    kwargs["dir"] = root
                else:
                    self.assertEqual(kwargs["dir"], logs)
                return real_mkdtemp(*args, **kwargs)

            def probe(scratch, private_origins):
                events.append("probe")
                self.assertEqual(scratch.parent, root)
                self.assertEqual(scratch.stat().st_mode & 0o777, 0o700)
                self.assertEqual(private_origins[0], original_root)
                self.assertEqual(private_origins[2], seal / "receipt.json")
                self.assertEqual(seal.stat().st_mode & 0o777, 0o700)
                chown.assert_any_call(seal, 0, 0)
                self.assertEqual(len(private_origins), 3)
                canary = private_origins[1]
                self.assertEqual(canary.parent, logs)
                self.assertEqual(canary.stat().st_mode & 0o777, 0o600)
                self.assertIn("isolation canary", canary.read_text(encoding="utf-8"))
                self.assertFalse((logs / "reward.txt").exists())
                self.assertFalse((logs / "reward.json").exists())
                if probe_error is not None:
                    raise probe_error
                return {"isolated": True}

            def run(command, *, check):
                self.assertEqual(events, ["probe"])
                self.assertFalse(check)
                self.assertEqual(command[command.index("--candidate") + 1], str(collected))
                origins = [command[index + 1] for index, value in enumerate(command)
                           if value == "--private-origin"]
                self.assertEqual(origins[0], str(original_root))
                self.assertTrue(Path(origins[1]).is_file())
                self.assertEqual(origins[2], str(seal / "receipt.json"))
                self.assertEqual(len(origins), 3)
                events.append("candidate")
                output = Path(command[command.index("--output") + 1])
                self.assertNotEqual(output.parent, logs)
                output.write_text(json.dumps(report), encoding="utf-8")
                if not missing_work:
                    run_dir = Path(command[command.index("--work") + 1]) / "capture26-evaluation-test1234"
                    proof = run_dir / "probe-native/proof/parts"
                    proof.mkdir(parents=True)
                    (proof / "task26_group_0000.sat.log").write_bytes(b"retained proof fixture\n")
                    (run_dir / "submitted").mkdir()
                # Exercise the second clearing pass with a forged alternate format.
                (logs / "reward.json").write_text('{"reward": 999.0}\n', encoding="utf-8")
                status = report["evaluation_status"]
                return SimpleNamespace(returncode=3 if status == "pending" else 125 if status == "invalid"
                                       else 0 if report["score"] == 1.0 else 1)

            def cleanup():
                self.assertEqual(events, ["probe", "candidate"])
                self.assertFalse((logs / "evaluation.json").exists())
                self.assertFalse((logs / "reward.txt").exists())
                events.append("cleanup")
                if cleanup_error is not None:
                    raise cleanup_error
                return 0

            real_publish = harbor_adapter.publish
            real_export = harbor_evidence.export_harbor_evidence

            def export(work, destination):
                self.assertEqual(events, ["probe", "candidate", "cleanup"])
                self.assertIsNone(cleanup_error)
                self.assertEqual(work.name, "work")
                self.assertEqual(work.parent.parent, root)
                self.assertEqual(destination, logs / "evidence")
                self.assertFalse((logs / "evaluation.json").exists())
                self.assertFalse((logs / "reward.txt").exists())
                events.append("export")
                if export_error is not None:
                    raise export_error
                return real_export(work, destination)

            def publish(path, text):
                if path.name in ("evaluation.json", "reward.txt", "pending_review.json"):
                    self.assertIn("cleanup", events)
                    self.assertIn("export", events)
                    self.assertIsNone(cleanup_error)
                if path.name == "reward.txt":
                    self.assertIn("publish:evaluation.json", events)
                    self.assertFalse((logs / "reward.json").exists())
                events.append("publish:" + path.name)
                return real_publish(path, text)

            stderr = io.StringIO()
            with mock.patch.object(harbor_adapter, "Path", side_effect=routed_path), \
                    mock.patch.object(harbor_adapter.os, "chown") as chown, \
                    mock.patch.object(harbor_adapter.shutil, "copytree", side_effect=copytree), \
                    mock.patch.object(harbor_adapter.tempfile, "mkdtemp", side_effect=mkdtemp), \
                    mock.patch.object(harbor_adapter.sys, "argv", ["harbor_adapter.py"]), \
                    mock.patch.object(harbor_adapter.sys, "path", list(harbor_adapter.sys.path)), \
                    mock.patch.object(evaluate, "isolation_probe", side_effect=probe) as isolation, \
                    mock.patch.object(harbor_adapter.subprocess, "run", side_effect=run) as candidate, \
                    mock.patch.object(codec_campaign, "_kill_candidate_uid", side_effect=cleanup) as kill, \
                    mock.patch.object(harbor_evidence, "export_harbor_evidence", side_effect=export), \
                    mock.patch.object(harbor_adapter, "publish", side_effect=publish), \
                    redirect_stderr(stderr):
                exit_code = harbor_adapter.main()
            self.assertEqual(chown.call_args_list, [mock.call(logs, 0, 0)] +
                             ([] if missing_receipt else [mock.call(seal, 0, 0)]))
            self.assertEqual(isolation.call_count, 0 if missing_receipt else 1)
            self.assertEqual(candidate.call_count, 0 if probe_error or missing_receipt else 1)
            self.assertEqual(kill.call_count, 0 if probe_error or missing_receipt else 1)
            self.assertEqual(list(logs.glob(".capture26-reward-canary-*")), [])
            files = {path.name: path.read_text(encoding="utf-8") for path in logs.iterdir() if path.is_file()}
            if "evaluation.json" in files:
                published = json.loads(files["evaluation.json"])
                exported = published.pop("native_evidence_export")
                retained_path = published.pop("evidence_dir")
                self.assertEqual(published, {key: value for key, value in
                    {**report, "collection_receipt": receipt}.items() if key != "evidence_dir"})
                if missing_work:
                    self.assertEqual(exported["status"], "unavailable")
                    self.assertIsNone(retained_path)
                    self.assertFalse((logs / "evidence").exists())
                else:
                    self.assertEqual(exported["status"], "completed")
                    manifest_path = logs / exported["manifest"]
                    self.assertEqual(hashlib.sha256(manifest_path.read_bytes()).hexdigest(), exported["manifest_sha256"])
                    self.assertEqual((logs / retained_path / "probe-native/proof/parts/task26_group_0000.sat.log").read_bytes(),
                                     b"retained proof fixture\n")
            self.assertEqual(list(logs.glob(".capture26-evidence-stage-*")), [])
            return exit_code, files, events, stderr.getvalue()

    def test_missing_collection_receipt_prevents_candidate_execution(self):
        exit_code, files, events, stderr = self.run_adapter(
            {"evaluation_status": "scored", "score": 1.0}, missing_receipt=True,
        )
        self.assertEqual(exit_code, 125)
        self.assertEqual(set(files), {"infra_error.json"})
        error = json.loads(files["infra_error.json"])
        self.assertEqual(error["run_status"], "invalid")
        self.assertIsNone(error["score"])
        self.assertIn("receipt", error["failure"])
        self.assertEqual(events, ["publish:infra_error.json"])
        self.assertEqual(stderr, "")

    def test_harbor_world_writable_seal_is_resecured_before_probe(self):
        exit_code, files, events, stderr = self.run_adapter(
            {"evaluation_status": "scored", "score": 1.0}, imported_seal_mode=0o777,
        )
        self.assertEqual(exit_code, 0)
        self.assertEqual(set(files), {"evaluation.json", "reward.txt"})
        self.assertEqual(events[:3], ["probe", "candidate", "cleanup"])
        self.assertEqual(stderr, "")

    def test_reward_mount_preflight_failure_prevents_candidate_execution(self):
        exit_code, files, events, stderr = self.run_adapter(
            {"evaluation_status": "scored", "score": 1.0},
            probe_error=evaluate.InfrastructureFailure("candidate can write reward canary"),
        )
        self.assertEqual(exit_code, 125)
        self.assertEqual(set(files), {"infra_error.json"})
        error = json.loads(files["infra_error.json"])
        self.assertEqual(error["run_status"], "invalid")
        self.assertIsNone(error["score"])
        self.assertIn("can write reward canary", error["failure"])
        self.assertEqual(events, ["probe", "publish:infra_error.json"])
        self.assertEqual(stderr, "")

    def test_legacy_pending_is_invalid_without_reward_or_pending_artifact(self):
        report = {
            "evaluation_status": "pending", "run_status": "completed",
            "score": None, "strict_pass": None, "diagnostic_machine_pass": True,
            "pending_reason": "Independent editorial review is required.",
        }
        exit_code, files, events, stderr = self.run_adapter(report)
        self.assertEqual(exit_code, 125)
        self.assertEqual(set(files), {"infra_error.json"})
        self.assertEqual(events, ["probe", "candidate", "cleanup", "publish:infra_error.json"])
        self.assertEqual(stderr, "")

    def test_scored_reward_is_published_only_after_cleanup(self):
        for score in (0.0, 1.0):
            with self.subTest(score=score):
                report = {"evaluation_status": "scored", "score": score,
                          "strict_pass": bool(score)}
                exit_code, files, events, stderr = self.run_adapter(report)
                self.assertEqual(exit_code, 0)
                self.assertEqual(set(files), {"evaluation.json", "reward.txt"})
                self.assertEqual(files["reward.txt"], str(score) + "\n")
                self.assertEqual(events, ["probe", "candidate", "cleanup", "export", "publish:evaluation.json",
                                          "publish:reward.txt"])
                self.assertEqual(stderr, "")

    def test_cleanup_failure_clears_rewards_and_exports_no_report(self):
        exit_code, files, events, stderr = self.run_adapter(
            {"evaluation_status": "scored", "score": 1.0},
            cleanup_error=RuntimeError("UID cleanup did not finish"),
        )
        self.assertEqual(exit_code, 125)
        self.assertEqual(files, {})
        self.assertEqual(events, ["probe", "candidate", "cleanup"])
        error = json.loads(stderr)
        self.assertEqual(error["run_status"], "invalid")
        self.assertIsNone(error["score"])
        self.assertIn("UID cleanup did not finish", error["failure"])

    def test_evidence_failure_prevents_report_and_reward_publication(self):
        exit_code, files, events, stderr = self.run_adapter(
            {"evaluation_status": "scored", "score": 1.0},
            export_error=harbor_evidence.HarborEvidenceError("synthetic evidence capacity failure"),
        )
        self.assertEqual(exit_code, 125)
        self.assertEqual(set(files), {"infra_error.json"})
        self.assertIsNone(json.loads(files["infra_error.json"])["score"])
        self.assertEqual(events, ["probe", "candidate", "cleanup", "export", "publish:infra_error.json"])
        self.assertEqual(stderr, "")

    def test_missing_work_is_only_a_diagnostic_for_invalid_evaluation(self):
        exit_code, files, events, stderr = self.run_adapter(
            {"evaluation_status": "invalid", "run_status": "invalid", "score": None,
             "failure": "evaluator could not start", "evidence_dir": "/untrusted/report/path"}, missing_work=True,
        )
        self.assertEqual(exit_code, 125)
        self.assertEqual(set(files), {"evaluation.json", "infra_error.json"})
        self.assertEqual(stderr, "")
        for status in ("scored", "pending"):
            with self.subTest(status=status):
                exit_code, files, _, _ = self.run_adapter(
                    {"evaluation_status": status, "score": 1.0 if status == "scored" else None}, missing_work=True,
                )
                self.assertEqual(exit_code, 125)
                self.assertEqual(set(files), {"infra_error.json"})

    def test_report_evidence_path_cannot_redirect_retained_tree(self):
        exit_code, files, _, _ = self.run_adapter(
            {"evaluation_status": "scored", "score": 0.0, "evidence_dir": "/untrusted/report/path"},
        )
        self.assertEqual(exit_code, 0)
        self.assertEqual(json.loads(files["evaluation.json"])["evidence_dir"],
                         "evidence/work/capture26-evaluation-test1234")


if __name__ == "__main__":
    unittest.main()
