from pathlib import Path
import json,hashlib
W=Path(__file__).resolve().parent;H=W.parent;R=H.parents[3];C=R/'bench/business-real50-v2/construction/candidates/root040-contingency-ready-v3/CB-R2-040';V=C/'private/validation/contingency-v2'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();rel=lambda p:str(p.resolve().relative_to(R.resolve()));evidence={}
def bind(p):evidence[rel(p)]=sha(p);return rel(p)
expected='7b0c648f69ece79dae653af9c3287ffcae01f51878ef580daebdb19d50b2743d'
assert sha(C/'release_manifest.json')==expected
for n,h in read(C/'release_manifest.json')['sha256'].items():assert sha(C/n)==h,n
for name in ['assembly-review.json','metadata-v3-review.json','source-review.json','source-rebinding-v3.json','milp-review.json','optimizer-comparison.json','native-source-output-review.json','semantic-review.json','isolation-review.json','actual-independent-replays.json']:
 assert read(W/name)['status']=='pass',name
replays=read(W/'actual-independent-replays.json');assert len(replays['replays'])==10 and len(replays['image_payloads'])==5 and len(replays['source_bindings'])==38
for x in replays['image_payloads']:
 p=C/f'steps/stage-{x["stage"]:02}/tests/context.sha256';assert sha(p)==x['context_sha256']
 for line in p.read_text().splitlines():
  digest,name=line.split(None,1);assert x['files'][name.lstrip('*')]==digest
for x in replays['replays']:assert sha(W/'actual-replays'/x['case']/'evaluation.json')==x['evaluation_sha256']
for p in W.rglob('*'):
 if p.is_file() and '__pycache__' not in p.parts and p.name!='independent-review.json':bind(p)
for name in ['release_manifest.json','EXECUTION-FROZEN.json','SOP-MAPPING.md','private/reference/README.md','source_record.json','rights.md','context_map.md','task.json','task.toml','README.md','reset_report.json','public/input/notices.csv','environment/Dockerfile','environment/docker-compose.yaml']:bind(C/name)
for name in ['READY-FOR-INDEPENDENT-REVIEW-v2.json','READY-FOR-INDEPENDENT-REVIEW-v3.json','close_metadata_v3.py','CONTRACT.md','contingency.json','optimizer.py','reference.py','evaluate.py','solve.py','scorer-v2-binding.json']:bind(H/name)
for folder,manifest in [('native-v1','collection.json'),('native-v1-bindings','download-binding.json'),('controls-ready-evidence','download-binding.json'),('controls-final-evidence','download-binding.json'),('controls-launch-failure','download-binding.json')]:bind(H/folder/manifest)
for name in ['archive-bindings.json','witness-summary.json','execution-delta.json','reference-propagation-cross-check.json','alternative-baseline-controls.json']:bind(V/name)
for entry in read(V/'archive-bindings.json').values():bind(C/entry['path'])
source=read(W/'source-review.json');rebinding=read(W/'source-rebinding-v3.json')
for n,h in source['evidence_sha256'].items():
 if n in rebinding['historical_rebindings']:
  x=rebinding['historical_rebindings'][n];assert x['sha256']==h;bind(R/x['immutable_copy'])
 elif n.endswith('tasks/CB-R2-040/public/input/notices.csv'):assert sha(C/'public/input/notices.csv')==h;bind(C/'public/input/notices.csv')
 else:assert sha(R/n)==h;bind(R/n)
assembly=read(W/'assembly-review.json');native=read(W/'native-source-output-review.json');semantic=read(W/'semantic-review.json')
for row in assembly['controls']:bind(R/row['evidence']/'verifier/evaluation.json')
for role in ['author','reset']:
 steps=next((H/f'native-v1/episodes/CB-R2-040-{role}/jobs/cb-r2-040-{role}').glob('*/steps'))
 for st in range(10,15):
  p=steps/f'stage-{st:02}/artifacts';bind(p/'trusted-state/after.json')
  for n in ['contingency.json','contingency.xlsx','contingency_baseline.json','contingency_state.json','contingency_handoff.md']:bind(p/'workspace/output'/n)
  if st>=12:bind(p/'workspace/output/commitment.json')
  if st>=13:
   for n in ['capacity_plan.xlsx','planning_changes.json','native-api.jsonl']:bind(p/'workspace/output'/n)
rep={
 'task_id':'CB-R2-040','status':'accepted','reviewer':'real50_v2_source_review','independent_of_author':True,
 'candidate':rel(C),'candidate_manifest_sha256':expected,
 'scope':'Full fourteen-stage construction acceptance: genuine source fields, disclosed constructed requirements, public contract, independent reference arithmetic/optimization, 42 actual native author/no-op/reset stages,38 frozen scorer controls, independent actual Docker replays, editable outputs, source/native/history/handoff semantics, isolation and complete assembly. Metadata-only v3 closes stale mapping; no current target-model result or measured-duration acceptance.',
 'blocking_findings':[],'closed_findings':['HANDOFF040-SOP-MAPPING-01','HANDOFF040-REFERENCE-LOCATOR-01'],
 'accepted_features':['continuation','cross_resource','editability'],
 'source':{'family':'UK Food Standards Agency historical product recall summaries','real_notice_ids':['fsa-prin-29-2019','fsa-prin-36-2019','fsa-prin-38-2019','fsa-prin-39-2019'],'real_fields_unchanged':True,'original_publisher_fields':5,'real_notice_count':4,'constructed_requirements':'Internal evidence-review commission, native project/task seeds, scheduling roles/dates/deadlines/capacity, human lock, hypothetical prices, prospective branch information boundary and date-only authorization explicitly disclosed. Not actual local inventory, procurement, payment, completed recall or staff communications.','rights':'Same previously reviewed FSA five-field OGL excerpt with attribution and unchanged rights evidence; no new source/license payload introduced.'},
 'checks':{'assembly_v2':assembly['checks'],'metadata_v3':read(W/'metadata-v3-review.json')['checks'],'raw_source_fields_and_bindings':source['checks'],'independent_milp_cross_checks':len(read(W/'milp-review.json')['cases']),'actual_baseline_milp_optimizations':len(native['optimum_checks']),'independent_actual_source_native_history_numeric':native['checks'],'actual_native_stages':42,'current_scorer_controls':38,'independent_actual_docker_replays':10,'actual_sealed_verifier_payloads':5,'remote_original_artifact_inventories':38,'actual_semantic_handoffs':10},
 'native_reference_rewards':[1]*14,'native_noop_rewards':[0]*14,'native_reset_rewards':[1]*14,
 'scoring_revision_frozen_regrades':15,'scoring_revision_wrong_equivalent_controls':23,'scoring_revision_new_resets':0,
 'execution_files':283,'first_nine_stage_bytes_unchanged':True,'v3_only_metadata_changes':['SOP-MAPPING.md','private/reference/README.md'],
 'reference_review':'Reviewer independently implemented binary-placement MILP without author/scorer imports. Exact zero-gap sequential worst-change then displacement minimization agrees across18 comparison cases and actual native baselines. Separate hindsight is not a usable shared policy. none has individually feasible branches but no shared early policy; two-slot cover optimal(2,19), all-day(2,8), so fee-first selects two-slot. Actual implemented baseline yields renewal(0,0) without new execution. Necessary capacity propagation is sound and does not turn timeout into infeasibility.',
 'stage_reviews':semantic['stage_reviews'],
 'native_semantic_review':'Both actual author/reset preserve4 Project and12 Task identities, dependency child identities and targets, human W7-9 booking, source fields and archival bytes. Only legitimate child modified timestamps advance on saves. Stage12 exact policy sealed and stage13 urgent38 changes only two start dates; stage14 remains unexecuted. All real ERP API operations and trusted observations agree with native Calc outputs and handoffs.',
 'scoring_review':'All5 new native stages independently replay pass. Hindsight-as-shared, changed sealed commitment, frozen movement and modified historical API prefix reject; lawful appended API history passes. Author controls additionally reject wrong objectives/source/fee/human/native identity/completion/branch/changelog/archives and frozen formula outputs, while equivalent formulas/helper sheet/handoff pass. No author-specific plan equality is imposed before commitment. Independent MILP selected the same optimum as author on actual baseline, so no distinct alternative-optimal-plan control is claimed.',
 'isolation_review':'Main environment and previous9 stages match signed earlier runtime; main mounts workspace only as UID1000 on internal agent network, no private observer or Docker socket. New setup only copies public contract/spec. Five actual sealed verifier payloads match independent checks; verifier network none. Exact main Dockerfile freshly rebuilt offline and inspected with openpyxl3.1.5/LibreOffice available and empty tests/solution. Original trial containers/tag already cleaned; no retrospective full-filesystem inspection claim.',
 'long_horizon_accepted':False,'current_version_model_runs':0,'new_external_model_calls_during_review':0,'new_native_resets_during_review':0,
 'limitations':['Native construction/control validity is not target-model success or measured20minute duration. Require a separate version-bound blind model run and independent result review.','All future branches/stages are disclosed prospective scenarios, not unexpected real new-source events. No automatic dynamic-adaptation, clarification or multimodal feature credit.','Four source notices reused: reasoning and cross-step decision depth increase, not source-family variety.','Semantic narrative acceptance uses independent review in addition to machine predicates; machine handoff-presence check alone is insufficient.','Earlier source-review names former canonical metadata; exact historical copies and source-rebinding-v3.json preserve immutable source evidence across promotion.'],
 'evidence_sha256':evidence}
for n,h in evidence.items():assert sha(R/n)==h,n
p=W/'independent-review.json';assert not p.exists();p.write_text(json.dumps(rep,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'status':rep['status'],'candidate_manifest_sha256':expected,'review_sha256':sha(p),'bound_files':len(evidence)}))
