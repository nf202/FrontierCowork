#!/usr/bin/env python3
"""Bounded session primitives; solve clock/lifecycle authority is the dispatcher."""
import argparse,pathlib,json,subprocess,re,hashlib,datetime,sys
from grader_process import run_grader
ROOT=pathlib.Path(__file__).resolve().parents[1]
def run(argv,**kw):kw.setdefault('timeout',120);return subprocess.run(argv,check=True,text=True,capture_output=True,**kw)
def image(kind):return json.loads((ROOT/'runtime/images.json').read_text())[kind]
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=argparse.ArgumentParser();p.add_argument('action',choices=['create','exec','quiesce','seal','cleanup','grade']);p.add_argument('--session',required=True);p.add_argument('--owner',required=True);p.add_argument('--cid');p.add_argument('--candidate');p.add_argument('--evidence');a,extra=p.parse_known_args();a.command=extra
if not re.fullmatch(r'[a-zA-Z0-9_-]{6,80}',a.session) or not re.fullmatch(r'[a-zA-Z0-9_/-]{3,120}',a.owner):raise SystemExit('invalid session/owner')
record=ROOT/'runtime/sessions'/a.session/'session.json'
if a.action=='create':
    if record.exists():raise SystemExit('session already exists; use fresh identity')
    volume='replacement24-'+a.session
    run(['docker','volume','create','--label','replacement24.session='+a.session,'--label','replacement24.owner='+a.owner,volume])
    cmd=['docker','run','-d','--name','replacement24-'+a.session,'--label','replacement24.session='+a.session,'--label','replacement24.owner='+a.owner,'--network','none','--cpus','2','--memory','3g','--memory-swap','3g','--pids-limit','256','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--user','60000:60000','--mount','type=volume,src='+volume+',dst=/workspace','--tmpfs','/tmp:rw,nosuid,nodev,size=1g,mode=1777','--tmpfs','/home/engineer:rw,nosuid,nodev,size=64m,uid=60000,gid=60000,mode=700',image('main'),'sleep','infinity']
    cid=run(cmd).stdout.strip();info=json.loads(run(['docker','inspect',cid]).stdout)[0];r={'session':a.session,'owner':a.owner,'cid':cid,'volume':volume,'image':info['Image'],'status':'ready','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'create_argv':cmd,'mounts':info['Mounts']}
    run(['docker','exec','--user','60000:60000',cid,'python3','-c','import pathlib,numpy,PIL; assert pathlib.Path("/task/instruction.md").is_file(); assert not pathlib.Path("/workspace/submission").exists()'])
    probe='import pathlib,hashlib,json;root=pathlib.Path("/task");print(json.dumps([dict(path=str(p.relative_to(root)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(root.rglob("*")) if p.is_file()]))'
    actual=json.loads(run(['docker','exec','--user','60000:60000',cid,'python3','-c',probe]).stdout)
    if actual!=json.loads((ROOT/'PUBLIC_INVENTORY.json').read_text())['files']:
        run(['docker','stop','--time','1',cid]);run(['docker','rm',cid]);run(['docker','volume','rm',volume]);raise RuntimeError('image public inventory mismatch; exact newly created resources removed')
    r['public_inventory_sha256']=sha(ROOT/'PUBLIC_INVENTORY.json');save(record,r);print(json.dumps(r));sys.exit()
r=json.loads(record.read_text())
if r['owner']!=a.owner or r['session']!=a.session or r['cid']!=a.cid:raise SystemExit('owner/session/full CID mismatch')
info=None if a.action=='grade' else json.loads(run(['docker','inspect',a.cid]).stdout)[0]
if info and (info['Config']['Labels'].get('replacement24.session')!=a.session or info['Config']['Labels'].get('replacement24.owner')!=a.owner or info['Image']!=r['image']):raise SystemExit('container identity mismatch')
if a.action=='exec':
    if r['status']!='ready' or not info['State']['Running']:raise SystemExit('session is terminal')
    command=a.command[1:] if a.command[:1]==['--'] else a.command
    if not command:raise SystemExit('missing argv')
    completed=subprocess.run(['docker','exec','--user','60000:60000','-w','/workspace',a.cid,*command]);sys.exit(completed.returncode)
elif a.action=='quiesce':
    if r['status']!='ready':raise SystemExit('not active')
    run(['docker','stop','--time','2',a.cid]);r['status']='stopped';save(record,r);print(json.dumps(r))
elif a.action=='seal':
    if r['status']!='stopped' or info['State']['Running']:raise SystemExit('must stop exact container first')
    dest=record.parent/'sealed';dest.mkdir();candidate=dest/'submission'
    cp=subprocess.run(['docker','cp',a.cid+':/workspace/submission',str(candidate)],capture_output=True,text=True)
    if cp.returncode:
        if 'Could not find' in cp.stderr or 'No such file' in cp.stderr:candidate.mkdir()
        else:raise RuntimeError(cp.stderr)
    files=[]
    for f in sorted(candidate.rglob('*')):
        if f.is_symlink():raise ValueError('cannot seal symlink')
        if f.is_file():files.append({'path':str(f.relative_to(candidate)),'sha256':sha(f),'bytes':f.stat().st_size})
    receipt={'session':a.session,'owner':a.owner,'cid':a.cid,'image':r['image'],'candidate':str(candidate),'files':files,'quiescent':True};save(dest/'receipt.json',receipt);r['status']='sealed';r['sealed']=str(candidate);save(record,r);print(json.dumps(receipt))
elif a.action=='grade':
    if r['status'] not in ['sealed','graded','cleaned']:raise SystemExit('unsealed session')
    candidate=pathlib.Path(a.candidate or r['sealed']).resolve();evidence=pathlib.Path(a.evidence or str(record.parent/'grade')).resolve();evidence.mkdir(parents=True,exist_ok=True)
    if str(candidate)!=r['sealed']:raise SystemExit('grade requires original sealed submission')
    receipt=json.loads((candidate.parent/'receipt.json').read_text());actual=[{'path':str(f.relative_to(candidate)),'sha256':sha(f),'bytes':f.stat().st_size} for f in sorted(candidate.rglob('*')) if f.is_file()]
    if receipt['files']!=actual or receipt['cid']!=a.cid:raise SystemExit('sealed inventory changed')
    if any(evidence.iterdir()):raise SystemExit('grade requires a fresh empty evidence directory')
    lifecycle=run_grader(image('verifier'),candidate,evidence,a.session,a.owner,timeout=600)
    if lifecycle['status']!='completed' or not lifecycle['reaped'] or lifecycle.get('exit_code')!=0 or lifecycle.get('stopped_state',{}).get('OOMKilled') or not (evidence/'result.json').is_file():
        save(evidence/'result.json',{'task':'replacement-display24-source30','evaluation_status':'infrastructure_error','strict_pass':None,'scientific_outcome':None,'error':'private grader supervision failed','grader_lifecycle':str(evidence/'grader_lifecycle.json')});(evidence/'reward.txt').write_text('0.0\n')
    r['grade_result']=str(evidence/'result.json');r['grader_lifecycle']=str(evidence/'grader_lifecycle.json');save(record,r);print((evidence/'result.json').read_text())
    if json.loads((evidence/'result.json').read_text())['evaluation_status']=='infrastructure_error':sys.exit(2)
elif a.action=='cleanup':
    if r['status'] not in ['sealed','graded']:raise SystemExit('seal before cleanup')
    if info['State']['Running']:raise SystemExit('must be stopped')
    volume=json.loads(run(['docker','volume','inspect',r['volume']]).stdout)[0]
    if volume['Labels'].get('replacement24.session')!=a.session or volume['Labels'].get('replacement24.owner')!=a.owner:raise SystemExit('volume identity mismatch')
    run(['docker','rm',a.cid]);run(['docker','volume','rm',r['volume']]);r['status']='cleaned';save(record,r);print(json.dumps(r))
