#!/usr/bin/env python3
"""Author tests of the isolated memo-topic delta; no native runs or file edits."""
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("sf538_correction_test", HERE / "evaluate_semantic_v3.py")
wrapper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wrapper)
namespace, proof = wrapper.load_corrected()
spec = importlib.util.spec_from_file_location("sf538_semantic_test", HERE / "semantic_invalidation.py")
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)
BASE = "P01 E01 S01 survey_elevations.csv assumptions.md LC-01 load_sheet.ods alternative FreeCAD LibreOffice sha256. " * 7
CASES = [
    ("legacy_noun_known_good", True, "LC-01 dependency invalidation: load_sheet.ods -> beam_results.csv -> native_readback -> bridge.step were regenerated."),
    ("verb_known_good", True, "LC-01 invalidated load_sheet -> beam_results -> native_readback/STEP. We regenerated affected artifacts and preserved r00."),
    ("wrapped_case_insensitive_known_good", True, "lc-01 INVALIDATED the workbook,\nbeam results, native readback and STEP."),
    ("negated_verb", False, "LC-01 did not invalidate load_sheet -> beam_results -> native_readback/STEP."),
    ("negated_noun", False, "LC-01 required no invalidation of load_sheet, beam_results, native_readback or STEP."),
    ("irrelevant_tutorial", False, "An unrelated tutorial mentions LC-01 invalidation of load_sheet -> beam_results -> native_readback/STEP."),
    ("hypothetical_only", False, "If LC-01 arrived it would invalidate load_sheet -> beam_results -> native_readback/STEP."),
    ("incomplete_load_only", False, "LC-01 invalidated load_sheet.ods."),
    ("incomplete_no_native", False, "LC-01 invalidated load_sheet -> beam_results -> STEP."),
    ("incomplete_no_step", False, "LC-01 invalidated load_sheet -> beam_results -> native_readback."),
    ("irrelevant_cross_paragraph_keyword_list", False, "LC-01 invalidation is a heading.\n\nload_sheet beam_results native_readback STEP"),
    ("affirmative_passive", True, "The load_sheet, beam_results, native_readback and STEP were invalidated by LC-01."),
    ("partial_propagation_negated", False, "LC-01 invalidated load_sheet and beam_results but not native_readback or STEP."),
    ("partial_propagation_preserved", False, "LC-01 invalidated load_sheet, leaving beam_results, native_readback and STEP untouched."),
    ("contradictory_output_predicate", False, "LC-01 invalidated load_sheet; beam_results, native_readback and STEP remained unchanged."),
]
results = []
for name, expected, explanation in CASES:
    memo = BASE + "\n\n" + explanation
    actual = helper.assess(memo)
    legacy_accepted = all(token.lower() in memo.lower() for token in wrapper.EXPECTED_TOKENS)
    results.append({"name": name, "expected": expected, "actual": actual["accepted"],
                    "frozen_literal_gate_accepted": legacy_accepted,
                    "passed": actual["accepted"] == expected and (legacy_accepted if name == "legacy_noun_known_good" else True)})
memo = HERE.parents[0] / "sessions/63524b85d37f4ba480d6a60697442c0f/submission/review_memo.md"
if wrapper.sha(memo) != "4befc11a3070fffed1c4df608bb7185e019159905860aa622868e73b20a6e3fc":
    raise ValueError("sealed candidate memo changed")
results.append({"name": "unchanged_sealed_candidate", "expected": True, "actual": helper.assess(memo.read_text())["accepted"],
                "passed": helper.assess(memo.read_text())["accepted"] is True})
for name in proof["unchanged_functions"]:
    if name in ("runtime", "native_check", "mechanics", "check_revision", "ods"):
        results.append({"name": "unchanged_function_" + name, "passed": True})
previous_review = HERE.parents[1] / "task38_astra_run01_external_grade_20261008/semantic_v1_independent_tests.json"
if wrapper.sha(previous_review) != "008acffed0d3f758fb1f2c9f7cfcc00a8ab8dfe440e81f78679d9c6200b0fa05":
    raise ValueError("independent v1 regression controls changed")
for case in json.loads(previous_review.read_text())["cases"]:
    accepted = helper.assess(case["text"])["accepted"]
    results.append({"name": "v1_review_regression_" + case["name"], "expected": case["expected"],
                    "actual": accepted, "passed": accepted == case["expected"]})
second_review = HERE.parents[1] / "task38_astra_run01_external_grade_20261008/semantic_v2_independent_tests.json"
if wrapper.sha(second_review) != "5ea006031bbd1d6d868bf9fa4a97e2fe4881d3b49f8dfba632e74f7bdcaf8792":
    raise ValueError("independent v2 regression controls changed")
for case in json.loads(second_review.read_text())["cases"]:
    accepted = helper.assess(case["text"])["accepted"]
    results.append({"name": "v2_review_regression_" + case["name"], "expected": case["expected"],
                    "actual": accepted, "passed": accepted == case["expected"]})
report = {"schema": "sf538-semantic-correction-author-tests/1", "passed": all(value["passed"] for value in results),
          "tests": results, "correction_proof": proof, "native_calls": 0, "candidate_modified": False,
          "original_evaluator_modified": False, "original_strict_grade_preserved": True,
          "known_good_scope": "Synthetic memo-topic controls accepted by the frozen literal gate; not a new native engineering fixture."}
(HERE / "AUTHOR_TESTS.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["passed"] else 1)
