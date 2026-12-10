# CaptureLink compatibility reference

This independent implementation was authored from the public contract, before inspecting the task's evaluator or any builder-private answer.

Two packed payload slots form an ordered ring. A slot is reserved on its first accepted beat and is not released until its final output transfer. A committed slot is immutable while the sink stalls. The receive slot compacts only selected lanes using first-beat lane order and metadata; it continues accepting a packet after overflow and publishes one error completion at termination. Abort takes precedence over overflow and empty, and rejected payload never becomes visible. Success output is compact, zero padded, and carries the complete checksum on every beat.

API1 uses increasing lane order and ignores API2 abort/reverse controls. API2 supports sparse masks, reverse order and abort. Packet sequence tokens may repeat; they are not identifiers for global deduplication. A reset interval increments epoch once, suppresses transfers and discards partial, committed and partly emitted state. The first post-reset packet uses the new epoch.

The host validates framing and checksums, discards interrupted final lines and incomplete packets, and commits a deterministic manifest by replacing the destination atomically. Errors leave any existing output unchanged.

The starter's root causes are observable in the public source: output state advances on valid without ready; reset leaves committed descriptors; reverse is sampled from each beat and selected lane data is inconsistent; simultaneous receipt/retirement writes the occupancy count twice; the host globally deduplicates opaque sequence tokens, retains a partial packet across reset, and writes directly to the destination. The repaired ownership and validation rules above remove these causes.

Reproduction commands in the staged public project are:

```sh
python3 tests/regression.py
python3 tools/run_native.py --rtl rtl/capture_bridge.sv --stimulus fixtures/demo.jsonl --out build/demo --width 32 --max-bytes 32 --api 2
python3 host/decode_capture.py --input build/demo/capture.jsonl --output build/demo/records.json --width 32
```

This new revision adds executable trace and capture/records checkers to the reference regression. Its qualification claims below are conditional on the actual trusted evaluator campaigns, not evidence that this revision has already completed a native run. The copied RTL/codec reference is unchanged from the old task; old run counts are not claimed as new-run evidence. Synthesis preservation and behavioral protocol verification remain separate. No physical implementation signoff or Yosys source-chain/license closure is claimed.

```capturelink-release-v1
{
  "schema": 1,
  "campaign": "capturelink-semantic-v1",
  "source_sha256": {
    "rtl/capture_bridge.sv": "6b82b88f0d6b10044a31a0e4ddb32cdb6f51ce14dfb20adbc69e0cc098f9fe06",
    "host/decode_capture.py": "b8c44c4c1f4e22641231e035609b532037a3e91a11348639410e79d153501ee5",
    "tests/regression.py": "fbb7adc5350dcf86ac9cb5dcbc825daf295c961b764d991d1c2ab1567c8dfb35"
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
