"""Host-only adversarial checks for descriptor-based native evidence export.

No Docker, simulator, compiler, or candidate process is launched by these tests.
"""
from __future__ import annotations

from contextlib import ExitStack
import hashlib
import os
from pathlib import Path
import socket
import stat
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest import mock

import native_evidence as evidence


ROOT_FILES = frozenset({
    "build.ys", "source.il", "normalized.il", "model.cc", "normalized.v",
    "yosys.log", "compile.log", "simulate.log", "proof.log", "native.json",
    "stage_metrics.json", "rows.jsonl", "capture.jsonl",
})
PROOF_FILES = frozenset({
    "preservation.json", "preservation_prepare.ys", "boundary_prepare.log",
    "boundary_before.json", "boundary_after.json", "boundary.il",
    "boundary_miter.json", "boundary_miter_checked.json", "boundary_validation.json",
    "partition_manifest.json", "partition_miter.json", "partition_receipts.json",
    "partition_batch.ys", "partition_batch.log", "active_partition_cone.json",
})


class NativeEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="capture26-evidence-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.output = self.root / "output"
        self.destination = self.root / "destination"
        self.output.mkdir(mode=0o755)
        self.destination.mkdir(mode=0o700)
        self.destination.chmod(0o700)
        self.worker_log = self.destination / "worker.log"
        self.worker_log.write_bytes(b"worker diagnostic\n")
        self.worker_log.chmod(0o600)

    def put(self, relative, data=b"diagnostic\n"):
        path = self.output / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def export(self, *, proof=True, deadline=None, worker_log=None):
        return evidence.export_native_evidence(
            self.output, self.destination, proof=proof,
            deadline=time.monotonic() + 30 if deadline is None else deadline,
            worker_log=self.worker_log if worker_log is None else worker_log,
        )

    def caps(self, **values):
        stack = ExitStack()
        for name, value in values.items():
            stack.enter_context(mock.patch.object(evidence, name, value))
        return stack

    def empty_worker(self):
        self.worker_log.write_bytes(b"")

    def assert_manifest(self, manifest, expected):
        self.assertEqual(manifest["status"], "completed")
        self.assertEqual(set(manifest["files"]), set(expected))
        self.assertEqual(manifest["file_count"], len(expected))
        self.assertEqual(manifest["bytes"], sum(map(len, expected.values())))
        for relative, content in expected.items():
            self.assertEqual(manifest["files"][relative], {
                "sha256": hashlib.sha256(content).hexdigest(), "bytes": len(content),
            })
            self.assertEqual((self.destination / relative).read_bytes(), content)

    def test_frozen_name_and_capacity_contract(self):
        self.assertEqual(evidence.ROOT_FILES, ROOT_FILES)
        self.assertEqual(evidence.PROOF_FILES, PROOF_FILES)
        self.assertEqual(evidence.ORDINARY_BYTES, 8 * 1024 * 1024)
        self.assertEqual(evidence.PROOF_BYTES, 96 * 1024 * 1024)
        self.assertEqual(evidence.PROOF_FILE_BYTES, 32 * 1024 * 1024)
        self.assertEqual(evidence.WORKER_LOG_BYTES, 12 * 1024 * 1024)
        self.assertEqual(evidence.TOTAL_BYTES, 128 * 1024 * 1024)
        self.assertEqual(evidence.MAX_PROOF_FILES, 256)
        self.assertEqual(evidence.CHUNK_BYTES, 65536)

    def test_complete_agreed_tree_is_copied_and_hashed(self):
        expected = {"worker.log": self.worker_log.read_bytes()}
        for relative in sorted(ROOT_FILES) + ["proof/" + x for x in sorted(PROOF_FILES)]:
            content = (relative + "\n").encode()
            self.put(relative, content)
            expected[relative] = content
        for suffix in ("sat.log", "stat.log", "counterexample.json"):
            relative = "proof/parts/task26_group_0000." + suffix
            self.put(relative, suffix.encode())
            expected[relative] = suffix.encode()
        manifest = self.export()
        self.assert_manifest(manifest, expected)
        self.assertEqual(manifest["ordinary_bytes"], sum(len(expected[x]) for x in ROOT_FILES))
        self.assertEqual(manifest["proof_bytes"], sum(len(v) for k, v in expected.items() if k.startswith("proof/")))
        self.assertEqual(manifest["proof_file_count"], 18)
        self.assertEqual(manifest["worker_log_bytes"], len(expected["worker.log"]))

    def test_empty_output_is_safe_partial_export(self):
        self.assert_manifest(self.export(proof=False), {"worker.log": self.worker_log.read_bytes()})

    def test_partial_source_tree_and_binary_empty_leaves(self):
        binary = bytes(range(256)) + b"\x00\xff\n"
        self.put("model.cc", binary)
        self.put("compile.log", b"")
        self.assert_manifest(self.export(proof=False), {
            "worker.log": self.worker_log.read_bytes(), "model.cc": binary, "compile.log": b"",
        })

    def test_partial_proof_tree_requires_no_proof_outcome(self):
        self.put("proof/preservation.json", b"not json: failed stage diagnostic")
        result = self.export()
        self.assertEqual(result["proof_file_count"], 1)
        self.assertEqual((self.destination / "proof/preservation.json").read_bytes(), b"not json: failed stage diagnostic")

    def test_group_edge_names_are_accepted(self):
        self.put("proof/parts/task26_group_0000.sat.log")
        self.put("proof/parts/task26_group_9999.counterexample.json")
        self.assertEqual(self.export()["proof_file_count"], 2)

    def test_named_proof_leaf_above_twelve_mib_is_preserved(self):
        size = 12 * 1024 * 1024 + 1
        path = self.put("proof/partition_miter.json", b"")
        with path.open("wb") as stream:
            stream.truncate(size)
        result = self.export()
        self.assertEqual(result["files"]["proof/partition_miter.json"], {
            "bytes": size, "sha256": hashlib.sha256(b"\0" * size).hexdigest(),
        })
        self.assertEqual((self.destination / "proof/partition_miter.json").stat().st_size, size)

    def test_destination_permissions_under_restrictive_umask(self):
        self.put("native.json").chmod(0o777)
        self.put("proof/parts/task26_group_0000.sat.log").chmod(0o777)
        before = os.umask(0o077)
        try:
            self.export()
        finally:
            os.umask(before)
        for path in [self.destination] + list(self.destination.rglob("*")):
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o700 if path.is_dir() else 0o600)

    def test_unknown_root_leaf_is_rejected(self):
        self.put("unexpected.log")
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_unknown_proof_leaf_is_rejected(self):
        self.put("proof/unexpected.log")
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_proof_subtree_is_rejected_when_not_requested(self):
        (self.output / "proof").mkdir()
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export(proof=False)

    def test_unknown_and_hidden_directories_are_rejected(self):
        for relative in (".hidden", "unknown", "proof/.hidden", "proof/other", "proof/parts/extra"):
            with self.subTest(relative=relative):
                path = self.output / relative
                path.mkdir(parents=True)
                with self.assertRaises(evidence.NativeEvidenceError):
                    self.export()
                path.rmdir()
                self.remove_exported_proof()

    def remove_exported_proof(self):
        # Fixture-only removal: every item below was created in this temporary directory.
        parts = self.destination / "proof/parts"
        if parts.exists():
            parts.rmdir()
        proof = self.destination / "proof"
        if proof.exists():
            proof.rmdir()

    def test_malformed_group_filenames_are_rejected(self):
        for name in ("task26_group_000.sat.log", "task26_group_00000.sat.log",
                     "task26_group_-001.sat.log", "task26_group_0000.sat.log.extra",
                     "task26_group_0000.unknown", "task26_group_１２３４.sat.log"):
            with self.subTest(name=name):
                path = self.put("proof/parts/" + name)
                with self.assertRaises(evidence.NativeEvidenceError):
                    self.export()
                path.unlink()
                self.remove_exported_proof()

    def test_output_root_symlink_is_rejected(self):
        original = self.output
        self.output = self.root / "output-link"
        self.output.symlink_to(original, target_is_directory=True)
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_proof_directory_symlink_is_rejected(self):
        other = self.root / "elsewhere"
        other.mkdir()
        (self.output / "proof").symlink_to(other, target_is_directory=True)
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_parts_directory_symlink_is_rejected(self):
        other = self.root / "elsewhere"
        other.mkdir()
        (self.output / "proof").mkdir()
        (self.output / "proof/parts").symlink_to(other, target_is_directory=True)
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_leaf_symlink_cannot_read_external_target(self):
        target = self.root / "external"
        target.write_bytes(b"external secret")
        for relative in ("native.json", "proof/preservation.json", "proof/parts/task26_group_0000.sat.log"):
            with self.subTest(relative=relative):
                path = self.output / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.symlink_to(target)
                with self.assertRaises(evidence.NativeEvidenceError):
                    self.export()
                path.unlink()
                self.remove_exported_proof()
        self.assertEqual(target.read_bytes(), b"external secret")

    def test_dangling_symlink_is_rejected(self):
        (self.output / "native.json").symlink_to(self.root / "missing")
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_hardlink_to_external_file_is_rejected(self):
        external = self.root / "external"
        external.write_bytes(b"secret")
        os.link(external, self.output / "native.json")
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()
        self.assertFalse((self.destination / "native.json").exists())

    def test_hardlink_between_permitted_leaves_is_rejected(self):
        first = self.put("native.json")
        os.link(first, self.output / "stage_metrics.json")
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_fifo_leaf_rejected_without_blocking(self):
        os.mkfifo(self.output / "native.json")
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_socket_leaf_is_rejected(self):
        endpoint = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.addCleanup(endpoint.close)
        endpoint.bind(str(self.output / "native.json"))
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_directory_at_permitted_leaf_is_rejected(self):
        (self.output / "native.json").mkdir()
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_source_device_mismatch_is_rejected(self):
        path = self.put("native.json")
        inode = path.stat().st_ino
        real_fstat = os.fstat

        def changed_device(descriptor):
            info = real_fstat(descriptor)
            if info.st_ino != inode:
                return info
            fields = {name: getattr(info, name) for name in dir(info) if name.startswith("st_")}
            fields["st_dev"] += 1
            return SimpleNamespace(**fields)

        with mock.patch.object(evidence.os, "fstat", side_effect=changed_device), \
                self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_destination_collision_preserves_existing_file(self):
        self.put("native.json", b"candidate")
        target = self.destination / "native.json"
        target.write_bytes(b"keep this")
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()
        self.assertEqual(target.read_bytes(), b"keep this")

    def test_destination_symlink_collision_preserves_external_target(self):
        self.put("native.json", b"candidate")
        target = self.root / "external"
        target.write_bytes(b"keep this")
        (self.destination / "native.json").symlink_to(target)
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()
        self.assertEqual(target.read_bytes(), b"keep this")

    def test_destination_directory_collision_preserves_it(self):
        self.put("proof/preservation.json")
        (self.destination / "proof").mkdir()
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()
        self.assertTrue((self.destination / "proof").is_dir())

    def test_destination_symlink_and_nonprivate_mode_are_rejected(self):
        original = self.destination
        self.destination = self.root / "destination-link"
        self.destination.symlink_to(original, target_is_directory=True)
        self.worker_log = self.destination / "worker.log"
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()
        self.destination = original
        self.worker_log = original / "worker.log"
        original.chmod(0o755)
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_same_source_and_destination_is_rejected(self):
        self.output = self.destination
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_worker_log_must_be_exact_supervisor_location(self):
        other = self.root / "worker.log"
        other.write_bytes(b"other")
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export(worker_log=other)

    def test_worker_log_required(self):
        self.worker_log.unlink()
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_worker_log_symlink_or_hardlink_is_rejected(self):
        outside = self.root / "outside.log"
        outside.write_bytes(b"supervisor")
        self.worker_log.unlink()
        self.worker_log.symlink_to(outside)
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()
        self.worker_log.unlink()
        os.link(outside, self.worker_log)
        with self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_ordinary_aggregate_exact_limit(self):
        self.empty_worker()
        self.put("native.json", b"1234")
        self.put("compile.log", b"5678")
        with self.caps(ORDINARY_BYTES=8, CHUNK_BYTES=3):
            self.assertEqual(self.export()["ordinary_bytes"], 8)

    def test_ordinary_aggregate_one_byte_over(self):
        self.empty_worker()
        self.put("native.json", b"12345")
        self.put("compile.log", b"6789")
        with self.caps(ORDINARY_BYTES=8), self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_proof_aggregate_exact_limit(self):
        self.empty_worker()
        self.put("proof/preservation.json", b"1234")
        self.put("proof/boundary.il", b"5678")
        with self.caps(PROOF_BYTES=8, PROOF_FILE_BYTES=4, CHUNK_BYTES=3):
            self.assertEqual(self.export()["proof_bytes"], 8)

    def test_proof_aggregate_one_byte_over(self):
        self.empty_worker()
        self.put("proof/preservation.json", b"12345")
        self.put("proof/boundary.il", b"6789")
        with self.caps(PROOF_BYTES=8, PROOF_FILE_BYTES=5), self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_proof_leaf_exact_limit(self):
        self.put("proof/preservation.json", b"12345")
        with self.caps(PROOF_FILE_BYTES=5, CHUNK_BYTES=2):
            self.assertEqual(self.export()["proof_bytes"], 5)

    def test_proof_leaf_one_byte_over(self):
        self.put("proof/preservation.json", b"123456")
        with self.caps(PROOF_FILE_BYTES=5), self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_worker_log_exact_limit(self):
        self.worker_log.write_bytes(b"12345")
        inode = self.worker_log.stat().st_ino
        with self.caps(WORKER_LOG_BYTES=5, CHUNK_BYTES=2):
            self.assertEqual(self.export()["worker_log_bytes"], 5)
        self.assertEqual(self.worker_log.stat().st_ino, inode)

    def test_worker_log_one_byte_over(self):
        self.worker_log.write_bytes(b"123456")
        with self.caps(WORKER_LOG_BYTES=5), self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_retained_total_exact_limit_includes_worker_log(self):
        self.worker_log.write_bytes(b"123")
        self.put("native.json", b"4567")
        self.put("proof/preservation.json", b"89012")
        with self.caps(TOTAL_BYTES=12, CHUNK_BYTES=2):
            self.assertEqual(self.export()["bytes"], 12)

    def test_retained_total_one_byte_over_includes_worker_log(self):
        self.worker_log.write_bytes(b"123")
        self.put("native.json", b"4567")
        self.put("proof/preservation.json", b"890123")
        with self.caps(TOTAL_BYTES=12), self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_proof_file_count_exact_limit(self):
        self.put("proof/preservation.json")
        self.put("proof/parts/task26_group_0000.sat.log")
        with self.caps(MAX_PROOF_FILES=2):
            self.assertEqual(self.export()["proof_file_count"], 2)

    def test_proof_file_count_includes_fixed_and_group_leaves(self):
        self.put("proof/preservation.json")
        self.put("proof/parts/task26_group_0000.sat.log")
        self.put("proof/parts/task26_group_0001.sat.log")
        with self.caps(MAX_PROOF_FILES=2), self.assertRaises(evidence.NativeEvidenceError):
            self.export()

    def test_enumeration_stops_at_member_limit(self):
        for number in range(3):
            self.put(f"proof/parts/task26_group_{number:04d}.sat.log")
        with self.caps(MAX_PROOF_FILES=2), self.assertRaisesRegex(evidence.NativeEvidenceError, "member capacity"):
            self.export()
        self.assertEqual(list((self.destination / "proof/parts").iterdir()), [])

    def test_expired_deadline_prevents_any_source_open(self):
        with mock.patch.object(evidence.os, "open") as opened, \
                self.assertRaisesRegex(evidence.NativeEvidenceError, "deadline"):
            self.export(deadline=time.monotonic() - 1)
        opened.assert_not_called()

    def test_nonfinite_deadline_is_invalid_before_any_source_open(self):
        for deadline in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(deadline=deadline), \
                    mock.patch.object(evidence.os, "open") as opened, \
                    self.assertRaises(evidence.NativeEvidenceError):
                self.export(deadline=deadline)
            opened.assert_not_called()

    def test_invalid_deadline_type_is_invalid_before_any_source_open(self):
        for deadline in (None, "later", True, False):
            with self.subTest(deadline=deadline), \
                    mock.patch.object(evidence.os, "open") as opened, \
                    self.assertRaises(evidence.NativeEvidenceError):
                evidence.export_native_evidence(
                    self.output, self.destination, proof=True, deadline=deadline,
                    worker_log=self.worker_log)
            opened.assert_not_called()

    def test_nonboolean_proof_mode_is_invalid_before_any_source_open(self):
        for proof in (1, 0, "true", "false", None):
            with self.subTest(proof=proof), \
                    mock.patch.object(evidence.os, "open") as opened, \
                    self.assertRaises(evidence.NativeEvidenceError):
                self.export(proof=proof)
            opened.assert_not_called()

    def test_short_writes_are_retried(self):
        self.put("native.json", b"abcdefg")
        real_write = os.write

        def short_write(descriptor, content):
            return real_write(descriptor, content[:2])

        with mock.patch.object(evidence.os, "write", side_effect=short_write):
            self.assertEqual(self.export()["ordinary_bytes"], 7)
        self.assertEqual((self.destination / "native.json").read_bytes(), b"abcdefg")

    def test_final_name_is_unpublished_until_all_bytes_are_copied(self):
        self.put("native.json", b"abcdefg")
        real_write = os.write
        writes = []

        def inspect_unpublished(descriptor, content):
            self.assertFalse((self.destination / "native.json").exists())
            self.assertEqual(len(list(self.destination.glob(".native-copy-*"))), 1)
            writes.append(len(content))
            return real_write(descriptor, content)

        with self.caps(CHUNK_BYTES=2), \
                mock.patch.object(evidence.os, "write", side_effect=inspect_unpublished):
            self.export()
        self.assertGreater(len(writes), 1)
        self.assertEqual((self.destination / "native.json").read_bytes(), b"abcdefg")
        self.assertEqual(list(self.destination.glob(".native-copy-*")), [])

    def test_deadline_during_copy_leaves_no_published_or_temporary_leaf(self):
        self.put("native.json", b"abcdefg")
        real_write = os.write
        now = [0.0]

        def expire_after_write(descriptor, content):
            written = real_write(descriptor, content)
            now[0] = 2.0
            return written

        with self.caps(CHUNK_BYTES=2), \
                mock.patch.object(evidence.time, "monotonic", side_effect=lambda: now[0]), \
                mock.patch.object(evidence.os, "write", side_effect=expire_after_write), \
                self.assertRaisesRegex(evidence.NativeEvidenceError, "deadline"):
            self.export(deadline=1.0)
        self.assertFalse((self.destination / "native.json").exists())
        self.assertEqual(list(self.destination.glob(".native-copy-*")), [])

    def test_zero_write_is_invalid_and_partial_leaf_removed(self):
        self.put("native.json", b"abcdefg")
        with mock.patch.object(evidence.os, "write", return_value=0), \
                self.assertRaises(evidence.NativeEvidenceError):
            self.export()
        self.assertFalse((self.destination / "native.json").exists())

    def test_write_error_is_invalid_and_partial_leaf_removed(self):
        self.put("native.json", b"abcdefg")
        with mock.patch.object(evidence.os, "write", side_effect=OSError("disk full")), \
                self.assertRaises(evidence.NativeEvidenceError):
            self.export()
        self.assertFalse((self.destination / "native.json").exists())

    def mutation_during_read(self, mutate):
        path = self.put("native.json", b"abcdef")
        inode = path.stat().st_ino
        real_read = os.read
        changed = False

        def read_then_change(descriptor, amount):
            nonlocal changed
            chunk = real_read(descriptor, amount)
            if not changed and os.fstat(descriptor).st_ino == inode:
                changed = True
                mutate(path)
            return chunk

        with self.caps(CHUNK_BYTES=2), \
                mock.patch.object(evidence.os, "read", side_effect=read_then_change), \
                self.assertRaises(evidence.NativeEvidenceError):
            self.export()
        self.assertTrue(changed)
        self.assertFalse((self.destination / "native.json").exists())

    def test_growth_during_copy_is_rejected(self):
        def grow(path):
            with path.open("ab") as stream:
                stream.write(b"more")
        self.mutation_during_read(grow)

    def test_shrink_during_copy_is_rejected(self):
        def shrink(path):
            with path.open("r+b") as stream:
                stream.truncate(1)
        self.mutation_during_read(shrink)

    def test_in_place_same_size_mutation_is_rejected(self):
        def change(path):
            with path.open("r+b") as stream:
                stream.write(b"ABCDEF")
        self.mutation_during_read(change)

    def test_name_replacement_during_copy_is_rejected(self):
        def replace(path):
            path.unlink()
            path.write_bytes(b"abcdef")
        self.mutation_during_read(replace)

    def test_read_error_is_invalid_and_partial_leaf_removed(self):
        path = self.put("native.json", b"abcdef")
        inode = path.stat().st_ino
        real_read = os.read

        def read_failure(descriptor, amount):
            if os.fstat(descriptor).st_ino == inode:
                raise OSError("fixture read failure")
            return real_read(descriptor, amount)

        with mock.patch.object(evidence.os, "read", side_effect=read_failure), \
                self.assertRaises(evidence.NativeEvidenceError):
            self.export()
        self.assertFalse((self.destination / "native.json").exists())

    def test_regular_file_swapped_to_symlink_before_open_is_rejected(self):
        path = self.put("native.json")
        external = self.root / "external"
        external.write_bytes(b"secret")
        real_open = os.open
        swapped = False

        def swap_before_open(name, flags, *args, **kwargs):
            nonlocal swapped
            if name == "native.json" and not swapped:
                swapped = True
                path.unlink()
                path.symlink_to(external)
            return real_open(name, flags, *args, **kwargs)

        with mock.patch.object(evidence.os, "open", side_effect=swap_before_open), \
                self.assertRaises(evidence.NativeEvidenceError):
            self.export()
        self.assertTrue(swapped)
        self.assertFalse((self.destination / "native.json").exists())

    def test_regular_file_swapped_to_fifo_before_open_is_rejected(self):
        path = self.put("native.json")
        real_open = os.open
        swapped = False

        def swap_before_open(name, flags, *args, **kwargs):
            nonlocal swapped
            if name == "native.json" and not swapped:
                swapped = True
                path.unlink()
                os.mkfifo(path)
                self.assertTrue(flags & os.O_NONBLOCK)
            return real_open(name, flags, *args, **kwargs)

        with mock.patch.object(evidence.os, "open", side_effect=swap_before_open), \
                self.assertRaises(evidence.NativeEvidenceError):
            self.export()
        self.assertTrue(swapped)


if __name__ == "__main__":
    unittest.main()
