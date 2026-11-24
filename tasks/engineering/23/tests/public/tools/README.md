# Native RTL tools

This bundle compiles the supplied `capture_bridge` RTL with Yosys and executes
the resulting CXXRTL model. It contains no behavioral substitute, reference
design, candidate-specific state names, or fault controls. A successful run
means the tools completed, not that the packet protocol is correct.

```sh
python3 tools/run_native.py --rtl rtl/capture_bridge.sv --stimulus input.jsonl \
  --out build/native-new --width 32 --max-bytes 32 --api 2 --flow
```

The output directory must be new or empty. Refusing a nonempty directory
preserves its existing evidence. `--synth` simulates the coarse-normalized model.
`--equivalence` additionally checks preservation between the source-lowered
and coarse-normalized RTLIL produced by that same build. These options are
independent: preservation can accompany either simulation variant.

`--flow` holds a valid offer until its input handshake. Reset and source-invalid
rows advance after one cycle. `--ready-pattern 1,0,1` overrides sink readiness
by actual cycle. The unchanged harness applies inputs at clock-low, settles the
model, records pre-rising-edge values, and then evaluates the rising edge.
Reset markers increment the capture epoch once per contiguous reset interval;
handshakes are suppressed on reset. The trace translator validates cycle and
stimulus indices, input values, output widths, and complete stimulus consumption.

## Preservation scope

The proof reuses `source.il` and `normalized.il`; it does not translate RTL a
second time. The generic helpers derive and validate the complete supported
state boundary, including initial values, clock behavior, next state, outputs,
and definedness. They partition all validated obligations into grouped SAT
queries and require every group receipt. Partitioning changes query size, not
the obligations. The receipt binds the configuration, generated inputs, helper
sources, and retained proof artifacts. The driver verifies those bindings.

Only `status: proved` with complete matching receipts is preservation success.
Unsupported state correspondence (including transformations whose state relation
the checker cannot establish), counterexamples, timeouts, resource exhaustion,
and tool errors are infrastructure/inconclusive outcomes, never a claim of
candidate protocol failure. The checker does not impose a particular internal
state encoding on submissions. Preservation does not establish packet behavior.

## Bounds and diagnostics

| Stage | Wall budget | CPU limit |
| --- | ---: | ---: |
| Source/coarse build | 30 s | 30 s soft / 31 s hard |
| Proof preparation | 30 s | bounded by remaining proof time |
| Proof validation and grouping | 15 s | bounded by remaining proof time |
| Grouped SAT batch | 90 s | 90 s soft / 91 s hard |
| C++ compile | 60 s | 60 s soft / hard |
| Simulation | 30 s | 30 s soft / 31 s hard |

The native invocation has an inclusive 135-second budget without preservation
or 270 seconds with preservation. The proof helper has at most 135 seconds;
all subprocess budgets are clipped to the remaining whole budget. Compilation
uses `-std=c++14 -O0 -DCXXRTL_NDEBUG`; this disables CXXRTL runtime assertions,
not all C++ assertions. Stage receipts record wall time, reaped-child CPU time,
argv, return code, signal, timeout, and compile flags. CPU limits are inherited
per-process limits, not a claim of exact process-tree CPU accounting.

Source/coarse build, compilation, and simulation subprocesses explicitly use
1 GiB soft/hard `RLIMIT_AS`. The preservation subprocess and its descendants
use 2 GiB soft/hard `RLIMIT_AS`; stage metrics record these requested limits and
the launcher's inherited limits. These are virtual-address-space limits, not
resident-memory allowances. The isolated runtime still has 1 GiB physical
memory, no swap, one CPU, and its unchanged PID and time budgets.

The generic native/regression launcher supplies a 1 GiB soft / 2 GiB hard
virtual-address ceiling so regression scripts can invoke the same public proof
path. A regression process can also raise its own soft limit up to that hard
ceiling under ordinary Linux rules; no privileged broker or proof-only security
boundary is claimed. The public driver resets every non-proof tool subprocess
to 1 GiB soft/hard, including when invoked directly without inherited limits.
Codec processes retain their separate 1 GiB hard ceiling. A caller with a hard
ceiling below the required stage limit receives an infrastructure diagnostic,
never a candidate-failure verdict. Proof logic and physical-memory limits are
unchanged.

Each grouped SAT query has a 20-second solver allowance within the unchanged
90-second batch budget. This capacity allowance was increased from five seconds
after a retained query timed out; group membership, proof obligations and success
criteria are unchanged. Exhausting either allowance remains inconclusive.

Source work and retained root artifacts have an 8 MiB aggregate budget, separate
from the 96 MiB proof budget. Proof files have a 32 MiB leaf limit and a 256-file
capacity. Monitoring may detect a writer after it crosses a working-directory
limit; retained evidence is bounded independently. Overflow is infrastructure
failure, with explicit omitted-artifact names and sizes. No proof may pass if
any required evidence was omitted. Full proof artifacts are preserved when they
fit; proof logs are not silently truncated. Inputs are limited to 1 MiB RTL and
2 MiB stimulus, with at most 20,000 actual cycles.

`native.json` separates `status`, `failure_kind`, `failed_stage`, and the optional
neutral `native_reason`. Only positively identified syntax/interface errors
receive candidate diagnostic kinds. The exact harness cycle-exhaustion marker
is `native_harness_max_cycles`; the runner does not decide whether an arbitrary
stimulus was fair enough to establish a protocol failure. Unknown compiler,
runtime, trace, and proof failures are infrastructure diagnostics.

The exact seven runtime helpers are listed and hashed in each `native.json`:
`run_native.py`, `native_harness.cc`, `preservation.py`,
`preservation_prepare.ys`, `validate_state_boundary.py`,
`partition_boundary.py`, and `group_partition_boundary.py`.
Retained root files are:

```text
build.ys source.il normalized.il model.cc normalized.v
yosys.log compile.log simulate.log proof.log
native.json stage_metrics.json rows.jsonl capture.jsonl
```

The proof subtree has these fixed files plus the group leaves below. Files not
reached during an unsuccessful run may be absent.

```text
proof/preservation.json
proof/preservation_prepare.ys
proof/boundary_prepare.log
proof/boundary_before.json
proof/boundary_after.json
proof/boundary.il
proof/boundary_miter.json
proof/boundary_miter_checked.json
proof/boundary_validation.json
proof/partition_manifest.json
proof/partition_miter.json
proof/partition_receipts.json
proof/partition_batch.ys
proof/partition_batch.log
proof/active_partition_cone.json
proof/parts/task26_group_[0-9]{4}.sat.log
proof/parts/task26_group_[0-9]{4}.stat.log
proof/parts/task26_group_[0-9]{4}.counterexample.json
```

## Cached container launcher

`run_in_container.py` accepts exactly the same arguments. It uses the pinned
cached image `sha256:4354a1ccecbb582218a74f6e381c24aabcaf2a2afb049b992fa3188fab7f1470`,
with no image pull, one CPU, 1 GiB RAM/no extra swap, no network, a read-only root,
and only the tool/input/output bind mounts named by the invocation. The launcher
has 150 seconds without preservation or 300 with it, including 15 seconds
reserved for exact-container cleanup. This inclusive deadline takes precedence
over each stage's allowance: setup and inspection also consume time, so a stage
is not guaranteed its entire individual budget. Cleanup must confirm that exact ID is
absent; unknown daemon errors remain failures. Bounded container-control logs
and `wrapper_receipt.json` go to a fresh sibling `*.control-*` directory so they
do not contaminate native `--out`. A native nonzero exit is preserved as failure.

`CAPTURE_YOSYS`, `CAPTURE_CXX`, and `CAPTURE_CXXRTL_INCLUDE` can select local tool
installations when using `run_native.py` directly; the frozen-image defaults are
the tested deployment paths. Host-only tests mock native processes and do not
constitute evidence that a compiler or proof actually ran.
