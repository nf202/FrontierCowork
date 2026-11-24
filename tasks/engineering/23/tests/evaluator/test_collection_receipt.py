"""Host-only checks for sealed Harbor artifact transport and its receipt."""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from collection_receipt import ARTIFACTS, ReceiptFailure, validate_receipt
from evaluate import CandidateFailure, snapshot


class CollectionReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="capture26-receipt-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.seal = self.root / "seal"
        self.candidate = self.seal / "candidate"
        self.candidate.mkdir(parents=True)
        self.receipt = self.seal / "receipt.json"
        self.document = {
            "schema": 1, "task_id": "26", "source_root": "/work", "candidate_uid": 65534,
            "candidate_processes_quiescent": True, "artifacts": {},
        }
        for relative in ARTIFACTS:
            artifact = self.candidate / relative
            artifact.parent.mkdir(parents=True, exist_ok=True)
            content = ("# Collected fixture: " + relative + "\n").encode("utf-8")
            artifact.write_bytes(content)
            self.document["artifacts"][relative] = {
                "status": "present", "size": len(content), "sha256": hashlib.sha256(content).hexdigest(),
            }
        self.write_receipt()

    def write_receipt(self, document=None):
        self.receipt.write_text(json.dumps(self.document if document is None else document), encoding="utf-8")

    def assert_invalid(self, document=None):
        if document is not None:
            self.write_receipt(document)
        with self.assertRaises(ReceiptFailure):
            validate_receipt(self.seal)

    def test_matching_receipt_validates_all_four_collected_files(self):
        self.assertEqual(validate_receipt(self.seal), self.document)

    def test_missing_receipt_is_invalid(self):
        self.receipt.unlink()
        self.assert_invalid()

    def test_malformed_or_nonobject_receipt_is_invalid(self):
        for content in (b"{", b"\xff", b"null", b"[]", b'"approved"', b"true", b"1"):
            with self.subTest(content=content):
                self.receipt.write_bytes(content)
                self.assert_invalid()

    def test_oversized_receipt_is_invalid(self):
        self.receipt.write_bytes(b" " * (128 * 1024 + 1))
        self.assert_invalid()

    def test_missing_lifecycle_declarations_are_invalid(self):
        for key in ("schema", "task_id", "source_root", "candidate_uid", "candidate_processes_quiescent"):
            with self.subTest(key=key):
                document = deepcopy(self.document)
                del document[key]
                self.assert_invalid(document)

    def test_lifecycle_values_and_types_are_validated(self):
        invalid = {
            "schema": (True, "1", 1.0, 0, 2, None),
            "task_id": (26, "25", None),
            "source_root": ("/work/", "/tmp", None),
            "candidate_uid": (True, "65534", 65534.0, 0, None),
            "candidate_processes_quiescent": (False, 1, "true", None),
        }
        for key, values in invalid.items():
            for value in values:
                with self.subTest(key=key, value=value):
                    document = deepcopy(self.document)
                    document[key] = value
                    self.assert_invalid(document)

    def test_artifact_mapping_must_have_exact_paths(self):
        for change in ("absent", "missing", "extra", "renamed", "list", "null"):
            with self.subTest(change=change):
                document = deepcopy(self.document)
                artifacts = document["artifacts"]
                if change == "absent":
                    del document["artifacts"]
                elif change == "missing":
                    del artifacts["release.md"]
                elif change == "extra":
                    artifacts["extra.md"] = {"status": "missing"}
                elif change == "renamed":
                    artifacts["./release.md"] = artifacts.pop("release.md")
                else:
                    document["artifacts"] = [] if change == "list" else None
                self.assert_invalid(document)

    def test_artifact_records_and_statuses_must_be_valid(self):
        for value in (None, [], True, "present", {}, {"status": "Present"},
                      {"status": ""}, {"status": True}, {"status": []}):
            with self.subTest(value=value):
                document = deepcopy(self.document)
                document["artifacts"]["release.md"] = value
                self.assert_invalid(document)

    def test_present_size_requires_positive_bounded_integer(self):
        for size in (True, False, "1", 1.0, 0, -1, 1024 * 1024 + 1, None):
            with self.subTest(size=size):
                document = deepcopy(self.document)
                document["artifacts"]["release.md"]["size"] = size
                self.assert_invalid(document)

    def test_present_hash_requires_lowercase_sha256_string(self):
        for digest in (None, True, 1, "", "a" * 63, "a" * 65, "A" * 64, "g" * 64):
            with self.subTest(digest=digest):
                document = deepcopy(self.document)
                document["artifacts"]["release.md"]["sha256"] = digest
                self.assert_invalid(document)

    def test_present_records_require_both_size_and_hash(self):
        for field in ("size", "sha256"):
            with self.subTest(field=field):
                document = deepcopy(self.document)
                del document["artifacts"]["release.md"][field]
                self.assert_invalid(document)

    def test_altered_declared_size_or_hash_is_invalid(self):
        for field, value in (("size", 1), ("sha256", "f" * 64)):
            with self.subTest(field=field):
                document = deepcopy(self.document)
                document["artifacts"]["release.md"][field] = value
                self.assert_invalid(document)

    def test_content_tampering_is_detected_with_or_without_size_change(self):
        path = self.candidate / "release.md"
        original = path.read_bytes()
        for content in (b"x" * len(original), original + b"x", b""):
            with self.subTest(size=len(content)):
                path.write_bytes(content)
                self.assert_invalid()

    def test_missing_file_declared_present_is_invalid(self):
        (self.candidate / "release.md").unlink()
        self.assert_invalid()

    def test_oversized_file_is_invalid(self):
        (self.candidate / "release.md").write_bytes(b"x" * (1024 * 1024 + 1))
        self.assert_invalid()

    def test_missing_or_rejected_artifacts_validate_but_fail_candidate_snapshot(self):
        for status in ("missing", "rejected"):
            with self.subTest(status=status):
                path = self.candidate / "release.md"
                path.unlink(missing_ok=True)
                document = deepcopy(self.document)
                document["artifacts"]["release.md"] = {"status": status}
                if status == "rejected":
                    document["artifacts"]["release.md"]["reason"] = "Collector rejected a linked source."
                self.write_receipt(document)
                self.assertEqual(validate_receipt(self.seal), document)
                with self.assertRaisesRegex(CandidateFailure, "missing or nonregular"):
                    snapshot(self.candidate, self.root / ("snapshot-" + status))

    def test_absent_parent_for_missing_artifact_is_valid(self):
        (self.candidate / "rtl/capture_bridge.sv").unlink()
        (self.candidate / "rtl").rmdir()
        self.document["artifacts"]["rtl/capture_bridge.sv"] = {"status": "missing"}
        self.write_receipt()
        self.assertEqual(validate_receipt(self.seal), self.document)

    def test_rejected_artifacts_require_nonempty_written_reasons(self):
        (self.candidate / "release.md").unlink()
        for item in ({"status": "rejected"}, *(
                {"status": "rejected", "reason": reason} for reason in (None, True, 1, [], "", " \n\t"))):
            with self.subTest(item=item):
                document = deepcopy(self.document)
                document["artifacts"]["release.md"] = item
                self.assert_invalid(document)

    def test_missing_or_rejected_status_cannot_hide_existing_artifact(self):
        for status in ("missing", "rejected"):
            with self.subTest(status=status):
                document = deepcopy(self.document)
                document["artifacts"]["release.md"] = {"status": status, "reason": "Rejected source."}
                self.assert_invalid(document)

    def test_symbolic_receipt_file_is_invalid(self):
        target = self.root / "linked-receipt.json"
        self.receipt.rename(target)
        self.receipt.symlink_to(target)
        self.assert_invalid()

    def test_symbolic_artifact_file_is_invalid(self):
        path = self.candidate / "release.md"
        target = self.root / "linked-release.md"
        path.rename(target)
        path.symlink_to(target)
        self.assert_invalid()

    def test_dangling_artifact_link_is_invalid_even_when_declared_missing(self):
        path = self.candidate / "release.md"
        path.unlink()
        path.symlink_to(self.root / "absent.md")
        self.document["artifacts"]["release.md"] = {"status": "missing"}
        self.write_receipt()
        self.assert_invalid()

    def test_symbolic_artifact_parent_is_invalid(self):
        parent = self.candidate / "rtl"
        target = self.root / "linked-rtl"
        parent.rename(target)
        parent.symlink_to(target, target_is_directory=True)
        self.assert_invalid()

    def test_symbolic_candidate_directory_is_invalid(self):
        target = self.root / "linked-candidate"
        self.candidate.rename(target)
        self.candidate.symlink_to(target, target_is_directory=True)
        self.assert_invalid()

    def test_symbolic_seal_directory_is_invalid(self):
        alias = self.root / "seal-link"
        alias.symlink_to(self.seal, target_is_directory=True)
        with self.assertRaises(ReceiptFailure):
            validate_receipt(alias)

    def test_missing_seal_or_candidate_directory_is_invalid(self):
        with self.assertRaises(ReceiptFailure):
            validate_receipt(self.root / "absent-seal")
        self.candidate.rename(self.root / "displaced-candidate")
        self.assert_invalid()

    def test_nonregular_artifact_is_invalid(self):
        path = self.candidate / "release.md"
        path.unlink()
        path.mkdir()
        self.assert_invalid()


if __name__ == "__main__":
    unittest.main()
