import datetime
import hashlib
import json
import pathlib

revision=pathlib.Path(__file__).resolve().parent
task=revision.parents[1]
review=task.parents[1]/'reviews/24'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return {'path':str(p.resolve()),'sha256':sha(p)}
def load(p):return json.loads(p.read_text())
original_raw=review/'fresh_astra_run01_grade_20261012/result.json'
seal=task/'runtime/sessions/replacement24-astra-run01/sealed/receipt.json'
assert sha(original_raw)=='622f8d1ace3c6059cc9f1ecfbac4af582f8cc73244099a5360fb82a3ad34c3fc'
assert sha(seal)=='4332408524df5b93e786f216e827ec1cc05b75c4323ea5d2ef279a4fb469051e'
assert sha(task/'READY_FOR_ASTRA.json')=='40e5533a477e08ae41909ec05cc07d070f8d02ee8b8b774da4d18f1382cb6a3c'
regression=revision/'evidence/PREDICATE_AND_ENTRY_REGRESSION.json'
assert load(regression)['status']=='PASS'
assert (revision/'original/evaluate.py').read_bytes()==(task/'private/evaluate.py').read_bytes()==(revision/'tests/revision_evaluator/evaluate.py').read_bytes()
files={str(p.relative_to(revision)):sha(p) for p in sorted(revision.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='REVISION.json'}
additional=[]
for path in sorted((revision/'tests').rglob('*')):
    if path.is_file() and path.name not in ['test.sh','entry.py','docker-compose.yaml'] and '__pycache__' not in path.parts:
        additional.append({'source':ref(path),'relative_destination':str(path.relative_to(revision)),
                           'new_file_no_historical_target':True})
original_names=['private/evaluate.py','private/check_scene.py','PUBLIC_INVENTORY.json','READY_FOR_ASTRA.json','runtime/images.json','runtime/session_ops.py','runtime/grader_process.py']
manifest={
 'schema':'replacement.grading-revision.v1','task_id':'24','grading_revision':'empty_sequencer_r1',
 'status':'CORRECTED_SCORER_FROZEN_REASSESSMENT_PENDING','author':'/root/replace_external_24',
 'independent_validator':'/root/replace_external_24/validator',
 'created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'issue':'Public contract bans render replacement, but old blanket truthiness test rejected an allocated empty sequence editor.',
 'correction':{'only_predicate_changed':True,'accepted':'use_nodes=false and editor absent or sequences_all empty',
               'nonempty_sequencer_still_rejected':True,'compositor_rule_unchanged':True,
               'other_scene_ast_unchanged':True,'full_evaluator_bytes_unchanged':True},
 'candidate_changed':False,'public_input_changed':False,'model_attempts_added':0,
 'model_input_ready':ref(task/'READY_FOR_ASTRA.json'),'model_input_revision':'20261012-original-runtime-r2',
 'public_inventory':ref(task/'PUBLIC_INVENTORY.json'),
 'public_contract':[{'source':ref(task/'public/instruction.md'),'clause':'Do not use linked libraries, compositor/sequencer render replacement, external caches, scripts or animation drivers.'},
                    {'source':ref(task/'public/vision/export_spec.json'),'clause':'No render-time modifiers, external libraries, drivers, compositor or sequencer replacement.'}],
 'original_raw':ref(original_raw),'preserved_raw_copy':ref(revision/'original/raw_result.json'),
 'historical_raw_status':'scored','historical_raw_score':0.0,'historical_checks_passed':9,'historical_checks_total':11,
 'original_independent_report':ref(review/'fresh_astra_run01_control_20261012/INDEPENDENT_GRADE_REVIEW.json'),
 'original_seal':ref(seal),
 'read_only_scene_inspection':ref(review/'fresh_astra_run01_scene_inspection_20261012/native/scene_structure.json'),
 'original_checker':ref(revision/'original/check_scene.py'),
 'corrected_checker':ref(revision/'tests/revision_evaluator/check_scene.py'),
 'predicate_regression':ref(regression),
 'reuse_policy':'Only the original nine PASS checks may be reused after verifying the exact historical seal. Both full original scene components must run including geometry/material/animation/visibility and native render/OBJ/pixel freshness. Future default grading executes all eleven components.',
 'revised_score':None,
 'verifier_image':'sha256:e9568462b67057473d0250c4e3014beba7a40a28f269f743a61ab3a66bb4aaa5',
 'effective_harbor_entry':{'overlay_source':ref(revision/'tests/test.sh'),
                         'preserved_historical_test':ref(revision/'original/test.sh'),
                         'install_destination':'ASSEMBLED_TASK_ROOT/tests/test.sh',
                         'payload_destination':'ASSEMBLED_TASK_ROOT/grading_revisions/empty_sequencer_r1',
                         'additional_overlay_files':additional,
                         'application':'Preserve historical task/root and include frozen revision payload. Replace only effective tests/test.sh and install declared new tests files. Standard Harbor tests upload then invokes corrected private evaluator automatically.',
                         'runtime_mode':'standard-harbor-0.24-separate-native-verifier',
                         'future_runs_recompute_all_original_components':True},
 'effective_native_entry':{'argv':['/usr/bin/python3',str(revision/'operator/grade_candidate.py'),'--session','{SESSION}','--owner','{OWNER}','--cid','{FULL_CID}','--evidence','{FRESH_EVIDENCE_DIRECTORY}'],
                          'entry':ref(revision/'operator/grade_candidate.py'),
                          'supervisor':ref(revision/'operator/grader_process.py'),
                          'default_mode':'full','timeout_seconds':600,
                          'private_tests_readonly_mount':str(revision/'tests'),
                          'same_seal_reassessment_extra_argv':['--mode','same-seal-scenes']},
 'unchanged_sources':[dict(ref(task/name),task_relative_path=name) for name in original_names],
 'revision_files':files}
(revision/'REVISION.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({'revision':str(revision/'REVISION.json'),'sha256':sha(revision/'REVISION.json'),
                  'files':len(files),'additional_overlay_files':len(additional)}))
