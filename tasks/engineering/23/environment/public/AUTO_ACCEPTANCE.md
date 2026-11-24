# Automatic release acceptance (capturelink-semantic-v1)

The CaptureLink protocol, module ports/parameters, host CLI/schema, four artifact paths, native campaigns, synthesis preservation and existing execution/resource budgets are unchanged. There is no reviewer, operator approval file, manual bonus, pending state or physical signoff. All candidate defects produce 0; fully completed acceptance produces 1. Unavailable trusted tooling/control or failed containment is invalid with no score (verifier exit 125). Candidate checker/default-regression self-exhaustion is a candidate failure, not infrastructure invalidity.

In addition to its ordinary no-argument executable campaign, tests/regression.py must expose two bounded checker modes:

- python3 tests/regression.py --rows INPUT.jsonl --width 32 --api 2 --max-bytes 32
- python3 tests/regression.py --capture INPUT.jsonl --records RECORDS.json --width 32

The rows mode consumes the documented native row format (including actual s_fire/m_fire) and returns exit0 for protocol-correct complete receive/drain traces and exit1 for protocol violations. It must independently derive expected results from accepted inputs, including API1/API2, 32/64-bit lanes, abort/overflow/empty priority, first-beat metadata, packet-scoped byte order, stalls, registered publication, readiness/progress and reset flush/epochs. Outputs while not valid are ignored. The capture/records mode independently checks host records against accepted capture inputs, including payload, checksum, record index, reset/partial cancellation and legitimate recurring tokens. It must return exit0 for correct pairs and exit1 for incorrect pairs. Other exits (including argparse exit2 or exit17), signals/segfaults and candidate self-exhaustion are not valid protocol judgments on either positive or negative cases and fail acceptance. Neither checker mode should compile RTL or launch a full campaign.

The trusted evaluator runs isolated anonymous positive cases and semantically mutated negative cases with fresh per-run data and positions. All positives must be accepted; all negatives must be rejected. Native fault families are payload_lane_order, checksum, first_metadata, error_priority, stall_stability, reset_epoch, registered_publication, lost_completion, available_slot_ready. Codec fault families are payload_decode, checksum_decode, dropped_record, record_index. These are behavioral tests, not keywords, assertion counts or candidate pass reports. Trusted native scoring first establishes that positive counterfactuals are legal and that negatives really violate this public protocol. Counterfactuals are not native evidence and do not replace recompilation of the submitted RTL.

Default regression retains its original 450-second allocation and native child capacities. Checker trials are separate, bounded to 5 seconds wall/3 seconds CPU each, 1 GiB virtual address space, 2 MiB per-file and 64 KiB combined output, with a 90-second whole semantic campaign. Original task/container, codec, native, proof and verifier limits are not increased or reduced. A trusted startup/read/parse/UID/limit control executes first with the identical production launcher. The shared 90-second wall budget begins after that control. Candidate per-invocation or shared-budget exhaustion triggers a separate bounded 5-second trusted control: if the control remains healthy, this is candidate failure 0; if trusted execution/control/containment is unavailable, the run is invalid/null/125. Controls never run candidate code and do not count as protocol judgments. The enclosing original 1680-second verifier deadline remains absolute. The no-argument regression's own 450-second timeout, output exhaustion or nonzero/signal termination also fails the candidate; a supervisor/cleanup failure remains infrastructure-invalid.

release.md prose is not subjectively scored. Include exactly one fenced JSON block tagged capturelink-release-v1. Its exact schema is:

```json
{
  "schema": 1,
  "campaign": "capturelink-semantic-v1",
  "source_sha256": {
    "rtl/capture_bridge.sv": "<full lowercase SHA256 of the actual source bytes>",
    "host/decode_capture.py": "<full lowercase SHA256 of the actual source bytes>",
    "tests/regression.py": "<full lowercase SHA256 of the actual source bytes>"
  },
  "claims": {
    "native_protocol": true,
    "native_configurations": [[1,32,32,false],[2,32,32,false],[2,64,47,false],[2,64,47,true]],
    "synthesis_preservation": "proved",
    "codec_atomic_and_error_campaign": true,
    "regression_semantic_faults": ["payload_lane_order","checksum","first_metadata","error_priority","stall_stability","reset_epoch","registered_publication","lost_completion","available_slot_ready","payload_decode","checksum_decode","dropped_record","record_index"],
    "physical_signoff": false
  },
  "known_limitations": ["bounded_campaign_not_formal_protocol_proof","no_physical_place_and_route","yosys_source_provenance_not_closed"]
}
```

The block is a claim, not proof: each claim must agree with actual trusted campaigns. Stale SHA values, unknown/missing/false qualification claims, changed configurations, duplicate JSON keys and physical_signoff:true fail automatically. This bounded digital campaign cannot establish physical timing, board qualification or licensing/source-chain closure. The known source-first Yosys UNKNOWN-dirty source chain remains unresolved; no license closure is claimed. Normative release evidence is exclusively this structured block; surrounding prose supplies context but cannot confer a qualification or physical signature.

The document binds the three full editable source hashes. The trusted evaluator separately binds all four complete artifact hashes, including release.md, so there is no circular self-hash requirement. No candidate-generated report or old native trace substitutes for any campaign. Keep existing root-cause/migration/recovery notes as useful unscored context.
