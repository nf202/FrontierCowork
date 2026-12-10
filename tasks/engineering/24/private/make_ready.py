import pathlib,json,hashlib,datetime,sys
root=pathlib.Path(__file__).resolve().parents[1];review=root.parents[1]/'reviews/24'
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return {'path':str(p.resolve()),'sha256':sha(p)}
native_job=review/'harbor/reference_native_final_r3'
native_reports=list(native_job.glob('*/verifier/result.json'));assert len(native_reports)==1,native_reports
native=load(native_reports[0]);assert native['evaluation_status']=='scored' and native['strict_pass'] is True,native
independent=review/'INDEPENDENT_REVIEW.json';assert load(independent)['status']=='independent_native_artifact_validation_pass'
smoke=root/'runtime/sessions/native_smoke_20261012';empty=load(smoke/'grade/result.json');assert empty['evaluation_status']=='scored' and empty['strict_pass'] is False
assert load(smoke/'session.json')['status']=='cleaned'
assert load(review/'IMAGE_AUDIT.json')['public_matches'] and load(review/'ASSET_REPLACEMENT_AUDIT.json')['complete']
qualification={'schema':'replacement24-qualification/v1','status':'PASS','model_trial':False,'standard_harbor_native_reference':ref(native_reports[0]),'harbor_job_result':ref(native_job/'result.json'),'independent_review':ref(independent),'legitimate_alternative':ref(review/'full_alternative_grade_final/result.json'),'untouched_final_image':ref(smoke/'grade/result.json'),'empty_episode_lifecycle':ref(smoke/'session.json'),'image_audit':ref(review/'IMAGE_AUDIT.json'),'asset_replacement_audit':ref(review/'ASSET_REPLACEMENT_AUDIT.json'),'preserved_infra_attempts':[str(review/'harbor/reference_native_final'),str(review/'harbor/reference_native_final_r2')],'post_review_changes':'Only runtime integration: empty inherited entrypoint, native Compose network isolation, read permissions for separate artifact verifier, absolute Harbor output path, operator module name. Scientific evaluator hashes match independent review.'}
for key in ['private/evaluate.py','private/check_scene.py']:
    assert sha(root/key)==load(independent)['source_hashes_at_completion'][key],key
runtime_review=review/'runtime_resource_r2/RUNTIME_RESOURCE_VALIDATION.json'
assert load(runtime_review)['status']=='PASS'
qualification['runtime_resource_revision']=ref(runtime_review)
runtime_independent=review/'runtime_resource_r2/independent_probe_final/summary.json'
assert load(runtime_independent)['all_passed'] is True
for name in ['session_ops.py','grader_process.py']:
    assert sha(root/'runtime'/name)==load(runtime_independent)['source_sha256'][name]
qualification['runtime_independent_exception_path_review']=ref(runtime_independent)
runtime_disposition=review/'runtime_resource_r2/INDEPENDENT_RUNTIME_REVIEW.json'
assert load(runtime_disposition)['status']=='PASS'
qualification['runtime_independent_disposition']=ref(runtime_disposition)
qualification['post_review_changes']+=' Runtime r2: explicit no-extra-swap on main/grader; exact-CID stop-first grader supervisor, timeout/reap evidence. Public assets, evaluator, native reference, images unchanged; no scientific qualification rerun.'
(root/'QUALIFICATION.json').write_text(json.dumps(qualification,indent=2)+'\n')
images=load(root/'runtime/images.json');ops=root/'runtime/session_ops.py';python='/usr/bin/python3'
def hook(action,extra=[]):return {'argv':[python,str(ops),action,'--session','{SESSION}','--owner','{OWNER}']+([] if action=='create' else ['--cid','{FULL_CID}'])+extra,'cwd':str(root),'source':ref(ops)}
ready={'schema':'fresh-astra-admission/v1','task_id':'24','source_id':'30','revision':'20261012-original-final','builder_agent':'/root/replace_external_24','independent_validator_agent':'/root/replace_external_24/validator','independent_grader_agent':'/root/replace_external_24/validator','status':'READY_FOR_ASTRA','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'qualification':ref(root/'QUALIFICATION.json'),
 'public':{'full_instruction':ref(root/'public/instruction.md'),'root':str(root/'public'),'inventory':ref(root/'PUBLIC_INVENTORY.json'),'interface':ref(root/'runtime/PUBLIC_INTERFACE.md'),'permitted_write_roots':['/workspace','/tmp','/home/engineer'],'delivered_solution_roots':['/workspace/submission'],'public_mount':'/task baked read-only in immutable main image; no host public/private bind'},
 'runtime':{'main_image':images['main'],'verifier_image':images['verifier'],'platform':'linux/arm64','uid':'60000:60000','cpus':2,'memory_mb':3072,'pids':256,'network_policy':'Docker --network none; native Harbor Compose network_mode:none','read_only_rootfs':True,'mount_allowlist':[{'type':'named_volume','name':'replacement24-{SESSION}','target':'/workspace','writable':True},{'type':'tmpfs','target':'/tmp','size':'1g','mode':'1777'},{'type':'tmpfs','target':'/home/engineer','size':'64m','uid':60000,'gid':60000,'mode':'0700'}],'candidate_visible_paths':['/task','/workspace','/tmp','/home/engineer','OS/application paths'],'private_mounts':[],'public_execution_api':hook('exec',['--','{COMMAND}','{ARG...}']),'standard_harbor_task':ref(root/'task.toml'),'image_audit':ref(review/'IMAGE_AUDIT.json')},
 'clock':{'active_solve_seconds':3600,'origin':'healthy/input-ready environment plus first full public-task exposure to fresh model; dispatcher records exposure, first token and first tool separately','setup_allowance_seconds':600,'dormant_ready_allowance_seconds':600,'settlement_allowance_seconds':60,'cleanup_allowance_seconds':120,'independent_grade_allowance_seconds':600,'native_solve_computation_counts':True,'lifecycle_owner':'shared signed dispatcher monitor; no task-local watchdog'},
 'operator':{'create':hook('create'),'exec':hook('exec',['--','{COMMAND}','{ARG...}']),'checkpoint':None,'quiesce':hook('quiesce'),'seal':hook('seal'),'cleanup':hook('cleanup'),'grade':hook('grade',['--evidence','{FRESH_EVIDENCE_DIRECTORY}']),'terminal_order':['quiesce','seal','cleanup','grade'],'reset':'Use a new session identity and new empty named volume; old sealed episodes are immutable. Never resume a terminal candidate.'},
 'private_inventory':{'inventory':ref(root/'PRIVATE_INVENTORY.json'),'grading_output_schema':{'evaluation_status':['scored','infrastructure_error'],'strict_pass':'bool only for scored; null on infrastructure error','reward_txt':'1.0 for strict_pass, 0.0 otherwise; result.json determines infrastructure validity'},'independent_grade_command':['docker','run','--rm','--network','none','--cpus','2','--memory','3g','--pids-limit','256','--cap-drop','ALL','--cap-add','DAC_OVERRIDE','--cap-add','DAC_READ_SEARCH','--security-opt','no-new-privileges','--mount','type=bind,src={SEALED_SUBMISSION},dst=/workspace/submission,readonly','--mount','type=bind,src={FRESH_EVIDENCE_DIRECTORY},dst=/logs/verifier',images['verifier'],'sh','/tests/test.sh']},
 'admission_notes':['No old model outcome inherited. No fresh model has been started by builder.','Reference scene/solution and private grader are absent from main image. Public target rendering is authored input, not editable solution.','Verifier checks native numerical/geometry/state consistency and editable source freshness; no claim of calibrated real-world CFD or subjective image quality.','Harbor abstract policy field is public because this local Docker provider rejects no-network; native Compose physically enforces none.']}
ready['revision']='20261012-original-runtime-r2'
ready['revision_history']={'previous_revision':'20261012-original-final','previous_ready_sha256':'7c5f1544aaaf5ac496c011cf26e05caf13359be0eb516bf081a93fad0b7f3d30','preserved_previous_snapshot':str(review/'runtime_resource_r2/before'),'scope':'Host runtime-only no-extra-swap and exact-CID grader timeout reaping; public/science/images unchanged.'}
ready['pre_exposure_revision']={'exposure':None,'attempt_ids':[],'basis':'Dispatcher explicitly confirmed no task24 model or container created before requesting this revision; builder has started no model.'}
ready['runtime']['memory_swap_mb']=3072
ready['runtime']['inventory']=ref(root/'RUNTIME_INVENTORY.json')
ready['runtime']['grader_supervisor']=ref(root/'runtime/grader_process.py')
ready['runtime']['resource_revision_validation']=ref(runtime_review)
ready['private_inventory']['independent_grade_command']=ready['operator']['grade']['argv']
ready['private_inventory']['grading_supervision']={'source':ref(root/'runtime/grader_process.py'),'container_execution':['docker','create','--memory','3g','--memory-swap','3g','{OTHER_PINNED_FLAGS}','{VERIFIER_IMAGE_ID}','sh','/tests/test.sh'],'actual_exact_argv_receipt':'{FRESH_EVIDENCE_DIRECTORY}/grader_lifecycle.json','contract':'Acquire/persist full CID before start; verify session/owner/role labels and image; bounded wait600; stop exact owned CID on timeout; verify stopped; remove; verify absent. Supervision failure is infrastructure_error with strict_pass:null. Cleanup uses separate finite bounded calls.'}
(root/'READY_FOR_ASTRA.json').write_text(json.dumps(ready,indent=2)+'\n');print(json.dumps({'ready':str(root/'READY_FOR_ASTRA.json'),'sha256':sha(root/'READY_FOR_ASTRA.json'),'images':images}))
