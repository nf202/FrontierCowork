# 06 — authorized grading reconstruction, 20261029-r3

The original selected source-07 two-stage study and every starter byte are
preserved. Its included evaluator was only a runtime-admission check and did
not score engineering correctness; this revision supplies a genuinely new
independent DATA-only verifier and reference. Historical scores are not inherited.
Luna/Astra blind results remain pending. The reference's editable starting
documents come from the original packaged historical evidence but are rerun
fresh under this revision, not copied as scored outputs.

The original utility already validates graph/SVG/switch semantics, protected
profiles, six-section editable ODS values, telemetry quality, native IDF/ESO,
append-only phase snapshots and restoration load caps. The verifier independently
replays both phases, checks candidate prefix/suffix snapshots and hash ledger,
compares engineering traces and actual EnergyPlus ESO numeric data. It executes
no candidate Python. Runtime exceptions do not become model zeros.

The explicit r3 public wrapper also corrects two discovered engineering bugs
without overwriting the historical starter: actual 60-minute load integration
(rather than the old fixed 15-minute multiplier), and energized status from
SUB1 graph reachability rather than a closed local switch alone. The reference
ODS files are mechanically regenerated for these corrected cell values; source
evidence originals remain unchanged. This revision has 24 hourly load rows,
not 96 quarter-hour measurements.

Native change: the exact EnergyPlus22.1 x86-64 distribution and ELF loader/libs
from the original pinned image are bundled beside ARM64 Python/SUMO. Docker's
registered ELF emulation runs the binary directly. No host Docker socket,
registry request, nested daemon or paid software is used. The source utility's
image_digest records binary provenance, not this revised container's digest;
SOURCE_PROVENANCE.json separately locks the actual image IDs. Authored assets
are synthetic/permissive; EnergyPlus is BSD-3-Clause, SUMO EPL-2.0, Python PSF,
and bundled distribution/library notices stay in the source image layers.

R4 (2026-10-30) is a scientific acceptance/grader correction, not merely a
transport change. The editable workbook's physical numbers, index/count cells,
typed caches and display values must be finite and consistent. NaN cannot pass
an absolute-error comparison. Original solver, graph/cost corrections and source
inputs remain unchanged; finite equivalent representations remain accepted.
See GRADER_REVISION_R4.json; prior control results are historical, not inherited.
