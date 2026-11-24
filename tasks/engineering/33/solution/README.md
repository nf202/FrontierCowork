# Private staged oracle

The executable oracle is the supported Harbor agent class
`harbor_reference_agent:StagedReferenceAgent` in the sibling operator
`../../environment/harbor_reference_agent.py`. Its maintained source and
regression tests are in `../../private/reference`, with provenance binding in
`../../metadata/reference_source_binding.json`.

Run it through `../../environment/run_harbor_lifecycle.py --agent reference`
under an operator runtime lease. The class uploads source, executes native draft
construction, pauses for the same fixed host-side checkpoint callback, then
executes native final construction. It does not upload precomputed outputs or
substitute a canned reward. A plain `solve.sh` cannot independently issue the
trusted event signature, so no nonfunctional standard-oracle script is shipped.

This is an explicit local Harbor provider/agent profile, not a claim that the
task directory alone is a portable standalone runtime. The complete Task40
operator bundle and locally qualified image are required. None of this private
oracle material is copied into the agent image or fresh model workspace.
