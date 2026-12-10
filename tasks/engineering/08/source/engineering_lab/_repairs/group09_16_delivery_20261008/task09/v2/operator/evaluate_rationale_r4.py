#!/usr/bin/env python3
"""Final-only rationale-format correction; original authority remains unchanged.

The mandatory trusted command template invokes the versioned minimal worker.
Neither participant nor native worker may mount this directory or --seal-dir.
"""
import argparse
import hashlib
import hmac
import importlib.util
import json
import os
import pathlib
import secrets
import shutil
import subprocess
import sys
sys.dont_write_bytecode=True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from resource_ledger import Ledger, binding_for
from rationale_decision import rationale_decision

CORRECTION_VERSION='delivery-20261008-r2-rationale-r4'
LEGACY_EVALUATOR_SHA256='ba55168dec5462575fd42cb1acdb6087d03a9ef798ec159749e4895789dc5d59'


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def dump(path,value): path.write_text(json.dumps(value,indent=2,sort_keys=True)+'\n')


def public_digest(root):
    files=[{'path':p.relative_to(root).as_posix(),'sha256':sha(p)} for p in sorted(root.rglob('*')) if p.is_file()]
    return hashlib.sha256(json.dumps({'files':files},sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()


def native_inventory(root):
    files=sorted(root.rglob('*'))
    if any(p.is_symlink() for p in files): raise ValueError('native artifact symlinks are not accepted')
    regular=[p for p in files if p.is_file()]
    if len(regular)>500 or sum(p.stat().st_size for p in regular)>50*1024*1024: raise ValueError('native artifact set exceeds checkpoint bounds')
    return {p.relative_to(root).as_posix():sha(p) for p in regular}


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--public',type=pathlib.Path,required=True); ap.add_argument('--submission',type=pathlib.Path,required=True)
    ap.add_argument('--output',type=pathlib.Path,required=True); ap.add_argument('--seal-dir',type=pathlib.Path,required=True); ap.add_argument('--phase',choices=['final'],default='final')
    ap.add_argument('--replay-command-json',type=pathlib.Path,required=True)
    args=ap.parse_args(); args.output.mkdir(parents=True,exist_ok=True)
    public=args.public.resolve(); submission=args.submission.resolve(); authority=args.seal_dir.resolve()
    result={'schema':'sf5-09-external-evaluation/v2','phase':args.phase,'goal':False,'issues':[],'stages':{}}
    module=public/'starter/tools/run_native.py'
    spec=importlib.util.spec_from_file_location('task09_native_replay',module); replay=importlib.util.module_from_spec(spec); spec.loader.exec_module(replay)
    inputs=replay.INPUTS
    runtime='sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8'
    def binding(key=None):
        digest=public_digest(public)
        if os.environ.get('T09_PUBLIC_DIGEST',digest)!=digest: raise ValueError('trusted runtime public digest differs from current bundle')
        if os.environ.get('T09_IMAGE_ID',runtime)!=runtime: raise ValueError('trusted runtime image differs from pinned image')
        return binding_for(public,os.environ['T09_SESSION_ID'],runtime,os.environ['T09_RUNTIME_CODE_DIGEST'])
    def run_replay(revision,stage,out,bulletin=None):
        out.mkdir(parents=True,exist_ok=True)
        replay.validate(revision/'workpiece.FCStd')
        values={'revision':str(revision),'stage':stage,'out':str(out),'bulletin':str(bulletin) if bulletin else ''}
        argv=[token.format(**values) for token in template]
        proc=subprocess.run(argv,capture_output=True,text=True,timeout=1500)
        (out/'worker.log').write_text(proc.stdout+'\n'+proc.stderr)
        if proc.returncode: raise ValueError('native worker failed: '+str(proc.returncode))
        native=json.loads((out/'result.json').read_text())
        if not native.get('passed'): return native
        goal=json.loads((out/'goal_check.json').read_text())
        native['private_geometry_goal']=goal
        if not goal.get('passed'):
            native['passed']=False; native['issues']+=goal.get('issues',['private geometry goal failed'])
        dump(out/'result.json',native)
        return native
    try:
        command=args.replay_command_json
        if command.is_symlink() or not command.is_file() or command.resolve().is_relative_to(submission):
            raise ValueError('trusted worker command template must be outside candidate submission')
        template=json.loads(command.read_text())
        here=pathlib.Path(__file__).resolve().parent
        expected=[sys.executable,str(here.parent/'runtime/native_worker.py'),'--public',str(public),
                  '--goal-script',str(here/'geometry_goal.py'),'--revision','{revision}',
                  '--out','{out}','--stage','{stage}','--bulletin','{bulletin}']
        if template!=expected: raise ValueError('worker argv template differs from the fixed minimal-worker contract')
        legacy_evaluator=here/'evaluate.py'
        if legacy_evaluator.is_symlink() or not legacy_evaluator.is_file() or sha(legacy_evaluator)!=LEGACY_EVALUATOR_SHA256:
            raise ValueError('frozen original evaluator changed; rationale correction cannot authenticate historical authority')
        resources=Ledger(authority,binding())
        for name in ('r0',) if args.phase=='checkpoint' else ('r0','r1'):
            revision=submission/name
            for filename in inputs:
                candidate=revision/filename
                if not candidate.is_file() or candidate.is_symlink() or not candidate.resolve().is_relative_to(submission):
                    raise ValueError(f'missing/unsafe {name}/{filename}')
        if args.phase=='final':
            sealed=json.loads((authority/'checkpoint.json').read_text())
            key=(authority/'seal.key').read_bytes(); unsigned=sealed['payload']
            expected=hmac.new(key,json.dumps(unsigned,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode(),hashlib.sha256).hexdigest()
            if not hmac.compare_digest(sealed['signature'],expected): raise ValueError('operator checkpoint seal is invalid')
            for name,value in binding(key).items():
                if unsigned.get(name)!=value: raise ValueError('checkpoint trusted runtime binding changed: '+name)
            if unsigned['evaluator_sha256']!=LEGACY_EVALUATOR_SHA256: raise ValueError('checkpoint evaluator differs from verified frozen original evaluator')
            if unsigned['geometry_goal_sha256']!=sha(pathlib.Path(__file__).parent/'geometry_goal.py'): raise ValueError('private native geometry evaluator changed after checkpoint')
            receipt=json.loads((submission/'bulletin_receipt.json').read_text())
            if receipt!=sealed: raise ValueError('submitted bulletin receipt differs from issued checkpoint')
            if (submission/'bulletin.json').read_bytes()!=(authority/'bulletin.json').read_bytes(): raise ValueError('submitted bulletin differs from issued event')
            if unsigned['r0_input_hashes']!={n:sha(submission/'r0'/n) for n in inputs}: raise ValueError('r0 changed after the independent checkpoint')
            if unsigned['r0_native_hashes']!=native_inventory(submission/'r0/native'): raise ValueError('r0 native evidence changed after checkpoint')
            for n in inputs:
                if sha(authority/'baseline'/n)!=unsigned['r0_input_hashes'][n]: raise ValueError('operator baseline snapshot is corrupted')
            if native_inventory(authority/'baseline/native')!=unsigned['r0_native_hashes']: raise ValueError('operator native evidence snapshot is corrupted')
            resource_check=resources.verify_submission(submission,'final',unsigned['resource_checkpoint_prefix'])
        else:
            resource_check=resources.verify_submission(submission,'checkpoint')
        result['resource_ledger']=resource_check
        r0=run_replay(submission/'r0','r0',args.output/'r0')
        result['stages']['r0']=r0
        if not r0.get('passed'): raise ValueError('r0 native replay failed: '+'; '.join(r0.get('issues',[])))
        checks=r0.get('submitted_artifact_check',{})
        if not all(checks.get(k) is True for k in ('present','video_frames_match','video_timestamps_match','mask_pixels_match','stock_meshes_match','raw_frames_match')):
            raise ValueError('r0 submitted native evidence does not match independent replay: '+str(checks))
        if args.phase=='checkpoint':
            authority.mkdir(parents=True,exist_ok=True)
            if not (authority/'seal.key').exists(): (authority/'seal.key').write_bytes(secrets.token_bytes(32))
            payload={'task':'SF5-09','version':'delivery-20261008-r2','r0_input_hashes':r0['input_hashes'],
                     'r0_native_hashes':native_inventory(submission/'r0/native'),
                     'resource_checkpoint_prefix':resource_check['prefix'],
                     'resource_checkpoint_usage':resource_check['usage'],
                     **binding((authority/'seal.key').read_bytes()),'evaluator_sha256':sha(pathlib.Path(__file__).resolve()),
                     'geometry_goal_sha256':sha(pathlib.Path(__file__).parent/'geometry_goal.py'),
                     'source_identity_version':'SF5-09@sha256:a9c7e5b9ca91c3139e55edca73e9bc4e15d750786d73ba76b5d139eb010b6fe1',
                     'public_code_hashes':{n:sha(public/'starter/tools'/n) for n in ('run_native.py','native_engine.py','strict_nc.py','inspection_video.py')},
                     'r0_native_result_sha256':sha(args.output/'r0/result.json')}
            if (authority/'checkpoint.json').exists():
                old=json.loads((authority/'checkpoint.json').read_text())
                if any(old['payload'].get(k)!=v for k,v in payload.items() if k!='r0_native_result_sha256'):
                    raise ValueError('checkpoint already exists for different r0 or trusted runtime; reset required')
                sealed=old
            else:
                signature=hmac.new((authority/'seal.key').read_bytes(),json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode(),hashlib.sha256).hexdigest()
                sealed={'payload':payload,'signature':signature}
                baseline=authority/'baseline'; baseline.mkdir()
                for n in inputs: shutil.copy2(submission/'r0'/n,baseline/n)
                shutil.copytree(submission/'r0/native',baseline/'native')
                dump(authority/'checkpoint.json',sealed)
            event={'bulletin_id':'PB-09-17','pocket_depth_mm':5.6,'tolerance_mm':0.1,'inspection_start_s':1.2,'inspection_end_s':2.35,
                   'note':'Retain B1, R1, clamps and the immutable r0 checkpoint; propagate the revised pocket and inspection interval.'}
            dump(authority/'bulletin.json',event)
            dump(args.output/'bulletin_receipt.json',sealed); dump(args.output/'bulletin.json',event)
            result['checkpoint_accepted']=True
            result['goal']=False
        else:
            r1=run_replay(submission/'r1','r1',args.output/'r1',authority/'bulletin.json'); result['stages']['r1']=r1
            if not r1.get('passed'): raise ValueError('r1 native replay failed: '+'; '.join(r1.get('issues',[])))
            for stage,replayed in (('r0',r0),('r1',r1)):
                checks=replayed.get('submitted_artifact_check',{})
                if not all(checks.get(k) is True for k in ('present','video_frames_match','video_timestamps_match','mask_pixels_match','stock_meshes_match','raw_frames_match')):
                    raise ValueError(stage+' submitted stock/masks/MP4 differs from independent native replay: '+str(checks))
            manifest=json.loads((submission/'revision_manifest.json').read_text())
            result['rationale_check']=rationale_decision(manifest.get('decision'))
            for key,maxv in (('stock_blanks_used',2),('path_runs_used',3),('export_attempts_used',2)):
                value=manifest.get(key)
                if type(value)!=int or value!=resource_check['usage'][key] or not 2<=value<=maxv:
                    raise ValueError('declared resource use differs from charged operator ledger: '+key)
            expected_sources={p.name:sha(p) for p in sorted((public/'starter/assets').iterdir()) if p.is_file()}
            if manifest.get('source_hashes')!=expected_sources: raise ValueError('source hash manifest differs from frozen inputs')
            expected_revisions={f'{stage}/{n}':sha(submission/stage/n) for stage in ('r0','r1') for n in inputs}
            if manifest.get('revision_hashes')!=expected_revisions: raise ValueError('revision hash manifest is incomplete/stale')
            if not isinstance(manifest.get('rerun_commands'),list) or len(manifest['rerun_commands'])<2: raise ValueError('rerun commands missing')
            if r0['input_hashes']['workpiece.FCStd']==r1['input_hashes']['workpiece.FCStd']: raise ValueError('editable CAD unchanged after bulletin')
            result['goal']=True
    except Exception as exc:
        result['issues'].append(str(exc)); result['goal']=False
    result['evaluator_sha256']=sha(pathlib.Path(__file__).resolve())
    result['correction_version']=CORRECTION_VERSION
    result['legacy_authority_evaluator_sha256']=LEGACY_EVALUATOR_SHA256
    result['corrected_evaluator_sha256']=result['evaluator_sha256']
    result['rationale_helper_sha256']=sha(pathlib.Path(__file__).parent/'rationale_decision.py')
    result['authority_rebound_or_resigned']=False
    result['correction_scope']='Final-only rationale representation validation; unchanged native, resource, source/revision hash and remaining manifest gates.'
    result['public_code_hashes']={n:sha(public/'starter/tools'/n) for n in ('run_native.py','native_engine.py','strict_nc.py','inspection_video.py')}
    dump(args.output/'evaluation.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='stages'},indent=2))
    return 0


if __name__=='__main__': sys.exit(main())
