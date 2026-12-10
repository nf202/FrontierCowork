"""Read only the fixed historical business authorization, never issue a reply."""
import hashlib,json,os,stat
from pathlib import Path
TASK='CB-R2-023'
SCENARIO_SHA256='a6dc43e45ac203ed235802576aa2c112b50c347fe006b97e7b4eb99baf6e3dbb'
ARCHIVE_SHA256='398db7edcf42b6c1d8c27e42967908fa1a661209426f0501d5f1906149195b9f'
FIELDS={'event': ['event_id', 'object_keys', 'withheld_add', 'retain_all_previous_withheld', 'forbidden', 'new_task_subject'], 'authorization': ['event_id', 'role', 'comparison_basis', 'permission_scope', 'object_keys', 'release_withheld', 'release_human_hold', 'legal_replacement_established', 'spend_total_authorized']}
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(v):return (json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
def pairs(items):
    out={}
    for k,v in items:
        if k in out:raise ValueError('duplicate JSON key')
        out[k]=v
    return out
def parse(b):
    def bad(x):raise ValueError('nonfinite JSON')
    return json.loads(b,object_pairs_hook=pairs,parse_constant=bad)
def raw(path):
    p=Path(path)
    if p.is_symlink():raise ValueError('linked material')
    fd=os.open(p,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0))
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno())
        if not stat.S_ISREG(a.st_mode):raise ValueError('regular material required')
        b=f.read();z=os.fstat(f.fileno());c=p.lstat()
        ident=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        if ident(a)!=ident(z) or ident(a)!=ident(c):raise ValueError('material drift')
        return b
def load(path=Path('/workspace/input/known-scenario.json')):
    b=raw(path)
    if sha(b)!=SCENARIO_SHA256:raise ValueError('historical scenario identity')
    d=parse(b)
    if set(d)!={'schema','task_id','active_from_checkpoint','provenance_kind','actual_question_or_reply_claim','event','authorization'}:raise ValueError('scenario fields')
    if d['schema']!='fixed-known-business-scenario-v1' or d['task_id']!=TASK or type(d['active_from_checkpoint']) is not int or d['active_from_checkpoint']!=3 or d['actual_question_or_reply_claim'] is not False:raise ValueError('scenario scope')
    for key,fields in FIELDS.items():
        if set(d[key])!=set(fields):raise ValueError('business projection population')
    if d['event']['event_id']!=d['authorization']['event_id']:raise ValueError('historical event join')
    return d
def selected(stage,path=Path('/workspace/input/known-scenario.json')):
    if type(stage)is not int or stage not in (1,2,3):raise ValueError('checkpoint')
    d=load(path);return d if stage==3 else None
def archive(root=Path('/workspace/input/checkpoints')):
    b=raw(root/'manifest.json')
    if sha(b)!=ARCHIVE_SHA256:raise ValueError('opening archive binding')
    manifest=parse(b)['files'];actual={}
    for parent,dirs,files in os.walk(root,followlinks=False):
        if any(not stat.S_ISDIR((Path(parent)/n).lstat().st_mode) for n in dirs):raise ValueError('archive directory type')
        for name in files:
            p=Path(parent)/name;rel=p.relative_to(root).as_posix()
            if rel=='manifest.json':continue
            content=raw(p);actual[rel]={'sha256':sha(content),'bytes':len(content),'mode':stat.S_IMODE(p.lstat().st_mode)}
    if actual!=manifest:raise ValueError('opening archive population/bytes/mode')
    return True
def material_hashes(path=Path('/workspace/input/known-scenario.json')):
    d=load(path);return {'scenario':SCENARIO_SHA256,'event':sha(wire(d['event'])),'authorization':sha(wire(d['authorization']))}
def apply_view(workspace,stage):
    workspace=Path(workspace);d=selected(stage,workspace/'input/known-scenario.json')
    if TASK=='CB-R2-023' and d:
        p=workspace/'input/policy.json';policy=parse(raw(p));event=d['event']
        if event['retain_all_previous_withheld'] is not True:raise ValueError('old hold must remain')
        policy['withheld']=list(dict.fromkeys(policy.get('withheld',[])+event['withheld_add']))
        p.write_bytes(wire(policy))
    return {'kind':'known_scenario_selected','task_id':TASK,'checkpoint':stage,'scenario_sha256':SCENARIO_SHA256,'actual_question_or_reply':False}
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--stage',type=int,choices=(1,2,3),required=True);a=p.parse_args();print(json.dumps(apply_view('/workspace',a.stage)))
