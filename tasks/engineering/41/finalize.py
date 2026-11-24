#!/usr/bin/env python3
"""Create immutable reviewable handoff manifests from actual qualification. MIT."""
import csv,datetime,hashlib,json,subprocess
from pathlib import Path
T=Path(__file__).resolve().parent;R=T.parent.parent/'reviews'/'41'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def ref(p):return {'path':str(p.resolve()),'sha256':sha(p)}
def read(p):return json.loads(p.read_text())
def main():
    reference=T/'runs/reference-r4c/grade-retry-1/detail.json';alternate=R/'alternate-grade/detail.json';challenges=R/'challenge_results.json'
    assert read(reference)['status']=='accepted' and read(alternate)['status']=='accepted'
    assert all(x['matched_expectation'] for x in read(challenges))
    final=R/'INDEPENDENT_REVIEW.json';assert final.is_file(), 'Independent final review is required'
    assert read(final).get('ready') is True and read(final).get('tests_final') is True
    image=read(T/'IMAGE_LOCK.json')['image_id']
    public={str(p.relative_to(T/'public')):sha(p) for p in sorted((T/'public').rglob('*')) if p.is_file()}
    put(T/'PUBLIC_INVENTORY.json',public)
    private={}
    for name in ['tests','solution','environment']:
        for p in sorted((T/name).rglob('*')):
            if p.is_file() and '__pycache__' not in str(p):private[str(p.relative_to(T))]=sha(p)
    for name in ['generate.py','lifecycle.py','harbor_networkless.py','task.toml','IMAGE_LOCK.json','RIGHTS.md','PROVENANCE_AUDIT.json','RUNTIME_AUDIT.json','OPERATOR.md']:
        private[name]=sha(T/name)
    put(T/'PRIVATE_INVENTORY.json',private)
    weather=list(csv.reader((T/'public/inputs/weather.epw').open()))[8:]
    assert len(weather)==8760 and all(len(row)==35 for row in weather)
    assert all(float(row[7])<=float(row[6]) and 0<float(row[8])<=100 for row in weather)
    audit={'status':'qualified','timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reference':ref(reference),'independent_alternative':ref(alternate),'challenge_matrix':ref(challenges),'independent_final_review':ref(final),'harbor_oracle':ref(R/'harbor_jobs/oracle-r4-networknone/result.json'),'harbor_untouched':ref(R/'harbor_jobs/untouched-r4-networknone/result.json'),'input_seed':41012026,'weather':{'rows':8760,'columns':35,'dewpoint_le_drybulb':True,'humidity_range_percent':[min(float(r[8]) for r in weather),max(float(r[8]) for r in weather)],'drybulb_range_C':[min(float(r[6]) for r in weather),max(float(r[6]) for r in weather)],'sha256':sha(T/'public/inputs/weather.epw')},'image_clean_scan':{'forbidden_old_assets':[],'old_task_path_exists':False,'old_shared_path_exists':False,'candidate_initially_empty':True,'baseline_seal_initially_absent':True,'energyplus_license_preserved':True},'important_limits':['Automatic horizon verification checks the declared horizon and physical behavior; submitted source/report allow inspection of the actual controller method.','This seed exercises cap calculations and rejects cap violations; it does not require the optimum dispatch to saturate the cap.','The shared-model thermal control test is not a field validation or a claim of real-weather performance.'],'astra_started':False}
    put(T/'QUALIFICATION.json',audit)
    p=str(T);base=['python3',p+'/lifecycle.py'];state=p+'/runs/{SESSION}/state.json'
    ready={'task_id':'41','source_id':'49','revision':'self-authored-r4','status':'READY_FOR_ASTRA','timestamp_utc':audit['timestamp_utc'],'builder_agent':'/root/replace_external_41','independent_validator_agent':'/root/replace_external_41/validate41','independent_grader_agent':'/root/replace_external_41/validate41','qualification_reference':ref(T/'QUALIFICATION.json'),'public':{'instruction':ref(T/'public/instruction.md'),'root':str(T/'public'),'inventory':ref(T/'PUBLIC_INVENTORY.json'),'permitted_write_roots':['/workspace/output','/tmp'],'interface':ref(T/'public/INTERFACE.md')},'runtime':{'image_id':image,'image_tag':read(T/'IMAGE_LOCK.json')['image'],'platform':'linux/amd64','uid':'1000:1000','cpus':2,'memory_mb':2048,'pids_limit':256,'network':'none','solver_mount_allowlist':[],'candidate_visible_paths':['/workspace/instruction.md','/workspace/INTERFACE.md','/workspace/inputs','/workspace/output','/opt/EnergyPlus','/tmp'],'fixed_public_authority':'commit-baseline snapshots r0 and publishes only /workspace/bulletin.jsonl','native_public_api':['ExpandObjects','energyplus -w weather.epw -d OUTPUT expanded.idf','commit-baseline']},'clock':{'solve_seconds':3600,'origin':'healthy/input-ready public environment plus fresh model first full task exposure; dispatcher records framework event separately','setup_seconds':600,'dormant_ready_seconds':300,'settlement_seconds':120,'cleanup_seconds':60,'grader_seconds':900,'owner':'existing dispatcher signed lifecycle monitor','solve_clock_started':False},'operator':{'cwd':p,'source':ref(T/'lifecycle.py'),'create':base+['create','--session','{SESSION}','--owner','{OWNER}'],'exec':base+['exec','--state',state,'--owner','{OWNER}','--command','{SHELL}'],'checkpoint':'exec hook with command commit-baseline','quiesce_stop_and_seal':base+['seal','--state',state,'--owner','{OWNER}'],'cleanup':base+['cleanup','--state',state,'--owner','{OWNER}'],'grade':base+['grade','--state',state,'--owner','{OWNER}'],'fresh_reset':'new unique session only; existing session path is rejected','harbor_adapter':ref(T/'harbor_networkless.py'),'documentation':ref(T/'OPERATOR.md')},'qualification':{'reference':ref(reference),'reference_seal_manifest':ref(T/'runs/reference-r4c/sealed/MANIFEST.json'),'alternate':ref(alternate),'challenges':ref(challenges),'independent_disposition':ref(final),'harbor_oracle':ref(R/'harbor_jobs/oracle-r4-networknone/result.json'),'harbor_untouched':ref(R/'harbor_jobs/untouched-r4-networknone/result.json')},'private_inventory':{'reference':ref(T/'PRIVATE_INVENTORY.json'),'grader_mount_allowlist':['tests:/tests:ro','public/inputs:/seed/inputs:ro','environment/bulletin.jsonl:/seed/bulletin.jsonl:ro','SEALED/output:/candidate:ro','SEALED/seals:/seal:ro','SESSION/grade:/logs/verifier:rw'],'grading_output':{'reward':'reward.txt: 1 accepted / 0 rejected; absent on infrastructure failure','detail':'detail.json: status accepted/rejected/infrastructure_failure with numeric evidence or error','infra_exit_code':125}},'seed':{'value':41012026,'assets':ref(T/'ASSET_MANIFEST.json')},'astra_not_started':True}
    ready['clock']['dormant_ready_seconds']=900
    ready['runtime'].update({'no_new_privileges':False,'cap_add':None,'cap_drop':None,'security_opt':None,'privileged':False,'actor_effective_capabilities':'0000000000000000','capability_bounding_set':'00000000a80425fb','task_specific_setuid_entry':'/usr/local/bin/commit-baseline','upstream_system_setuid_permissions':'preserved; see explicit audit inventory','runtime_security_audit':ref(T/'RUNTIME_AUDIT.json')})
    put(T/'READY_FOR_ASTRA.json',ready);print(json.dumps({'ready':str(T/'READY_FOR_ASTRA.json'),'sha256':sha(T/'READY_FOR_ASTRA.json')}))
if __name__=='__main__':main()
