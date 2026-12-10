"""Host-only checks for the measured native virtual-capacity repair."""
import resource
import unittest
from unittest import mock

import evaluate


class NativeAddressSpaceTests(unittest.TestCase):
    def collect(self, launch):
        with mock.patch.object(evaluate.ctypes, "CDLL") as library, \
                mock.patch.object(evaluate.os, "setgroups") as groups, \
                mock.patch.object(evaluate.os, "setgid") as gid, \
                mock.patch.object(evaluate.os, "setuid") as uid, \
                mock.patch.object(evaluate.resource, "setrlimit") as limits:
            library.return_value.prctl.return_value = 0
            launch()
            groups.assert_called_once_with([])
            gid.assert_called_once_with(65534)
            uid.assert_called_once_with(65534)
            return {call.args[0]: call.args[1] for call in limits.call_args_list}

    def test_default_is_still_hard_one_gib(self):
        limits = self.collect(evaluate.child_limits)
        self.assertEqual(limits[resource.RLIMIT_AS], (1024 ** 3,) * 2)
        self.assertEqual(limits[resource.RLIMIT_FSIZE], (12 * 1024 ** 2,) * 2)

    def test_native_regression_can_inherit_proof_ceiling_without_raising_initial_soft(self):
        default = self.collect(evaluate.child_limits)
        native = self.collect(evaluate.native_child_limits)
        self.assertEqual(native[resource.RLIMIT_AS], (1024 ** 3, 2 * 1024 ** 3))
        self.assertEqual(native[resource.RLIMIT_FSIZE], (32 * 1024 ** 2,) * 2)
        for key in (resource.RLIMIT_CORE, resource.RLIMIT_CPU,
                    resource.RLIMIT_NOFILE, resource.RLIMIT_NPROC):
            self.assertEqual(native[key], default[key])
        self.assertEqual(native[resource.RLIMIT_CPU], (100, 101))
        self.assertEqual(native[resource.RLIMIT_NOFILE], (96, 96))
        self.assertEqual(native[resource.RLIMIT_NPROC], (64, 64))

    def test_no_new_privileges_failure_does_not_change_identity_or_limits(self):
        with mock.patch.object(evaluate.ctypes, "CDLL") as library, \
                mock.patch.object(evaluate.os, "setgroups") as groups, \
                mock.patch.object(evaluate.resource, "setrlimit") as limits:
            library.return_value.prctl.return_value = -1
            with self.assertRaises(OSError):
                evaluate.native_child_limits()
            groups.assert_not_called()
            limits.assert_not_called()


if __name__ == "__main__":
    unittest.main()
