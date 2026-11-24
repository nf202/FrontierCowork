#!/usr/bin/env python3
"""Actual Harbor transport/native grading and negative qualification receipts."""
import hashlib,json,os,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
REV=ROOT.parents[1]/'reviews/20'
HARBOR=Path('/Users/mac/Documents/ChatGPT/COWORK/engineering_lab/no_embodied_replacements_20261009/tasks/33/environment/harbor_venv/bin/harbor')
S=REV/'sessions/reference-final-r3'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return {'path':str(p),'sha256':sha(p)}
def call(name,argv,timeout):
    start=time.time();env=os.environ.copy();env['PYTHONPATH']=str(ROOT/'private')
    with (REV/(name+'.log')).open('w') as log:p=subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT,timeout=timeout,env=env)
    receipt={'argv':argv,'exit_code':p.returncode,'elapsed_s':time.time()-start,'public_inventory':ref(ROOT/'PUBLIC_INVENTORY.json')}
    (REV/(name+'.receipt.json')).write_text(json.dumps(receipt,indent=2)+'\n')
    if p.returncode:raise RuntimeError(name+' process failed; inspect preserved log')
def main():
    cfg=json.loads((S/'session.json').read_text());assert cfg['status']=='SEALED'
    seal=json.loads((S/'seal.json').read_text())
    assert seal['files']=={str(p.relative_to(S/'sealed')):sha(p) for p in sorted((S/'sealed').rglob('*')) if p.is_file()}
    call('harbor_positive_seeded_transport',[str(HARBOR),'run','--path',str(ROOT),'--agent','riverbend_harbor:SeededReference','--agent-kwarg','reference_dir='+str(S/'sealed'),'--jobs-dir',str(REV/'harbor_jobs'),'--job-name','positive_seeded_r1','--n-concurrent','1','--max-retries','0','--quiet'],2100)
    job=REV/'harbor_jobs/positive_seeded_r1'
    result_paths=list(job.glob('*/verifier/result.json'));assert len(result_paths)==1,result_paths
    result=json.loads(result_paths[0].read_text());assert result.get('goal_satisfied') is True,result
    assert result.get('native_executed') is True
    for name in ('untouched','unsafe','no_events'):
        call('negative_'+name,['python3',str(ROOT/'private/package_and_qualify.py'),name],90)
        assert (REV/'verification'/name/'reward.txt').read_text().strip()=='0'
    call('artifact_regressions',['python3',str(ROOT/'private/artifact_regressions.py')],180)
    assert json.loads((REV/'artifact_regressions.json').read_text())['passed']
    receipt={'schema':'riverbend.qualification/v1','passed':True,'scope':'Author native lifecycle + stock Harbor artifact transport + separate fresh native verifier, not model outcome','public_inventory':ref(ROOT/'PUBLIC_INVENTORY.json'),'private_inventory':ref(ROOT/'PRIVATE_INVENTORY.json'),'reference_seal':ref(S/'seal.json'),'reference_native_receipts':[ref(S/(n+'.receipt.json')) for n in ('baseline','issue','native_full','report','quiesce','seal')],'harbor_native_result':ref(result_paths[0]),'harbor_job_result':ref(job/'result.json'),'harbor_transport':ref(REV/'harbor_positive_seeded_transport.receipt.json'),'negative_results':{name:ref(REV/'verification'/name/'result.json') for name in ('untouched','unsafe','no_events')},'artifact_equivalence_and_business_regressions':ref(REV/'artifact_regressions.json'),'model_outcome':None}
    (REV/'QUALIFICATION.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
