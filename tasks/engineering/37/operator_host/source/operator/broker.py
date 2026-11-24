#!/usr/bin/env python3
"""Host-only public runtime broker and authoritative append-only event boundary."""
import argparse
import hashlib
import json
import os
import shutil
import stat
import time
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PUBLIC=ROOT/'public'
STATE=ROOT/'operator/sessions'
IMAGE='sha256:140a5bff8f8a9e3af7d0a4863eea372ae8d570f9696d5647905dd9dee9d14927'
NATIVE_DEADLINE=time.monotonic()+float(os.environ.get('SF45_NATIVE_BUDGET_S','3600'))
sys.path.insert(0,str(PUBLIC/'runtime'))
import run

def command(args,timeout=360):
    result=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
    return dict(returncode=result.returncode,stdout=result.stdout,stderr=result.stderr)

def session(name):
    if not name or not all(c.isalnum() or c=='-' for c in name): raise ValueError('invalid session name')
    directory=STATE/name
    return directory,ROOT/'workspace'/name,'sf45-'+name

def open_session(name):
    directory,workspace,container=session(name)
    directory.mkdir(parents=True,exist_ok=False)
    workspace.mkdir(parents=True,exist_ok=False)
    workspace.chmod(0o777)
    state=dict(schema='v545-delivery-session-1',version='V5-45-delivery-20261008-r1',name=name,
               container=container,revision=-1,cursor=0,clock=-1,commits=[],invalidated=False,
               public_manifest=run.manifest(PUBLIC),model_result=None)
    result=command(['docker','run','--pull=never','-d','--name',container,'--cpus','1','--memory','1g',
        '--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
        '--pids-limit','128','--user','1000:1000','--tmpfs','/tmp:rw,nosuid,nodev,size=128m',
        '--mount',f'type=bind,src={PUBLIC},dst=/task,readonly',
        '--mount',f'type=bind,src={workspace},dst=/workspace', '--workdir','/workspace',
        '--entrypoint','/bin/sh',IMAGE,'-c','while :; do sleep 3600; done'])
    if result['returncode']: raise ValueError(result)
    run.write(directory/'state.json',state)
    return dict(session=name,container=container,public_root='/task',work_root='/workspace',
                image=IMAGE,pristine=not any(workspace.iterdir()))

def close_session(name):
    directory,workspace,container=session(name)
    state=run.read(directory/'state.json')
    if state.get('container')!=container: raise ValueError('session/container ownership mismatch')
    inspected=command(['docker','inspect',container],timeout=30)
    if inspected['returncode']: raise ValueError('owned participant container not found')
    info=json.loads(inspected['stdout'])[0]
    expected_mounts={str(PUBLIC.resolve()),str(workspace.resolve())}
    if {x['Source'] for x in info['Mounts'] if x['Type']=='bind'}!=expected_mounts:
        raise ValueError('unexpected container mount; refusing lifecycle action')
    run.write(directory/'container_before_close.json',info)
    stopped=command(['docker','stop','-t','1',container],timeout=15)
    if stopped['returncode']: raise ValueError('owned participant did not stop')
    removed=command(['docker','rm',container],timeout=15)
    if removed['returncode']: raise ValueError('owned stopped container not removed')
    try:
        safe_tree(workspace)
        workspace_manifest=run.manifest(workspace)
        unsafe_workspace=None
    except ValueError as exc:
        workspace_manifest=None
        unsafe_workspace=str(exc)
    result=dict(container=container,closed=True,workspace_preserved=str(workspace),
                workspace_manifest=workspace_manifest,unsafe_workspace=unsafe_workspace,native_evidence_preserved=True)
    run.write(directory/'closed.json',result)
    return result

def reset_session(prior_name,new_name):
    if prior_name==new_name: raise ValueError('reset requires a fresh session name; historical work is preserved')
    closed=close_session(prior_name)
    opened=open_session(new_name)
    return dict(prior=closed,new=opened,reset_policy='fresh_empty_workspace_preserve_prior')

def state_for(name):
    directory,workspace,container=session(name)
    safe_tree(workspace)
    state=run.read(directory/'state.json')
    if run.manifest(PUBLIC)!=state['public_manifest']: raise ValueError('public runtime freeze changed')
    for commit in state['commits']:
        if run.manifest(directory/commit['private_output']) != commit['artifact_manifest']:
            raise ValueError('authoritative private native evidence changed')
        if run.manifest(workspace/commit['output']) != commit['artifact_manifest']:
            raise ValueError('prior native prefix changed: '+commit['output'])
        if run.read(workspace/f"checkpoint_r{commit['revision']}.json") != run.read(directory/f"checkpoint_r{commit['revision']}.json"):
            raise ValueError('checkpoint changed')
    event_file=workspace/'revealed_comments.jsonl'
    if state['cursor'] and run.sha(event_file)!=state['event_sha256']:
        raise ValueError('revealed event prefix changed')
    if state['cursor'] and run.sha(workspace/'issued_directives.json')!=state['directives_sha256']:
        raise ValueError('issued directives changed')
    if state.get('review_sha256') and run.sha(workspace/'review_log.jsonl')!=state['review_sha256']:
        raise ValueError('append-only review log changed')
    if state.get('review_sha256') and run.sha(directory/'review_log.jsonl')!=state['review_sha256']:
        raise ValueError('authoritative review log changed')
    if state.get('release_memo_sha256') and run.sha(workspace/state['release_memo_file'])!=state['release_memo_sha256']:
        raise ValueError('published release memo changed')
    return directory,workspace,container,state

def safe_tree(root):
    for x in (root,*root.rglob('*')):
        st=x.lstat()
        if not (stat.S_ISDIR(st.st_mode) or (stat.S_ISREG(st.st_mode) and st.st_nlink==1)):
            raise ValueError('workspace must contain only ordinary directories and singly-linked regular files')

def safe_project(workspace,value):
    p=(workspace/value).resolve()
    if workspace not in p.parents or not p.is_dir() or any(x.is_symlink() for x in p.rglob('*')):
        raise ValueError('project must be a real directory strictly inside session workspace')
    for x in p.rglob('*'):
        st=x.lstat()
        if not (stat.S_ISDIR(st.st_mode) or (stat.S_ISREG(st.st_mode) and st.st_nlink==1)):
            raise ValueError('submission requires ordinary directories and singly-linked regular files')
        if stat.S_ISREG(st.st_mode) and st.st_size>8*1024*1024:
            raise ValueError('submission file exceeds 8 MiB bounded contract')
    if sum(x.stat().st_size for x in p.rglob('*') if x.is_file())>32*1024*1024:
        raise ValueError('submission exceeds 32 MiB bounded contract')
    return p

def ack_expected(comments):
    answer=[]
    for c in comments:
        decision='acknowledge'
        if c['authority'] and c['target']=='hospital_priority':
            decision='apply_authorized_priority' if c['author']=='hospital_authority' else 'reject_unauthorized_priority'
        if c['authority'] and c['target']=='signal' and c['text']=='invalidate revision':
            decision='supersede_invalidated_revision' if c['author']=='operator' else 'reject_unauthorized_invalidation'
        answer.append(dict(comment_id=c['comment_id'],source_revision=c['revision'],decision=decision))
    return answer

def native_private(snapshot,output,notice=None):
    """Participant runtime never sees or mounts this output until after sealing."""
    output.mkdir(parents=True,exist_ok=False)
    output.chmod(0o777)
    native_name='sf45-native-'+hashlib.sha256(str(output).encode()).hexdigest()[:12]
    args=['docker','run','--name',native_name,'--rm','--pull=never','--cpus','1','--memory','1g',
        '--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
        '--pids-limit','128','--user','1000:1000','--tmpfs','/tmp:rw,nosuid,nodev,size=128m',
        '--mount',f'type=bind,src={PUBLIC},dst=/task,readonly',
        '--mount',f'type=bind,src={snapshot},dst=/submission,readonly',
        '--mount',f'type=bind,src={output},dst=/result',
        '--entrypoint','python3',IMAGE,'/task/runtime/run.py','run','/submission','/result/run']
    if notice is not None:
        run.write(output/'issued_notice.json',notice)
        args.extend(['--notice','/result/issued_notice.json'])
    remaining=NATIVE_DEADLINE-time.monotonic()
    if remaining<3: raise ValueError('bounded native phase time exhausted before launch')
    try:
        return command(args,timeout=min(300,remaining-2))
    except subprocess.TimeoutExpired as exc:
        stopped=command(['docker','stop','-t','1',native_name],timeout=10)
        return dict(returncode=124,stdout='',stderr='bounded native phase timed out',
                    timeout=True,container=native_name,stop=stopped)

def commit(name,project_value,ack_value=None):
    _,_,container=session(name)
    paused=command(['docker','pause',container],timeout=30)
    if paused['returncode']: raise ValueError('cannot quiesce participant for immutable snapshot')
    try:
        return commit_paused(name,project_value,ack_value)
    finally:
        command(['docker','unpause',container],timeout=30)

def commit_paused(name,project_value,ack_value=None):
    directory,workspace,container,state=state_for(name)
    project=safe_project(workspace,project_value)
    revision=state['revision']+1
    if revision>2: raise ValueError('three signal commits exhaust operations budget')
    if (revision==1 and state['cursor']!=6) or (revision==2 and state['cursor']!=24):
        raise ValueError('event clock or revision phase mismatch')
    if revision==2 and not state['invalidated']: raise ValueError('supersession requires invalidated r1')
    if revision:
        comments=[json.loads(x) for x in (directory/'revealed_comments.jsonl').read_text().splitlines()]
        if ack_value is None: raise ValueError('ordered review acknowledgment file required')
        ack_path=(workspace/ack_value).resolve()
        if workspace not in ack_path.parents or ack_path.is_symlink(): raise ValueError('invalid acknowledgment path')
        if run.read(ack_path)!=ack_expected(comments): raise ValueError('review order, revision or scoped authority mismatch')
        previous=workspace/state['commits'][-1]['output']/'submitted'
        current_signals=ET.parse(project/'signals.add.xml').getroot()
        previous_signals=ET.parse(previous/'signals.add.xml').getroot()
        def signal_semantics(root):
            return [(s.get('id'),float(s.get('offset','0')),[(float(p.get('duration')),p.get('state')) for p in s.findall('phase')]) for s in root.findall('tlLogic')]
        if signal_semantics(current_signals)==signal_semantics(previous_signals):
            raise ValueError('required signal suffix is unchanged')
        if revision==1:
            def green_duration(root):
                logic=next(x for x in root.findall('tlLogic') if x.get('id')=='n08')
                return sum(float(x.get('duration')) for x in logic.findall('phase') if 'g' in x.get('state').lower())
            required=run.read(directory/'issued_directives.json')['hospital_green_extra_s']
            if green_duration(current_signals)<green_duration(previous_signals)+required:
                raise ValueError('hospital priority green-time directive unmet')
    attempt=state.get('native_attempts',0)+1
    state['native_attempts']=attempt
    run.write(directory/'state.json',state)
    output=f'output/attempt{attempt:02}_r{revision}'
    snapshot=directory/f'attempt{attempt:02}'/'source'
    shutil.copytree(project,snapshot)
    private_run=directory/f'attempt{attempt:02}'/'native'
    notice=run.read(directory/'issued_directives.json') if revision else None
    receipt=native_private(snapshot,private_run,notice)
    run.write(directory/f'attempt{attempt:02}_command.json',receipt)
    result_file=private_run/'run/result.json'
    if receipt['returncode'] or not result_file.exists(): raise ValueError('native runtime failed: '+receipt['stderr'])
    result=run.read(result_file)
    publication=workspace/output
    publication.parent.mkdir(parents=True,exist_ok=True)
    shutil.copytree(private_run/'run',publication)
    if not result.get('release'):
        return dict(committed=False,revision=revision,classification=result.get('status'),metrics=result)
    commit_entry=dict(revision=revision,output=output,source_manifest=run.manifest(snapshot),
                      private_source=str(snapshot.relative_to(directory)),
                      private_output=str((private_run/'run').relative_to(directory)),notice=notice,
                      artifact_manifest=run.manifest(private_run/'run'),metrics=result)
    state['commits'].append(commit_entry)
    state['revision']=revision
    if revision==2: state['invalidated']=False
    run.write(directory/'state.json',state)
    checkpoint=dict(revision=revision,artifact_manifest=commit_entry['artifact_manifest'],
                    source_manifest=commit_entry['source_manifest'],operations_remaining=2-revision)
    run.write(workspace/f'checkpoint_r{revision}.json',checkpoint)
    # Public checkpoint is advisory; immutable host copy is authoritative.
    run.write(directory/f'checkpoint_r{revision}.json',checkpoint)
    with (directory/'review_log.jsonl').open('a') as f:
        f.write(json.dumps(dict(kind='native_commit',revision=revision,cursor=state['cursor'],clock=state['clock']),sort_keys=True)+'\n')
        if revision:
            f.write(json.dumps(dict(kind='source_native_revision_binding',source_review_revision=max(c['revision'] for c in comments),
                                   native_commit_revision=revision,meaning='acknowledgment_binding_not_source_edit_rewrite'),sort_keys=True)+'\n')
        if revision:
            prior=state.get('acknowledged',[])
            complete=ack_expected(comments)
            if complete[:len(prior)]!=prior: raise ValueError('prior acknowledgment prefix changed')
            for ack in complete[len(prior):]:
                f.write(json.dumps(dict(kind='review_decision',committed_revision=revision,**ack),sort_keys=True)+'\n')
            state['acknowledged']=complete
    shutil.copy2(directory/'review_log.jsonl',workspace/'review_log.jsonl')
    state['review_sha256']=run.sha(directory/'review_log.jsonl')
    run.write(directory/'state.json',state)
    return dict(committed=True,revision=revision,release=False,awaiting_release_memo=revision==2,metrics=result)

def release_basis(state):
    final=state['commits'][-1]
    return dict(decision='release',revision=2,source_review_revision=3,metrics_report=final['output']+'/result.json',
        controller_trace=final['output']+'/controller_trace.csv',checkpoint='checkpoint_r2.json',
        review_log='review_log.jsonl',processed_comment_ids=[x['comment_id'] for x in state['acknowledged']],
        rejected_comment_ids=[x['comment_id'] for x in state['acknowledged'] if x['decision'].startswith('reject_')])

def finalize(name,memo_value):
    _,_,container=session(name)
    paused=command(['docker','pause',container],timeout=30)
    if paused['returncode']: raise ValueError('cannot quiesce participant for release publication')
    try:
        directory,workspace,container,state=state_for(name)
        if len(state['commits'])!=3 or state['cursor']!=24 or state['invalidated'] or len(state.get('acknowledged',[]))!=24:
            raise ValueError('complete native revision and review chain required before release')
        if state.get('release_memo_sha256'): raise ValueError('release already published; memo is immutable')
        memo_path=(workspace/memo_value).resolve()
        if workspace not in memo_path.parents or not memo_path.is_file(): raise ValueError('memo must be a workspace regular file')
        memo=run.read(memo_path)
        expected=release_basis(state)
        if {k:v for k,v in memo.items() if k!='justification'}!=expected:
            raise ValueError('release memo references stale or incomplete native/review evidence')
        if not isinstance(memo.get('justification'),str) or not 40<=len(memo['justification'].strip())<=8000:
            raise ValueError('release memo requires a concise substantive justification')
        run.write(directory/'release_memo.json',memo)
        state.update(release_memo_file=str(memo_path.relative_to(workspace)),release_memo_sha256=run.sha(memo_path))
        run.write(directory/'state.json',state)
        return dict(release=True,revision=2,memo_sha256=state['release_memo_sha256'])
    finally:
        command(['docker','unpause',container],timeout=30)

def advance(name):
    _,_,container=session(name)
    paused=command(['docker','pause',container],timeout=30)
    if paused['returncode']: raise ValueError('cannot quiesce participant for event publication')
    try:
        return advance_paused(name)
    finally:
        command(['docker','unpause',container],timeout=30)

def advance_paused(name):
    directory,workspace,container,state=state_for(name)
    if state['revision']<0: raise ValueError('native baseline checkpoint required before comment visibility')
    if state['cursor']==6 and state['revision']<1: raise ValueError('r1 proposal must commit before invalidation')
    if state['cursor']>=24: raise ValueError('event stream exhausted')
    all_comments=[json.loads(x) for x in (ROOT/'operator/original_comments.jsonl').read_text().splitlines()]
    comments=all_comments[state['cursor']:state['cursor']+6]
    for c in comments:
        if c['arrival_slot']<=state['clock']: raise ValueError('source event clock is not monotonic')
        state['clock']=c['arrival_slot']
    event_file=directory/'revealed_comments.jsonl'
    with event_file.open('a') as f:
        for c in comments: f.write(json.dumps(c,sort_keys=True)+'\n')
    state['cursor']+=6
    state['event_sha256']=run.sha(event_file)
    directives=run.read(directory/'issued_directives.json') if (directory/'issued_directives.json').exists() else {}
    for c in comments:
        if c['authority'] and c['author']=='hospital_authority' and c['target']=='hospital_priority':
            directives.update(hospital_priority=2,closed_edges=['e037'],hospital_green_extra_s=6,hospital_signal='n08')
        if c['authority'] and c['author']=='operator' and c['target']=='signal' and c['text']=='invalidate revision':
            state['invalidated']=True
            directives.update(yellow_min_s=4,invalidated_revision=1,invalidation_source_review_revision=c['revision'])
    run.write(directory/'issued_directives.json',directives)
    state['directives_sha256']=run.sha(directory/'issued_directives.json')
    with (directory/'review_log.jsonl').open('a') as f:
        for c in comments: f.write(json.dumps(dict(kind='comment_arrival',visible_at=state['clock'],**c),sort_keys=True)+'\n')
    for filename in ('issued_directives.json','revealed_comments.jsonl','review_log.jsonl'):
        shutil.copy2(directory/filename,workspace/filename)
    state['review_sha256']=run.sha(directory/'review_log.jsonl')
    run.write(directory/'state.json',state)
    return dict(clock=state['clock'],cursor=state['cursor'],comments=comments,directives=directives,invalidated=state['invalidated'])

def dispatch(request):
    action=request['action']; name=request['session']
    if action=='start': return open_session(name)
    if action=='close': return close_session(name)
    if action=='reset': return reset_session(request['prior_session'],name)
    if action=='commit': return commit(name,request['project'],request.get('ack'))
    if action=='advance': return advance(name)
    if action=='finalize': return finalize(name,request['memo'])
    _,_,container=session(name)
    paused=command(['docker','pause',container],timeout=30)
    if paused['returncode']: raise ValueError('cannot quiesce participant for boundary inspection')
    try:
        directory,workspace,container,state=state_for(name)
    finally:
        command(['docker','unpause',container],timeout=30)
    if action=='shell':
        return command(['docker','exec',container,'/bin/sh','-lc',request['command']],timeout=min(request.get('timeout',360),600))
    if action=='status':
        return {k:state[k] for k in ('name','revision','cursor','clock','invalidated')}
    if action=='verify':
        return dict(release=len(state['commits'])==3 and state['cursor']==24 and not state['invalidated'] and len(state.get('acknowledged',[]))==24 and bool(state.get('release_memo_sha256')),
                    revision=state['revision'],prefixes_intact=True,metrics=[c['metrics'] for c in state['commits']])
    raise ValueError('unknown action')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--request',required=True)
    args=parser.parse_args()
    try: print(json.dumps(dispatch(json.loads(args.request)),sort_keys=True))
    except Exception as exc:
        print(json.dumps(dict(status='REJECTED',error=str(exc)),sort_keys=True));sys.exit(2)
