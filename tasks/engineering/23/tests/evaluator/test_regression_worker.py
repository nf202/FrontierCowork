"""Host-only log worker checks using harmless local Python subprocesses."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import regression_worker
from regression_worker import RegressionWorkerError, run_logged


class LoggedWorkerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="capture26-logged-worker-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.log = self.root / "worker.log"
        self.cleanup = mock.Mock()

    def run_script(self, script, *, timeout=3, limit_bytes=12 * 1024 * 1024, cleanup=None):
        return run_logged(
            [sys.executable, "-I", "-c", script], cwd=self.root, env=dict(os.environ),
            log=self.log, timeout=timeout, preexec_fn=None,
            cleanup=self.cleanup if cleanup is None else cleanup, limit_bytes=limit_bytes,
        )

    def test_binary_combined_output_and_nonzero_exit_keep_private_log(self):
        self.log.write_bytes(b"old log must be replaced")
        self.log.chmod(0o666)
        result = self.run_script("import os; os.write(1,b'out\\x00'); os.write(2,b'err\\xff'); raise SystemExit(7)")
        self.assertEqual(self.log.read_bytes(), b"out\x00err\xff")
        self.assertEqual(self.log.stat().st_mode & 0o777, 0o600)
        self.assertEqual(result["returncode"], 7)
        self.assertFalse(result["timed_out"])
        self.assertFalse(result["capacity_exceeded"])
        self.assertGreaterEqual(result["seconds"], 0)
        self.cleanup.assert_called_once_with()

    def test_exact_limit_is_accepted_and_one_extra_byte_is_bounded(self):
        for count in (4096, 4097):
            with self.subTest(count=count):
                result = self.run_script(f"import os; os.write(1,b'x'*{count})", limit_bytes=4096)
                self.assertEqual(self.log.read_bytes(), b"x" * 4096)
                self.assertEqual(result["capacity_exceeded"], count > 4096)
                self.assertFalse(result["timed_out"])
                if count == 4096:
                    self.assertEqual(result["returncode"], 0)

    def test_combined_stdout_stderr_capacity_stops_flood(self):
        result = self.run_script(
            "import os\nwhile True:\n os.write(1,b'o'*8192)\n os.write(2,b'e'*8192)",
            limit_bytes=20_000,
        )
        self.assertTrue(result["capacity_exceeded"])
        self.assertFalse(result["timed_out"])
        self.assertEqual(self.log.stat().st_size, 20_000)
        self.cleanup.assert_called_once_with()

    def test_silent_child_times_out(self):
        result = self.run_script("import time; time.sleep(10)", timeout=0.3)
        self.assertTrue(result["timed_out"])
        self.assertFalse(result["capacity_exceeded"])
        self.assertLess(result["seconds"], 3)
        self.assertEqual(self.log.read_bytes(), b"")
        self.cleanup.assert_called_once_with()

    def test_closed_stdout_does_not_hide_running_child(self):
        result = self.run_script("import os,time; os.close(1); os.close(2); time.sleep(10)", timeout=0.3)
        self.assertTrue(result["timed_out"])
        self.assertFalse(result["capacity_exceeded"])
        self.cleanup.assert_called_once_with()

    def test_descendant_held_pipe_does_not_delay_completed_parent(self):
        result = self.run_script(
            "import os,subprocess,sys; "
            "subprocess.Popen([sys.executable,'-I','-c','import time; time.sleep(10)']); "
            "os.write(1,b'finished')",
        )
        self.assertEqual(result["returncode"], 0)
        self.assertFalse(result["timed_out"])
        self.assertEqual(self.log.read_bytes(), b"finished")
        self.assertLess(result["seconds"], 2)
        self.cleanup.assert_called_once_with()

    def test_group_kill_then_bounded_wait_then_uid_cleanup(self):
        events = []
        real_popen, real_killpg = subprocess.Popen, os.killpg

        def popen(*args, **kwargs):
            self.assertIs(kwargs["stdout"], subprocess.PIPE)
            self.assertIs(kwargs["stderr"], subprocess.STDOUT)
            self.assertTrue(kwargs["start_new_session"])
            process = real_popen(*args, **kwargs)
            real_wait = process.wait

            def wait(*, timeout):
                events.append("wait")
                self.assertEqual(timeout, 2)
                return real_wait(timeout=timeout)

            process.wait = wait
            return process

        def killpg(pid, sig):
            events.append("killpg")
            return real_killpg(pid, sig)

        with mock.patch.object(regression_worker.subprocess, "Popen", side_effect=popen), \
                mock.patch.object(regression_worker.os, "killpg", side_effect=killpg):
            self.run_script("pass", cleanup=lambda: events.append("cleanup"))
        self.assertEqual(events, ["killpg", "wait", "cleanup"])

    def test_launch_failure_still_runs_uid_cleanup(self):
        with mock.patch.object(regression_worker.subprocess, "Popen", side_effect=OSError("launch failed")), \
                self.assertRaisesRegex(RegressionWorkerError, "launch failed"):
            self.run_script("pass")
        self.cleanup.assert_called_once_with()

    def test_log_open_failure_still_runs_uid_cleanup(self):
        self.log = self.root / "missing" / "worker.log"
        with self.assertRaises(RegressionWorkerError):
            self.run_script("pass")
        self.cleanup.assert_called_once_with()

    def test_log_write_failure_still_runs_uid_cleanup(self):
        with mock.patch.object(regression_worker, "_write_all", side_effect=OSError("device full")), \
                self.assertRaisesRegex(RegressionWorkerError, "device full"):
            self.run_script("print('output')")
        self.cleanup.assert_called_once_with()

    def test_pipe_read_failure_still_runs_uid_cleanup(self):
        real_read = os.read

        def fail_pipe_read(descriptor, count):
            # Popen also reads its separate exec-error pipe during launch.
            if count == 64 * 1024:
                raise OSError("pipe capture failed")
            return real_read(descriptor, count)

        with mock.patch.object(regression_worker.os, "read", side_effect=fail_pipe_read), \
                self.assertRaisesRegex(RegressionWorkerError, "pipe capture failed"):
            self.run_script("print('output')")
        self.cleanup.assert_called_once_with()

    def test_selector_failure_still_runs_uid_cleanup(self):
        with mock.patch.object(regression_worker.selectors, "DefaultSelector", side_effect=OSError("selector failed")), \
                self.assertRaisesRegex(RegressionWorkerError, "selector failed"):
            self.run_script("pass")
        self.cleanup.assert_called_once_with()

    def test_group_cleanup_failure_still_runs_uid_cleanup(self):
        real_killpg = os.killpg

        def kill_then_fail(pid, sig):
            try:
                real_killpg(pid, sig)
            except ProcessLookupError:
                pass
            raise OSError("group cleanup failed")

        with mock.patch.object(regression_worker.os, "killpg", side_effect=kill_then_fail), \
                self.assertRaisesRegex(RegressionWorkerError, "group cleanup failed"):
            self.run_script("pass")
        self.cleanup.assert_called_once_with()

    def test_wait_failure_still_runs_uid_cleanup(self):
        real_popen = subprocess.Popen
        original_waits = []

        def popen(*args, **kwargs):
            process = real_popen(*args, **kwargs)
            original_waits.append(process.wait)
            process.wait = mock.Mock(side_effect=subprocess.TimeoutExpired(args[0], 2))
            return process

        def cleanup():
            self.cleanup()
            original_waits[0](timeout=2)

        with mock.patch.object(regression_worker.subprocess, "Popen", side_effect=popen), \
                self.assertRaisesRegex(RegressionWorkerError, "process wait"):
            self.run_script("pass", cleanup=cleanup)
        self.cleanup.assert_called_once_with()

    def test_uid_cleanup_failure_cannot_return_success(self):
        self.cleanup.side_effect = RuntimeError("UID cleanup failed")
        with self.assertRaisesRegex(RegressionWorkerError, "UID cleanup failed"):
            self.run_script("pass")
        self.cleanup.assert_called_once_with()

    def test_interrupted_wait_still_cleans_uid_and_closes_pipe(self):
        real_popen = subprocess.Popen
        processes = []
        original_waits = []

        def popen(*args, **kwargs):
            process = real_popen(*args, **kwargs)
            processes.append(process)
            original_waits.append(process.wait)
            process.wait = mock.Mock(side_effect=KeyboardInterrupt)
            return process

        def cleanup():
            self.cleanup()
            original_waits[0](timeout=2)

        with mock.patch.object(regression_worker.subprocess, "Popen", side_effect=popen), \
                self.assertRaises(KeyboardInterrupt):
            self.run_script("pass", cleanup=cleanup)
        self.cleanup.assert_called_once_with()
        self.assertTrue(processes[0].stdout.closed)


if __name__ == "__main__":
    unittest.main()
