"""Harbor entry, including explicit infrastructure-null result handling."""
import pathlib,json,subprocess,sys
out=pathlib.Path('/logs/verifier');out.mkdir(parents=True,exist_ok=True)
for name in ('reward.txt','reward.json'):
    path=out/name
    if path.is_file() or path.is_symlink():path.unlink()
try:
    import numpy,PIL
    for cmd in [['blender','--version'],['scalarTransportFoam','-help'],['ffmpeg','-version']]:subprocess.run(cmd,check=True,capture_output=True,timeout=20)
    p=subprocess.run(['python3',str(pathlib.Path(__file__).resolve().parent/'revision_evaluator/evaluate.py'),'/workspace/submission',str(out)],capture_output=True,text=True,timeout=570)
    (out/'evaluator.log').write_text(p.stdout+p.stderr)
    if p.returncode or not (out/'result.json').is_file():raise RuntimeError('artifact evaluator did not complete: '+str(p.returncode))
    result=json.loads((out/'result.json').read_text());result['grading_revision']='empty_sequencer_r1';(out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
except Exception as e:
    result={'task':'replacement-display24-source30','run_status':'invalid','evaluation_status':'infrastructure_error','strict_pass':None,'scientific_outcome':None,'error':str(e),'grading_revision':'empty_sequencer_r1'};(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    for name in ('reward.txt','reward.json'):
        path=out/name
        if path.is_file() or path.is_symlink():path.unlink()
    (out/'infra_error.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));sys.exit(125)
