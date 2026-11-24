"""Host-only checks for native result provenance; no compiler or Docker needed."""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from native_binding import NativeBindingError, validate_native_binding


HELPER_NAMES = (
    "run_native.py", "native_harness.cc", "preservation.py",
    "preservation_prepare.ys", "validate_state_boundary.py",
    "partition_boundary.py", "group_partition_boundary.py",
)
INPUT_NAMES = ("source.il", "normalized.il", "model.cc", "build.ys")


def binding(content):
    return {"sha256": hashlib.sha256(content).hexdigest(), "bytes": len(content)}


class NativeBindingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="capture26-binding-test-")
        self.addCleanup(self.temporary.cleanup)
        self.temporary_root = Path(self.temporary.name)
        self.fixture_number = 0
        self.make_fixture()

    def make_fixture(self, *, proof=True, synth=False, config=None):
        self.fixture_number += 1
        self.root = self.temporary_root / str(self.fixture_number)
        self.root.mkdir()
        self.config = config or {"width": 32, "max_bytes": 1, "api": 1}
        self.rtl_binding = binding(b"module capture_bridge; endmodule\n")
        self.stimulus_sha256 = binding(b'{"rst":1}\n')["sha256"]
        self.helpers = {name: binding((name + " fixture\n").encode())["sha256"]
                        for name in HELPER_NAMES}
        self.proof = proof
        self.synth = synth
        self.summary = {
            "status": "completed", "engine": "Yosys CXXRTL", **self.config,
            "variant": "coarse-synthesized" if synth else "source-lowered",
            "rtl_sha256": self.rtl_binding["sha256"],
            "stimulus_sha256": self.stimulus_sha256,
            "helper_sha256": dict(self.helpers),
            "synthesis_preservation": "proved" if proof else "not_requested",
        }
        for name in INPUT_NAMES:
            (self.root / name).write_text(name + " host fixture\n", encoding="utf-8")
        if proof:
            self.summary["preservation_receipt"] = "proof/preservation.json"
            self.proof_root = self.root / "proof"
            self.proof_root.mkdir()
            (self.proof_root / "parts").mkdir()
            (self.proof_root / "parts/part0.sat.log").write_text(
                "SAT proof finished - no model found: SUCCESS!\n", encoding="utf-8")
            self.partitions = {"complete": True, "expected_parts": 1, "proved_parts": 1}
            self.write_partitions(refresh=False)
            proof_helpers = {name: self.helpers[name] for name in HELPER_NAMES[2:]}
            inputs = {name: binding((self.root / name).read_bytes()) for name in INPUT_NAMES}
            # The retained export intentionally has no candidate.sv. Its binding
            # must come from the trusted candidate snapshot supplied by the caller.
            inputs["candidate.sv"] = dict(self.rtl_binding)
            self.report = {
                "schema": 1, "kind": "source_to_model_preservation", "status": "proved",
                "candidate_failure": False, "configuration": dict(self.config),
                "binding": {"configuration": dict(self.config), "inputs": inputs,
                            "helpers": dict(proof_helpers)},
                "helper_sha256": dict(proof_helpers), "expected_parts": 1, "proved_parts": 1,
            }
            self.refresh_artifacts()
        self.write_summary()

    def write_summary(self):
        (self.root / "native.json").write_text(json.dumps(self.summary), encoding="utf-8")

    def write_report(self):
        (self.proof_root / "preservation.json").write_text(json.dumps(self.report), encoding="utf-8")

    def refresh_artifacts(self):
        self.report["artifacts"] = {
            path.relative_to(self.proof_root).as_posix(): binding(path.read_bytes())
            for path in self.proof_root.rglob("*")
            if path.is_file() and path != self.proof_root / "preservation.json"
        }
        self.write_report()

    def write_partitions(self, *, refresh=True):
        (self.proof_root / "partition_receipts.json").write_text(
            json.dumps(self.partitions), encoding="utf-8")
        if refresh:
            self.refresh_artifacts()

    def validate(self):
        return validate_native_binding(
            self.root, self.summary, rtl_binding=self.rtl_binding,
            stimulus_sha256=self.stimulus_sha256, config=self.config,
            helpers=self.helpers, proof=self.proof, synth=self.synth,
        )

    def assert_invalid(self):
        with self.assertRaises(NativeBindingError) as failure:
            self.validate()
        self.assertTrue(str(failure.exception).strip())

    def test_bound_source_proof_validates_without_retained_candidate(self):
        self.assertFalse((self.root / "candidate.sv").exists())
        self.assertEqual(self.validate()["status"], "validated")

    def test_bound_synthesized_proof_validates(self):
        self.make_fixture(synth=True)
        self.assertEqual(self.validate()["status"], "validated")

    def test_validation_streams_files_without_path_readall_helpers(self):
        with mock.patch.object(Path, "read_bytes", side_effect=AssertionError("unbounded read_bytes")), \
                mock.patch.object(Path, "read_text", side_effect=AssertionError("unbounded read_text")):
            self.assertEqual(self.validate()["status"], "validated")

    def test_source_and_synthesized_nonproof_results_validate(self):
        for synth in (False, True):
            with self.subTest(synth=synth):
                self.make_fixture(proof=False, synth=synth)
                self.assertEqual(self.validate()["status"], "validated")

    def test_api2_wide_configuration_validates(self):
        self.make_fixture(config={"width": 64, "max_bytes": 256, "api": 2})
        self.assertEqual(self.validate()["status"], "validated")

    def test_native_summary_must_be_an_object(self):
        for summary in (None, [], True, 1, "completed"):
            with self.subTest(summary=summary):
                self.summary = summary
                self.write_summary()
                self.assert_invalid()

    def test_summary_requires_all_identity_fields(self):
        original = deepcopy(self.summary)
        for field in ("status", "width", "max_bytes", "api", "variant", "rtl_sha256",
                      "stimulus_sha256", "helper_sha256", "synthesis_preservation",
                      "preservation_receipt"):
            with self.subTest(field=field):
                self.summary = deepcopy(original)
                del self.summary[field]
                self.write_summary()
                self.assert_invalid()

    def test_summary_requires_completed_status(self):
        for status in ("failed", "pending", "proved", True, None):
            with self.subTest(status=status):
                self.summary["status"] = status
                self.write_summary()
                self.assert_invalid()

    def test_summary_configuration_requires_matching_strict_integers(self):
        original = deepcopy(self.summary)
        for field in ("width", "max_bytes", "api"):
            for value in (True, False, float(original[field]), str(original[field]),
                          original[field] + 1, None):
                with self.subTest(field=field, value=value):
                    self.summary = deepcopy(original)
                    self.summary[field] = value
                    self.write_summary()
                    self.assert_invalid()

    def test_summary_source_and_stimulus_hashes_must_match(self):
        original = deepcopy(self.summary)
        for field in ("rtl_sha256", "stimulus_sha256"):
            for digest in ("f" * 64, "g" * 64, "a" * 63, None, True):
                with self.subTest(field=field, digest=digest):
                    self.summary = deepcopy(original)
                    self.summary[field] = digest
                    self.write_summary()
                    self.assert_invalid()

    def test_summary_requires_exact_seven_helper_bindings(self):
        original = deepcopy(self.summary)
        for change in ("missing", "extra", "stale", "list", "null"):
            with self.subTest(change=change):
                self.summary = deepcopy(original)
                values = self.summary["helper_sha256"]
                if change == "missing":
                    del values["run_native.py"]
                elif change == "extra":
                    values["unexpected.py"] = "f" * 64
                elif change == "stale":
                    values["native_harness.cc"] = "f" * 64
                else:
                    self.summary["helper_sha256"] = [] if change == "list" else None
                self.write_summary()
                self.assert_invalid()

    def test_variant_matches_requested_synthesis(self):
        for synth in (False, True):
            with self.subTest(synth=synth):
                self.make_fixture(synth=synth)
                self.summary["variant"] = "source-lowered" if synth else "coarse-synthesized"
                self.write_summary()
                self.assert_invalid()

    def test_passed_summary_cannot_be_stale_relative_to_native_json(self):
        self.summary["extra_observation"] = "not in retained JSON"
        self.assert_invalid()

    def test_native_json_equality_does_not_coerce_integer_to_float(self):
        retained = deepcopy(self.summary)
        retained["width"] = float(retained["width"])
        (self.root / "native.json").write_text(json.dumps(retained), encoding="utf-8")
        self.assert_invalid()

    def test_native_json_missing_or_nonregular_is_invalid(self):
        path = self.root / "native.json"
        path.unlink()
        self.assert_invalid()
        path.mkdir()
        self.assert_invalid()

    def test_native_json_malformed_utf8_or_duplicate_key_is_invalid(self):
        encoded = json.dumps(self.summary).encode()
        for content in (b"{", b"\xff", b"null", b"[]",
                        b'{"status":"completed",' + encoded[1:]):
            with self.subTest(content=content[:40]):
                (self.root / "native.json").write_bytes(content)
                self.assert_invalid()

    def test_symbolic_native_json_is_invalid(self):
        path = self.root / "native.json"
        target = self.temporary_root / "native-target.json"
        path.rename(target)
        path.symlink_to(target)
        self.assert_invalid()

    def test_requested_proof_must_be_proved(self):
        for status in ("not_requested", "inconclusive", "counterexample", "unsupported", None, True):
            with self.subTest(status=status):
                self.summary["synthesis_preservation"] = status
                self.write_summary()
                self.assert_invalid()

    def test_proof_receipt_path_is_fixed(self):
        for path in ("preservation.json", "proof/../proof/preservation.json",
                     "./proof/preservation.json", "/tmp/preservation.json", None, True):
            with self.subTest(path=path):
                self.summary["preservation_receipt"] = path
                self.write_summary()
                self.assert_invalid()

    def test_nonproof_summary_cannot_claim_proof_or_receipt(self):
        for change in ("status", "receipt", "null_receipt"):
            with self.subTest(change=change):
                self.make_fixture(proof=False)
                if change == "status":
                    self.summary["synthesis_preservation"] = "proved"
                else:
                    self.summary["preservation_receipt"] = (
                        None if change == "null_receipt" else "proof/preservation.json")
                self.write_summary()
                self.assert_invalid()

    def test_proof_receipt_missing_or_nonregular_is_invalid(self):
        path = self.proof_root / "preservation.json"
        path.unlink()
        self.assert_invalid()
        path.mkdir()
        self.assert_invalid()

    def test_proof_receipt_malformed_utf8_or_nonobject_is_invalid(self):
        for content in (b"{", b"\xff", b"null", b"[]", b"true", b"1"):
            with self.subTest(content=content):
                (self.proof_root / "preservation.json").write_bytes(content)
                self.assert_invalid()

    def test_duplicate_proof_receipt_key_is_invalid_even_with_same_value(self):
        encoded = json.dumps(self.report)
        (self.proof_root / "preservation.json").write_text(
            '{"schema":1,' + encoded[1:], encoding="utf-8")
        self.assert_invalid()

    def test_proof_receipt_identity_and_strict_schema_are_required(self):
        original = deepcopy(self.report)
        invalid = {
            "schema": (True, 1.0, "1", 0, 2, None),
            "kind": ("protocol_correctness", None),
            "status": ("inconclusive", "counterexample", "unsupported", "tool_error", None),
            "candidate_failure": (True, 0, None),
        }
        for field, values in invalid.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    self.report = deepcopy(original)
                    self.report[field] = value
                    self.write_report()
                    self.assert_invalid()

    def test_proof_configuration_must_match_with_strict_integer_types(self):
        original = deepcopy(self.report)
        for location in ("configuration", "binding"):
            for field in ("width", "max_bytes", "api"):
                for value in (True, float(self.config[field]), self.config[field] + 1):
                    with self.subTest(location=location, field=field, value=value):
                        self.report = deepcopy(original)
                        config = (self.report["configuration"] if location == "configuration"
                                  else self.report["binding"]["configuration"])
                        config[field] = value
                        self.write_report()
                        self.assert_invalid()

    def test_proof_inputs_require_exact_five_names(self):
        original = deepcopy(self.report)
        for change in ("missing", "extra", "renamed", "null"):
            with self.subTest(change=change):
                self.report = deepcopy(original)
                inputs = self.report["binding"]["inputs"]
                if change == "missing":
                    del inputs["candidate.sv"]
                elif change == "extra":
                    inputs["unrelated.il"] = binding(b"unrelated")
                elif change == "renamed":
                    inputs["./source.il"] = inputs.pop("source.il")
                else:
                    self.report["binding"]["inputs"] = None
                self.write_report()
                self.assert_invalid()

    def test_each_retained_root_input_must_match_proof_binding(self):
        for name in INPUT_NAMES:
            with self.subTest(name=name):
                path = self.root / name
                original = path.read_bytes()
                path.write_bytes(b"x" * len(original))
                self.assert_invalid()
                path.write_bytes(original)

    def test_each_root_input_is_required(self):
        for name in INPUT_NAMES:
            with self.subTest(name=name):
                path = self.root / name
                original = path.read_bytes()
                path.unlink()
                self.assert_invalid()
                path.write_bytes(original)

    def test_candidate_binding_matches_trusted_snapshot_hash_and_byte_count(self):
        original = deepcopy(self.report)
        for field, value in (("sha256", "f" * 64), ("bytes", self.rtl_binding["bytes"] + 1),
                             ("bytes", float(self.rtl_binding["bytes"]))):
            with self.subTest(field=field, value=value):
                self.report = deepcopy(original)
                self.report["binding"]["inputs"]["candidate.sv"][field] = value
                self.write_report()
                self.assert_invalid()

    def test_proof_helper_maps_require_exact_five_current_helpers(self):
        original = deepcopy(self.report)
        for location in ("helper_sha256", "binding"):
            for change in ("missing", "extra", "stale", "null"):
                with self.subTest(location=location, change=change):
                    self.report = deepcopy(original)
                    container = self.report if location == "helper_sha256" else self.report["binding"]
                    key = "helper_sha256" if location == "helper_sha256" else "helpers"
                    values = container[key]
                    if change == "missing":
                        del values["preservation.py"]
                    elif change == "extra":
                        values["run_native.py"] = self.helpers["run_native.py"]
                    elif change == "stale":
                        values["partition_boundary.py"] = "f" * 64
                    else:
                        container[key] = None
                    self.write_report()
                    self.assert_invalid()

    def test_artifact_map_cannot_omit_any_retained_proof_file(self):
        del self.report["artifacts"]["parts/part0.sat.log"]
        self.write_report()
        self.assert_invalid()

    def test_artifact_map_cannot_reference_missing_proof_file(self):
        (self.proof_root / "parts/part0.sat.log").unlink()
        self.assert_invalid()

    def test_artifact_map_cannot_ignore_new_proof_file(self):
        (self.proof_root / "unreported.log").write_text("unreported evidence\n", encoding="utf-8")
        self.assert_invalid()

    def test_artifact_hash_and_byte_count_are_bound_with_strict_types(self):
        original = deepcopy(self.report)
        size = self.report["artifacts"]["parts/part0.sat.log"]["bytes"]
        for field, value in (("sha256", "f" * 64), ("bytes", size + 1), ("bytes", float(size))):
            with self.subTest(field=field, value=value):
                self.report = deepcopy(original)
                self.report["artifacts"]["parts/part0.sat.log"][field] = value
                self.write_report()
                self.assert_invalid()

    def test_nested_preservation_name_is_included_in_artifact_inventory(self):
        path = self.proof_root / "parts/preservation.json"
        path.write_text('{"fixture":"nested evidence"}', encoding="utf-8")
        self.refresh_artifacts()
        self.assertEqual(self.validate()["status"], "validated")
        del self.report["artifacts"]["parts/preservation.json"]
        self.write_report()
        self.assert_invalid()

    def test_partition_receipts_malformed_nonobject_or_duplicate_key_is_invalid(self):
        encoded = json.dumps(self.partitions).encode()
        for content in (b"{", b"\xff", b"null", b"[]", b"true",
                        b'{"complete":true,' + encoded[1:]):
            with self.subTest(content=content):
                (self.proof_root / "partition_receipts.json").write_bytes(content)
                # Rebind the altered file, so rejection requires checking its JSON.
                self.refresh_artifacts()
                self.assert_invalid()

    def test_partition_receipt_is_required_even_if_omitted_from_inventory(self):
        (self.proof_root / "partition_receipts.json").unlink()
        self.refresh_artifacts()
        self.assert_invalid()

    def test_partition_counts_are_positive_matching_strict_integers(self):
        original = deepcopy(self.partitions)
        for field in ("expected_parts", "proved_parts"):
            for value in (True, False, 1.0, "1", 0, -1, 2, None):
                with self.subTest(field=field, value=value):
                    self.partitions = deepcopy(original)
                    self.partitions[field] = value
                    self.write_partitions()
                    self.assert_invalid()

    def test_partition_complete_requires_true_boolean(self):
        for value in (False, 1, "true", None):
            with self.subTest(value=value):
                self.partitions["complete"] = value
                self.write_partitions()
                self.assert_invalid()

    def test_report_counts_match_partition_counts_with_strict_integer_types(self):
        original = deepcopy(self.report)
        for field in ("expected_parts", "proved_parts"):
            for value in (True, False, 1.0, "1", 0, -1, 2, None):
                with self.subTest(field=field, value=value):
                    self.report = deepcopy(original)
                    self.report[field] = value
                    self.write_report()
                    self.assert_invalid()

    def test_missing_report_counts_are_invalid(self):
        original = deepcopy(self.report)
        for field in ("expected_parts", "proved_parts"):
            with self.subTest(field=field):
                self.report = deepcopy(original)
                del self.report[field]
                self.write_report()
                self.assert_invalid()

    def test_symbolic_proof_artifact_is_invalid(self):
        path = self.proof_root / "parts/part0.sat.log"
        target = self.temporary_root / "part0.sat.log"
        path.rename(target)
        path.symlink_to(target)
        self.assert_invalid()

    def test_symbolic_proof_directory_is_invalid(self):
        target = self.temporary_root / "linked-proof"
        self.proof_root.rename(target)
        self.proof_root.symlink_to(target, target_is_directory=True)
        self.assert_invalid()

    def test_symbolic_retained_input_is_invalid(self):
        path = self.root / "source.il"
        target = self.temporary_root / "source.il"
        path.rename(target)
        path.symlink_to(target)
        self.assert_invalid()


if __name__ == "__main__":
    unittest.main()
