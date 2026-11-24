#!/usr/bin/env python3
"""Offline packaging plus genuine tests/test.sh candidate verification."""
import argparse, hashlib, json, os, shutil, subprocess, time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
REV=ROOT.parents[1]/'reviews/20'
def js(p,value):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value,indent=2,sort_keys=True)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inventory(root):return {str(p.relative_to(root)):sha(p) for p in sorted(root.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}
def copy(source,dest):shutil.copytree(source,dest,ignore=shutil.ignore_patterns('__pycache__'),dirs_exist_ok=True)
def prepare():
    for directory in ('environment','tests'):shutil.copyfile(ROOT/'LICENSES.md',ROOT/directory/'LICENSES.md')
    copy(ROOT/'public',ROOT/'environment/public');copy(ROOT/'public',ROOT/'tests/source/public')
    dest=ROOT/'tests/source/private';dest.mkdir(parents=True,exist_ok=True)
    for name in ['evaluate.py','grade_launch.py','validate_traffic.py','validate_traffic_v2.py','worker_guard.py','issue_event.py','incident.json']:shutil.copyfile(ROOT/'private'/name,dest/name)
    for role,tag in [('environment','riverbend20-main:20261012'),('tests','riverbend20-verifier:20261012')]:
        log=REV/(role+'_build.log');log.parent.mkdir(parents=True,exist_ok=True)
        with log.open('w') as f:subprocess.run(['docker','build','--platform','linux/amd64','-t',tag,str(ROOT/role)],stdout=f,stderr=subprocess.STDOUT,check=True)
    subprocess.run(['python3',str(ROOT/'private/freeze.py')],check=True)
def run(case):
    parent=REV/'sessions/reference-final-r3/sealed'
    if case=='reference':candidate=parent
    elif case=='untouched':
        candidate=REV/'cases'/case;copy(ROOT/'public/starter',candidate/'submission')
    else:
        candidate=REV/'cases'/case;copy(parent/'submission',candidate/'submission')
        p=candidate/'submission/design.json';d=json.loads(p.read_text())
        if case=='unsafe':d['traffic']['yellow_s']=0
        elif case=='no_events':d['incident']['apply_events']=False
        elif case=='equivalent':
            d=dict(reversed(list(d.items())))
            report=candidate/'submission/engineering_report.md';report.write_text(report.read_text()+'\nThis equivalent serialization retains the same engineering parameters and operational evidence.\n')
        elif case=='false_publish':d['incident']['decision']='PUBLISH'
        else:raise ValueError(case)
        p.write_text(json.dumps(d,indent=4)+'\n')
    out=REV/'verification'/case;out.mkdir(parents=True,exist_ok=False)
    runtime=json.loads((ROOT/'RUNTIME.json').read_text())
    argv=['docker','run','--rm','--pull=never','--platform','linux/amd64','--name','replacement20-verify-'+case,'--user','0:0','--network','none','--cpus','1','--memory','1536m','--pids-limit','128','-v',str((candidate/'submission').resolve())+':/workspace/submission:ro','-v',str((parent/'authority.json').resolve())+':/run/riverbend-authority/authority.json:ro','-v',str(out.resolve())+':/logs/verifier','--entrypoint','/bin/sh',runtime['verifier_image_id'],'/tests/test.sh']
    start=time.time()
    with (out/'host.log').open('w') as f:proc=subprocess.run(argv,stdout=f,stderr=subprocess.STDOUT,timeout=1800)
    js(out/'host_receipt.json',{'argv':argv,'exit_code':proc.returncode,'elapsed_s':time.time()-start,'source_inventory_sha256':sha(ROOT/'PUBLIC_INVENTORY.json'),'verifier_image_id':runtime['verifier_image_id'],'reference_seal_sha256':sha(parent.parent/'seal.json')})
    print(case,(out/'reward.txt').read_text().strip())
def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['prepare','reference','untouched','unsafe','no_events','equivalent','false_publish']);a=p.parse_args()
    prepare() if a.mode=='prepare' else run(a.mode)
if __name__=='__main__':main()
