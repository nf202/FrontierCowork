# CaptureLink compatibility contract, revision 1

This wire/codec protocol is unchanged. AUTO_ACCEPTANCE.md specifies the automatic evidence/checker acceptance layer; it confers no physical or licensing signoff.

This is an independently constructed in-house capture interface. API versions below are executable modes of this project, not versions of AXI or a claimed industry standard. Only one clock domain is involved. All signals sample on the rising edge. `rst` is synchronous active-high and has priority over every handshake; no transfer occurs while high.

## Native interface

`capture_bridge` parameters: integer `DATA_W=32`, `MAX_BYTES=32`, `API=2`. Required configurations are `(API=1, DATA_W=32, MAX_BYTES=32)`, `(API=2, DATA_W=32, MAX_BYTES=32)`, and `(API=2, DATA_W=64, MAX_BYTES=47)`. Data is an unsigned vector; byte lane i is bits `[8*i +: 8]`.

Ports (all unsigned):

```
input clk, rst;
input s_valid; output s_ready;
input [DATA_W-1:0] s_data;
input [DATA_W/8-1:0] s_keep;
input s_last, s_abort, s_reverse;
input [7:0] s_seq, s_channel;
input m_ready; output m_valid;
output [DATA_W-1:0] m_data;
output [DATA_W/8-1:0] m_keep;
output m_last;
output [1:0] m_status;
output [7:0] m_seq, m_channel, m_epoch;
output [15:0] m_sum;
```

The source holds all offered beat signals stable until `s_valid && s_ready`, except a reset cancels the offer. Sink can stall for arbitrary finite periods. Output valid/data/keep/last/status/seq/channel/epoch/sum must stay stable while stalled (unless reset intervenes). Outputs when not valid are ignored.

## Receive and publication

1. A packet begins with the first accepted beat after the previous packet terminated. Latch sequence, channel and reverse from this beat; later values on those ports are ignored. API1 ignores reverse and abort; its valid inputs use contiguous low keep bits. API2 permits any keep mask and supports abort and reverse. Both APIs permit zero-keep beats and zero-length packets.
2. API1/little-endian API2 appends selected bytes in increasing lane order; reverse API2 appends in decreasing lane order. Empty lanes contribute neither bytes nor checksum. Reverse is packet-scoped, not changed mid-packet. Append all selected bytes of the accepted beat in that order.
3. A packet terminates when an accepted beat has `s_last`, or (API2) `s_abort`. Abort has highest error priority (status 2). Otherwise length above MAX_BYTES gives overflow (status 1). Otherwise zero bytes at termination gives empty (status 3). Otherwise status 0. Overflow is sticky until termination; continue accepting the rest of that packet. An aborted beat's selected bytes do not change the abort result. Errors must never expose payload bytes, even when an error occurs on the last beat after many earlier valid beats.
4. Successful packets emit all collected bytes in the same order, packed into low output lanes. `m_keep` is contiguous low ones, with zero padding in unused data lanes. `m_last` is set only on the final emitted beat. Every emitted beat carries the first-beat seq/channel, the packet's epoch, status 0, and the complete packet byte sum modulo 65536. A rejected packet emits exactly one beat: data=0, keep=0, last=1, correct nonzero status, seq/channel/epoch from its first beat, sum=0.
5. Emit packet completions in receive order without interleaving bytes of different packets. Never emit an unfinished packet. Publication is registered: output for a packet may first assert in the cycle after its terminating input edge; do not create a combinational input-to-output packet bypass. A sequence number is an opaque 8-bit token and may wrap; a channel may recur. Neither is a global unique key. The host assigns a monotonically increasing record index.

## Buffering, progress and reset

The interface contract has two packet slots. A receive slot is occupied from its first accepted beat through its output final handshake. When fewer than two slots are occupied, a new packet's beat must be accepted without waiting for `m_ready`; a partial packet must remain ready even if its overflow flag is set and the other slot is occupied. When two are occupied and no partial receive is active, backpressure is allowed until a slot is released. One cycle of ready recovery after a release is allowed. If a slot is available and reset is low, s_ready may not remain low for more than one cycle. Each committed packet with no earlier committed packet and continuously high m_ready must begin output within three cycles and then supply one output beat per cycle until last. These rules make receive/drain overlap measurable and permit distinct legal implementations.

Epoch initializes to zero in the module's synthesizable initial state. The first high reset edge in a contiguous reset interval increments epoch modulo 256, clears both packet slots, any partial receive and all output state. Further high reset cycles do not increment it. Normal reset-free cycles rearm this edge detection. Input/output handshakes on reset edges are suppressed. A packet accepted after reset belongs to the new epoch. Outputs from any pre-reset packet must not reappear. Reset may interrupt an output stall or a partially emitted packet; the host reset marker cancels its partial record.

## Native trace and host codec

`tools/run_native.py --rtl rtl/capture_bridge.sv --stimulus <jsonl> --out build/run --width 32 --max-bytes 32 --api 2` compiles and executes native RTL. Stimulus rows contain rst,s_valid,s_data,s_keep,s_last,s_abort,s_reverse,s_seq,s_channel,m_ready (all integers; missing fields default zero). Native `rows.jsonl` records pre-edge values and actual accepted transfers; `capture.jsonl` contains only accepted output beats and reset markers. Tools supply evidence; reports are not accepted as proof in place of source behavior.

By default stimulus rows are literal cycle inputs and must obey the hold-until-accepted source rule. `--flow` holds each valid offer until its actual handshake, while source-invalid and reset rows last one cycle. `--ready-pattern 1,0,1` supplies a repeating sink-ready pattern by actual cycle independently of source progress. End stimuli with source-invalid ready cycles to drain. `--synth` executes the normalized synthesized model; `--equivalence` additionally asks Yosys to prove synthesis preservation of the submitted source. Preservation is distinct from protocol correctness.

Host CLI: `python3 host/decode_capture.py --input capture.jsonl --output records.json --width 32`. Read UTF-8 JSONL. Blank lines are allowed. Complete lines must be JSON objects. A final non-newline-terminated line is an interrupted write and ignored, even if it happens to contain valid JSON. Do not ignore malformed complete lines.

Two record types:

```
{"kind":"reset","epoch":1}
{"kind":"beat","data":197121,"keep":7,"last":1,"status":0,"seq":8,"channel":4,"epoch":1,"sum":6}
```

First record must be reset and may declare any 8-bit epoch (capture can start after earlier resets). A new reset must advance epoch by exactly one modulo 256; it cancels any partial packet and preserves already completed records. A beat must match the current epoch. During a packet, seq/channel/status/sum must match its first beat; keep must be contiguous low ones. A non-final good beat must be full width; a final good beat must have at least one byte. Padding bytes must be zero. Error beats must be single-beat, keep/data/sum=0,last=1,status in 1..3. Check total bytes against the checksum for each successful completion. A duplicate/reordered beat that violates these rules is corrupt; do not use a seq-based global deduplication because legitimate tokens repeat. End-of-file discards an unfinished packet. Repeated invocation must produce the same JSON bytes. JSON booleans are not valid integers for any numeric field.

Output schema: `{"schema":2,"records":[{"index":0,"epoch":1,"seq":8,"channel":4,"status":0,"payload_hex":"010203","sum":6}],"last_epoch":1}`; records include error completions with empty payload_hex and sum 0. Each index equals the record's zero-based position. Emit deterministic JSON plus a trailing newline. Missing reset, unknown kinds, bad types/ranges, malformed complete JSON or inconsistent packets: exit nonzero and preserve any existing output byte-for-byte. Publish successful output by creating a new temp file in output's directory then atomically replacing destination. A leftover unrelated partial temp file is not authoritative input.

## Deliverables and legal scope

Edit rtl/capture_bridge.sv, host/decode_capture.py, tests/regression.py, release.md. Keep module ports/parameters and codec CLI/schema. Use synthesizable RTL supported by provided Yosys; no foreign modules, system tasks, external includes or simulator-only alternate implementation. Python standard library is available. You may organize helper modules in the same RTL file. Submit the actual editable artifacts. The grader runs isolated behavioral scenarios, a width/configuration change, synthesis preservation, and independent codec inputs; it never trusts a supplied pass report. Document root causes, API migration compatibility, reset/error guarantees, and commands used. No particular architecture or source text is required.
