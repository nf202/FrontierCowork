"""Mocked host checks for codec-specific trusted startup; no candidate execution."""
from __future__ import annotations

import ast
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

import codec_campaign as campaign


PID_BOUNDARY = {"path": "/sys/fs/cgroup/pids.max", "max": 128}
INHERITED_NPROC = (123456, 123456)


def fake_events():
    return mock.Mock(error="", infrastructure_error=False,
                     publication_ok=mock.Mock(return_value=True))


class CodecStartupTests(unittest.TestCase):
    def test_only_virtual_address_limit_changes(self):
        self.assertEqual(campaign.MEMORY_BYTES, 1024 ** 3)
        self.assertEqual(campaign.TIMEOUT_SECONDS, 5.0)
        self.assertEqual(campaign.CAMPAIGN_SECONDS, 90.0)
        self.assertEqual(campaign.FILE_BYTES, 2 * 1024 ** 2)
        self.assertEqual(campaign.STREAM_BYTES, 64 * 1024)
        cases = campaign._cases()
        self.assertEqual(len(cases), 261)
        self.assertEqual(sum(case["expected"] is not None for case in cases), 37)
        ast.parse(campaign._STARTUP_SCRIPT)

    def test_limit_configuration_is_shared_and_bounded(self):
        libc = mock.Mock()
        libc.prctl.return_value = 0
        with mock.patch.object(campaign.ctypes, "CDLL", return_value=libc), \
                mock.patch.object(campaign.resource, "setrlimit") as limits, \
                mock.patch.object(campaign.os, "umask"), \
                mock.patch.object(campaign.os, "setgroups") as groups, \
                mock.patch.object(campaign.os, "setgid") as gid, \
                mock.patch.object(campaign.os, "setuid") as uid:
            campaign._child_limits()
        expected = campaign._startup_receipt(Path("/tmp/test"), INHERITED_NPROC, PID_BOUNDARY)["limits"]
        del expected["RLIMIT_NPROC"]
        self.assertEqual({kind: list(bounds) for kind, bounds in
                          (call.args for call in limits.call_args_list)},
                         {getattr(campaign.resource, name): bounds for name, bounds in expected.items()})
        self.assertNotIn(campaign.resource.RLIMIT_NPROC, [call.args[0] for call in limits.call_args_list])
        groups.assert_called_once_with([])
        gid.assert_called_once_with(65534)
        uid.assert_called_once_with(65534)
        libc.prctl.assert_called_once_with(38, 1, 0, 0, 0)

    def test_health_and_candidate_use_identical_launch_settings(self):
        cwd = Path("/tmp/same-layout")
        with mock.patch.object(campaign.subprocess, "Popen", side_effect=OSError("mock launch")) as popen:
            for program in (Path("/tmp/trusted-codec-startup.py"), Path("/tmp/decode_capture.py")):
                with self.assertRaisesRegex(OSError, "mock launch"):
                    campaign._run_child(program, cwd / "capture.jsonl", cwd / "records.json", 32, cwd, fake_events())
        first, second = popen.call_args_list
        self.assertEqual(first.kwargs, second.kwargs)
        self.assertIs(first.kwargs["preexec_fn"], campaign._child_limits)
        self.assertTrue(first.kwargs["start_new_session"])
        self.assertEqual(first.kwargs["env"], campaign._child_environment(cwd))
        self.assertEqual(first.args[0][:2], [campaign.sys.executable, "-I"])
        self.assertEqual(first.args[0][3:], second.args[0][3:])

    def test_trusted_health_verifies_exact_receipt_and_atomic_publication(self):
        for corrupt in (False, True):
            with self.subTest(corrupt=corrupt), tempfile.TemporaryDirectory(prefix="codec-health-selftest-") as tmp:
                root = Path(tmp)
                root.chmod(0o755)
                monitor = fake_events()
                real_read = campaign._read_regular

                def run(script, source, output, width, cwd, events):
                    self.assertEqual(script.read_text(), campaign._STARTUP_SCRIPT)
                    self.assertEqual(script.stat().st_mode & 0o777, 0o444)
                    self.assertEqual(script.parent, root)
                    self.assertNotEqual(script.parent, cwd)
                    self.assertEqual(script.parent.stat().st_mode & 0o022, 0)
                    self.assertEqual(width, 32)
                    self.assertEqual(source.parent, cwd)
                    self.assertEqual(output.parent, cwd)
                    self.assertIs(events, monitor)
                    receipt = campaign._startup_receipt(cwd, INHERITED_NPROC, PID_BOUNDARY)
                    if corrupt:
                        receipt["limits"]["RLIMIT_AS"] = [256 * 1024 ** 2] * 2
                    temporary = cwd / "health.tmp"
                    temporary.write_bytes((json.dumps(receipt, sort_keys=True) + "\n").encode())
                    temporary.replace(output)
                    return {"returncode": 0, "problem": None, "stderr": "", "seconds": 0.0}

                def read(path):
                    raw, info = real_read(path)
                    return raw, SimpleNamespace(st_dev=info.st_dev, st_ino=info.st_ino,
                                                st_uid=65534, st_gid=65534)

                with mock.patch.object(campaign.os, "chown"), \
                        mock.patch.object(campaign, "_task_pid_boundary", return_value=PID_BOUNDARY), \
                        mock.patch.object(campaign.resource, "getrlimit", return_value=INHERITED_NPROC), \
                        mock.patch.object(campaign, "_DirectoryEvents", return_value=monitor), \
                        mock.patch.object(campaign, "_run_child", side_effect=run) as launch, \
                        mock.patch.object(campaign, "_read_regular", side_effect=read), \
                        mock.patch.object(campaign, "_kill_candidate_uid", return_value=0) as cleanup:
                    result = campaign._trusted_startup_health(root)
                self.assertEqual(result["passed"], not corrupt, result)
                self.assertEqual(result["virtual_address_limit_bytes"], 1024 ** 3)
                self.assertEqual(result["inherited_nproc"], list(INHERITED_NPROC))
                self.assertEqual(result["task_pid_boundary"], PID_BOUNDARY)
                launch.assert_called_once()
                cleanup.assert_called_once()
                monitor.publication_ok.assert_called_once_with("records.json")
                self.assertEqual(list(root.iterdir()), [])

    def test_health_launch_failure_and_preexec_exception_are_infrastructure(self):
        failures = [
            {"returncode": -5, "problem": "candidate terminated by signal 5",
             "stderr": "diagnostic text is not an oracle", "seconds": 0.0},
            subprocess.SubprocessError("Exception occurred in preexec_fn."),
            OSError("interpreter cannot be executed"),
        ]
        for failure in failures:
            with self.subTest(failure=failure), tempfile.TemporaryDirectory(prefix="codec-health-failure-") as tmp:
                replacement = {"side_effect": failure} if isinstance(failure, Exception) else {"return_value": failure}
                with mock.patch.object(campaign.os, "chown"), \
                        mock.patch.object(campaign, "_task_pid_boundary", return_value=PID_BOUNDARY), \
                        mock.patch.object(campaign, "_DirectoryEvents", return_value=fake_events()), \
                        mock.patch.object(campaign, "_run_child", **replacement), \
                        mock.patch.object(campaign, "_read_regular") as readback, \
                        mock.patch.object(campaign, "_kill_candidate_uid", return_value=0) as cleanup:
                    result = campaign._trusted_startup_health(Path(tmp))
                self.assertFalse(result["passed"])
                self.assertTrue(result["failures"])
                readback.assert_not_called()
                cleanup.assert_called_once()

    def test_task_local_pid_boundary_v2_and_v1(self):
        for fallback in (False, True):
            with self.subTest(fallback=fallback):
                answers = [FileNotFoundError(), "128\n"] if fallback else ["128\n"]
                with mock.patch.object(Path, "read_text", side_effect=answers):
                    observed = campaign._task_pid_boundary()
                self.assertEqual(observed, {"path": campaign._TASK_PID_PATHS[int(fallback)], "max": 128})

    def test_task_local_pid_boundary_rejects_missing_or_wrong_limits(self):
        for answers in (["max\n"], ["256\n"], ["64\n"], ["1280\n"],
                        [FileNotFoundError(), FileNotFoundError()]):
            with self.subTest(answers=answers), mock.patch.object(Path, "read_text", side_effect=answers):
                with self.assertRaises(ValueError):
                    campaign._task_pid_boundary()

    def test_absent_task_pid_boundary_fails_before_health_launch(self):
        with tempfile.TemporaryDirectory(prefix="codec-pid-boundary-selftest-") as tmp:
            with mock.patch.object(campaign, "_task_pid_boundary", side_effect=ValueError("task-local PID boundary missing")), \
                    mock.patch.object(campaign, "_run_child") as launch, \
                    mock.patch.object(campaign, "_kill_candidate_uid") as cleanup:
                result = campaign._trusted_startup_health(Path(tmp))
            self.assertFalse(result["passed"])
            self.assertIn("task-local PID boundary missing", result["failures"][0])
            launch.assert_not_called()
            cleanup.assert_not_called()

    def test_inherited_nproc_receipt_is_not_replaced_with_fixed_uid_quota(self):
        for inherited in ((-1, -1), (64, 1024), (123456, 123456)):
            with self.subTest(inherited=inherited):
                receipt = campaign._startup_receipt(Path("/tmp/test"), inherited, PID_BOUNDARY)
                self.assertEqual(receipt["limits"]["RLIMIT_NPROC"], list(inherited))
                self.assertEqual(receipt["task_pid_boundary"]["max"], 128)

    def test_failed_health_skips_all_cases_before_candidate_staging(self):
        failed = {"passed": False, "status": "failed", "failures": ["trusted startup exited -5"]}
        with mock.patch.object(campaign.os, "geteuid", return_value=0), \
                mock.patch.object(campaign.sys, "platform", "linux"), \
                mock.patch.object(campaign, "_DirectoryEvents", return_value=fake_events()), \
                mock.patch.object(campaign, "_trusted_startup_health", return_value=failed) as health, \
                mock.patch.object(campaign, "_one_case") as candidate:
            result = campaign.run_codec_campaign(Path(__file__), Path("."))
        health.assert_called_once()
        candidate.assert_not_called()
        self.assertTrue(result["infrastructure_error"])
        self.assertEqual(result["failure_kind"], "infra_error")
        self.assertEqual(result["infrastructure_errors"], failed["failures"])
        self.assertFalse(result["sandbox_isolated"])
        self.assertEqual(result["cases"]["executions"], 0)
        self.assertEqual(result["cases"]["failed"], 0)
        self.assertEqual(result["cases"]["skipped"], result["cases"]["total"])
        self.assertEqual(result["failures"], [])

    def test_healthy_probe_does_not_promote_candidate_stderr_to_infrastructure(self):
        order = []

        def health(root):
            order.append("health")
            return {"passed": True, "status": "passed", "failures": []}

        def candidate(*args, **kwargs):
            self.assertEqual(order[0], "health")
            order.append("candidate")
            return {"passed": False, "name": "candidate", "problems": ["candidate terminated by signal 5"],
                    "returncode": -5, "stderr": "rosetta error: mmap_anonymous_rw mmap failed, size=1000",
                    "infrastructure_error": False, "executed": True}

        with mock.patch.object(campaign.os, "geteuid", return_value=0), \
                mock.patch.object(campaign.sys, "platform", "linux"), \
                mock.patch.object(campaign, "_DirectoryEvents", return_value=fake_events()), \
                mock.patch.object(campaign, "_cases", return_value=[]), \
                mock.patch.object(campaign, "_trusted_startup_health", side_effect=health), \
                mock.patch.object(campaign, "_one_case", side_effect=candidate):
            result = campaign.run_codec_campaign(Path(__file__), Path("."))
        self.assertEqual(order, ["health", "candidate"])
        self.assertFalse(result["infrastructure_error"])
        self.assertEqual(result["failure_kind"], "candidate_failure")
        self.assertEqual(result["cases"]["executions"], 1)
        self.assertEqual(result["cases"]["failed"], 1)


if __name__ == "__main__":
    unittest.main()
