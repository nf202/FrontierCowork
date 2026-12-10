"""Host-only checks of bounded Harbor evidence publication; no native worker runs."""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest import mock

import harbor_evidence
from native_evidence import PROOF_FILES, ROOT_FILES


RUN_NAME = "capture26-evaluation-test1234"


class HarborEvidenceTests(unittest.TestCase):
    @contextmanager
    def fixture(self, *, create_run=True):
        with tempfile.TemporaryDirectory(prefix="capture26-export-test-") as temporary:
            root = Path(temporary)
            work, logs = root / "work", root / "logs"
            work.mkdir(mode=0o700)
            logs.mkdir(mode=0o700)
            run = work / RUN_NAME
            if create_run:
                run.mkdir(mode=0o700)
            yield work, run, logs / "evidence"

    def put(self, run, relative, content=b"retained evidence\x00\xff\n"):
        leaf = run / relative
        leaf.parent.mkdir(parents=True, exist_ok=True)
        leaf.write_bytes(content)
        return leaf

    def assert_unpublished(self, destination):
        self.assertFalse(destination.exists())
        self.assertFalse(destination.is_symlink())
        self.assertEqual(list(destination.parent.iterdir()), [])

    def test_exact_bytes_manifest_and_full_allowed_tree(self):
        with self.fixture() as (work, run, destination):
            submitted = ("rtl/capture_bridge.sv", "host/decode_capture.py",
                         "tests/regression.py", "release.md")
            campaigns = ("api1-w32-max32-source", "api2-w32-max32-source",
                         "api2-w64-max47-source", "api2-w64-max47-synth")
            paths = ["submitted/" + name for name in submitted]
            paths += ["probe.sv", "probe.jsonl", "trusted-isolation-canary", "submitted-regression.log"]
            paths += [name + ".jsonl" for name in campaigns]
            for name in ("probe-native", *campaigns):
                paths += [name + "/" + leaf for leaf in sorted(ROOT_FILES | {"worker.log"})]
            for name in ("probe-native", "api2-w64-max47-synth"):
                paths += [name + "/proof/" + leaf for leaf in sorted(PROOF_FILES)]
                paths += [name + "/proof/parts/task26_group_0000." + suffix
                          for suffix in ("sat.log", "stat.log", "counterexample.json")]
            expected = {}
            for index, relative in enumerate(paths):
                content = str(index).encode() + b"\x00\xff\n"
                self.put(run, relative, content)
                expected["work/" + RUN_NAME + "/" + relative] = content

            result = harbor_evidence.export_harbor_evidence(work, destination)
            manifest_bytes = (destination / "manifest.json").read_bytes()
            manifest = json.loads(manifest_bytes)
            self.assertEqual((manifest["schema"], manifest["task_id"], manifest["status"]), (1, "26", "completed"))
            self.assertEqual(manifest["files"], {
                name: {"sha256": hashlib.sha256(content).hexdigest(), "bytes": len(content)}
                for name, content in expected.items()
            })
            self.assertEqual(manifest["bytes"], sum(map(len, expected.values())))
            self.assertEqual(manifest["file_count"], len(expected))
            members = list(destination.rglob("*"))
            self.assertEqual(result, {
                "status": "completed", "manifest": "evidence/manifest.json",
                "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
                "bytes": manifest["bytes"] + len(manifest_bytes),
                "file_count": len(expected) + 1, "member_count": len(members),
                "evidence_dir": "evidence/work/" + RUN_NAME,
            })
            for relative, content in expected.items():
                self.assertEqual((destination / relative).read_bytes(), content)
            for member in members:
                self.assertEqual(stat.S_IMODE(member.stat().st_mode), 0o700 if member.is_dir() else 0o600)
            self.assertEqual(set(destination.parent.iterdir()), {destination})

    def test_partial_run_with_missing_submission_is_retained(self):
        with self.fixture() as (work, run, destination):
            (run / "submitted").mkdir()
            self.put(run, "probe-native/worker.log", b"native setup failed\n")
            result = harbor_evidence.export_harbor_evidence(work, destination)
            self.assertEqual(result["status"], "completed")
            self.assertEqual(result["file_count"], 2)
            self.assertEqual(list((destination / "work" / RUN_NAME / "submitted").iterdir()), [])

    def test_absent_work_returns_unavailable_without_publication(self):
        with self.fixture(create_run=False) as (work, run, destination):
            work.rmdir()
            self.assertEqual(harbor_evidence.export_harbor_evidence(work, destination), {
                "status": "unavailable", "reason": "evaluator work directory is absent",
            })
            self.assert_unpublished(destination)

    def test_empty_multiple_malformed_or_nondirectory_run_is_rejected(self):
        for names in ((), (RUN_NAME, "capture26-evaluation-other123"),
                      ("capture26-evaluation-short",), ("capture26-evaluation-TEST1234",)):
            with self.subTest(names=names), self.fixture(create_run=False) as (work, run, destination):
                for name in names:
                    (work / name).mkdir()
                with self.assertRaises(harbor_evidence.HarborEvidenceError):
                    harbor_evidence.export_harbor_evidence(work, destination)
                self.assert_unpublished(destination)
        with self.fixture(create_run=False) as (work, run, destination):
            run.write_bytes(b"not a directory")
            with self.assertRaises(harbor_evidence.HarborEvidenceError):
                harbor_evidence.export_harbor_evidence(work, destination)
            self.assert_unpublished(destination)

    def test_unknown_names_and_unapproved_proof_locations_are_rejected(self):
        paths = ("unexpected.log", "submitted/extra.txt", "probe-native/extra.log",
                 "probe-native/proof/extra.json", "probe-native/proof/parts/task26_group_1.sat.log",
                 "api2-w64-max47-source/proof/preservation.json", "submitted/rtl/extra/capture_bridge.sv")
        for relative in paths:
            with self.subTest(relative=relative), self.fixture() as (work, run, destination):
                self.put(run, relative)
                with self.assertRaises(harbor_evidence.HarborEvidenceError):
                    harbor_evidence.export_harbor_evidence(work, destination)
                self.assert_unpublished(destination)
        with self.fixture() as (work, run, destination):
            (run / "probe.sv").mkdir()
            with self.assertRaises(harbor_evidence.HarborEvidenceError):
                harbor_evidence.export_harbor_evidence(work, destination)
            self.assert_unpublished(destination)

    def test_symbolic_links_hardlinks_and_fifo_are_rejected(self):
        for kind in ("symlink", "hardlink", "fifo", "directory_symlink"):
            with self.subTest(kind=kind), self.fixture() as (work, run, destination):
                outside = work.parent / "outside"
                outside.write_bytes(b"must not be exported")
                leaf = run / "probe.sv"
                if kind == "symlink":
                    leaf.symlink_to(outside)
                elif kind == "hardlink":
                    os.link(outside, leaf)
                elif kind == "fifo":
                    os.mkfifo(leaf)
                else:
                    (run / "submitted").symlink_to(work.parent, target_is_directory=True)
                with self.assertRaises(harbor_evidence.HarborEvidenceError):
                    harbor_evidence.export_harbor_evidence(work, destination)
                self.assertEqual(outside.read_bytes(), b"must not be exported")
                self.assert_unpublished(destination)

    def test_work_root_symbolic_link_is_not_treated_as_missing(self):
        with self.fixture() as (work, run, destination):
            alias = work.parent / "alias"
            alias.symlink_to(work, target_is_directory=True)
            with self.assertRaises(harbor_evidence.HarborEvidenceError):
                harbor_evidence.export_harbor_evidence(alias, destination)
            self.assert_unpublished(destination)

    def test_total_bytes_limit_includes_manifest_and_accepts_exact_boundary(self):
        with self.fixture() as (work, run, destination):
            self.put(run, "probe.sv", b"abc")
            exact = harbor_evidence.export_harbor_evidence(work, destination)["bytes"]
        for cap, succeeds in ((exact - 1, False), (exact, True)):
            with self.subTest(cap=cap), self.fixture() as (work, run, destination):
                self.put(run, "probe.sv", b"abc")
                with mock.patch.object(harbor_evidence, "TOTAL_BYTES", cap):
                    if succeeds:
                        self.assertEqual(harbor_evidence.export_harbor_evidence(work, destination)["bytes"], exact)
                    else:
                        with self.assertRaises(harbor_evidence.HarborEvidenceError):
                            harbor_evidence.export_harbor_evidence(work, destination)
                        self.assert_unpublished(destination)

    def test_manifest_has_its_own_byte_limit(self):
        with self.fixture() as (work, run, destination):
            with mock.patch.object(harbor_evidence, "MANIFEST_BYTES", 1):
                with self.assertRaises(harbor_evidence.HarborEvidenceError):
                    harbor_evidence.export_harbor_evidence(work, destination)
            self.assert_unpublished(destination)

    def test_member_limit_counts_directories_and_manifest(self):
        for cap, succeeds in ((3, False), (4, True)):
            with self.subTest(cap=cap), self.fixture() as (work, run, destination):
                self.put(run, "probe.sv", b"x")
                with mock.patch.object(harbor_evidence, "MAX_MEMBERS", cap):
                    if succeeds:
                        self.assertEqual(harbor_evidence.export_harbor_evidence(work, destination)["member_count"], 4)
                    else:
                        with self.assertRaises(harbor_evidence.HarborEvidenceError):
                            harbor_evidence.export_harbor_evidence(work, destination)
                        self.assert_unpublished(destination)

    def test_each_leaf_class_enforces_exact_byte_boundary(self):
        classes = (("probe.sv", "ORDINARY_BYTES"), ("probe-native/worker.log", "ORDINARY_BYTES"),
                   ("submitted/rtl/capture_bridge.sv", "SUBMITTED_BYTES"),
                   ("probe-native/proof/preservation.json", "PROOF_BYTES"),
                   ("api2-w64-max47-synth/proof/parts/task26_group_0000.sat.log", "PROOF_BYTES"))
        for relative, constant in classes:
            for size in (4, 5):
                with self.subTest(relative=relative, size=size), self.fixture() as (work, run, destination):
                    self.put(run, relative, b"x" * size)
                    with mock.patch.object(harbor_evidence, constant, 4), mock.patch.object(harbor_evidence, "CHUNK_BYTES", 2):
                        if size == 4:
                            self.assertEqual(harbor_evidence.export_harbor_evidence(work, destination)["status"], "completed")
                        else:
                            with self.assertRaises(harbor_evidence.HarborEvidenceError):
                                harbor_evidence.export_harbor_evidence(work, destination)
                            self.assert_unpublished(destination)

    def test_existing_destination_is_never_replaced(self):
        with self.fixture() as (work, run, destination):
            destination.mkdir()
            sentinel = destination / "sentinel"
            sentinel.write_bytes(b"previous evidence")
            with self.assertRaises(harbor_evidence.HarborEvidenceError):
                harbor_evidence.export_harbor_evidence(work, destination)
            self.assertEqual(sentinel.read_bytes(), b"previous evidence")
            self.assertEqual(list(destination.iterdir()), [sentinel])
            self.assertEqual(list(destination.parent.iterdir()), [destination])

    def test_deadline_and_invalid_timeouts_fail_without_publication(self):
        for timeout in (0, -1, 31, True, float("inf"), float("nan")):
            with self.subTest(timeout=timeout), self.fixture() as (work, run, destination):
                with self.assertRaises(harbor_evidence.HarborEvidenceError):
                    harbor_evidence.export_harbor_evidence(work, destination, timeout=timeout)
                self.assert_unpublished(destination)
        with self.fixture() as (work, run, destination):
            with mock.patch.object(harbor_evidence.time, "monotonic", side_effect=[0.0, 31.0]):
                with self.assertRaises(harbor_evidence.HarborEvidenceError):
                    harbor_evidence.export_harbor_evidence(work, destination)
            self.assert_unpublished(destination)

    def test_source_change_during_read_cleans_stage_and_does_not_publish(self):
        with self.fixture() as (work, run, destination):
            source = self.put(run, "probe.sv", b"original")
            real_read = os.read
            changed = False

            def changing_read(descriptor, length):
                nonlocal changed
                content = real_read(descriptor, length)
                if content and not changed:
                    changed = True
                    source.write_bytes(b"modified")
                return content

            with mock.patch.object(harbor_evidence.os, "read", side_effect=changing_read):
                with self.assertRaises(harbor_evidence.HarborEvidenceError):
                    harbor_evidence.export_harbor_evidence(work, destination)
            self.assertTrue(changed)
            self.assert_unpublished(destination)

    def test_copy_io_failure_cleans_stage_and_does_not_publish(self):
        with self.fixture() as (work, run, destination):
            self.put(run, "probe.sv")
            with mock.patch.object(harbor_evidence.os, "read", side_effect=OSError("read failed")):
                with self.assertRaises(harbor_evidence.HarborEvidenceError):
                    harbor_evidence.export_harbor_evidence(work, destination)
            self.assert_unpublished(destination)


if __name__ == "__main__":
    unittest.main()
