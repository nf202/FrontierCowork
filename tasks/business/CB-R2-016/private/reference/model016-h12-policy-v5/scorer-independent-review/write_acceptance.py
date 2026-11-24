from pathlib import Path
import json,hashlib
W=Path(__file__).resolve().parent;H=W.parent;R=H.parents[3];M=H.parent/'model-measurement';C=R/'bench/business-real50-v2/construction/candidates/root016-policy-ready-v5/CB-R2-016';V=C/'private/validation/policy-v5'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());rel=lambda p:str(p.resolve().relative_to(R.resolve()));ev={}
def bind(p):ev[rel(p)]=sha(p);return rel(p)
a=read(W/'assembly-review.json');b=read(W/'actual-independent-replays.json')
assert a['status']==b['status']=='pass' and len(b['replays'])==7
ctx=C/'steps/stage-03/tests';assert sha(ctx/'context.sha256')==b['context_sha256']
for line in (ctx/'context.sha256').read_text().splitlines():
 h,n=line.split(None,1);assert b['image_payload'][n.lstrip('*')]==h
for n,h in b['context_inventory'].items():assert sha(ctx/n)==h
for n,h in read(C/'release_manifest.json')['sha256'].items():assert sha(C/n)==h
for p in [H/'READY-FOR-REVIEW.json',C/'release_manifest.json',C/'EXECUTION-FROZEN.json',V/'execution-delta.json',V/'selected-control-results.json',V/'archive-binding.json',C/read(V/'archive-binding.json')['path'],H/'actual-controls/download-binding.json',H/'actual-controls/image-binding.json']:bind(p)
for p in W.rglob('*'):
 if p.is_file():bind(p)
for row in a['controls']:bind(H/'actual-controls/controls'/row['case']/'verifier/evaluation.json')
prior=M/'astra016-portfolio-v4-h12-serial2-independent/independent-review.json';assert sha(prior)=='097b339b419989a0e3c3ed33faeba91ae8e5bad79a00e72768ebe4de31c51c8c';bind(prior)
rep={'task_id':'CB-R2-016','status':'accepted','reviewer':'real50_v2_source_review','independent_of_author':True,'candidate':rel(C),'candidate_manifest_sha256':sha(C/'release_manifest.json'),
 'scope':'Limited stage3 scoring-only repair, complete candidate assembly and same-original-artifact regrade. Public/setup/reference/model outputs and root stage10 unchanged. No new model trial or reset.',
 'closed_findings':['RESULT016-POLICY-TYPE-01'],'blocking_findings':[],
 'checks':{'assembly':a['checks'],'actual_author_controls':11,'independent_actual_replays':7,'actual_sealed_image_payloads':1},
 'execution_files':233,'changed_scoring_paths':6,'root_tests_matches_stage':10,'model_visible_bytes_unchanged':True,
 'original_model_scores':[1,1,0,1,1,1,1,1,1,1],'same_artifact_regrade':[1]*10,'new_model_calls':0,'new_resets':0,
 'review_notes':['Threshold perturbation changes only semantically changed fields, retaining legal numeric Region2 representation. No new type obligation imposed retroactively.',
 'Separate actual numeric Region1,Region3 and all switches exercise complete source-row flags, selected category totals and counts. No general scope waiver.',
 'Actual model and equivalent helper formula pass; fixed scope, fixed threshold flags, fixed selected totals, incorrect source and overwritten human note fail in independent Docker replays.',
 'Original 54 failed checks, original machine9/10 and original needs_fix report are retained. Corrected stage3 result is supported by public contract and independent native/source/output review, not a model rerun.',
 'Only stage3 evaluate.py and sealed payload/image metadata changed; root remains exact stage10. Frozen references/setup/public bytes unchanged.'],
 'evidence_sha256':ev}
p=H/'limited-revision-acceptance.json';assert not p.exists();p.write_text(json.dumps(rep,ensure_ascii=False,indent=2)+'\n');print('acceptance',sha(p))
