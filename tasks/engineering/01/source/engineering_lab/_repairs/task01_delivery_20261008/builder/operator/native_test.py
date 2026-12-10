#!/usr/bin/env python3
"""Private author witness: actual complete native task, not contestant scaffolding."""
import argparse, json, shutil, subprocess, sys
from pathlib import Path
import engine

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--session-root',required=True,type=Path); ap.add_argument('--public-root',required=True,type=Path); args=ap.parse_args()
    session=args.session_root.resolve(); public=args.public_root.resolve()
    engine.init(session,public)
    evidence=session/'private/qualification'; evidence.mkdir()
    baseline=engine.evaluate(session); engine.write(evidence/'baseline.json',baseline)
    if baseline['goal']: raise RuntimeError('baseline unexpectedly solved')
    subprocess.run([sys.executable,'-B',str(engine.HERE/'make_witness.py'),'--session-root',str(session),'--phase','pnr'],check=True)
    pnr=engine.run_stage(session,'pnr')
    if pnr['exit_code']!=0: raise RuntimeError('PNR witness failed: '+str(pnr))
    engine.bulletin(session)
    subprocess.run([sys.executable,'-B',str(engine.HERE/'make_witness.py'),'--session-root',str(session),'--phase','suffix'],check=True)
    if shutil.disk_usage(session).free<4_000_000_000: raise RuntimeError('disk below task01 4GB floor')
    name='sf5-t01-author-'+session.name.replace('_','-')[-32:]
    argv=['docker','run','--name',name,'--rm','--pull=never','--network=none','--cpus=1','--memory=1g','--memory-swap=1g','--pids-limit=256','--cap-drop=ALL','--security-opt=no-new-privileges','--entrypoint=/bin/bash','-v',str(session/'workspace/output/submission/cad')+':/out','-v',str(engine.HERE/'author_cad.py')+':/author_cad.py:ro','-e','SF5_AUTHOR_CAD_OUT=/out','-e','QT_QPA_PLATFORM=offscreen',engine.NATIVE,'-lc','freecadcmd /author_cad.py']
    try:
        with (evidence/'author_cad.log').open('wb') as log: completed=subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT,timeout=180)
        if completed.returncode: raise RuntimeError('CAD authoring failed')
    finally: subprocess.run(['docker','rm','-f',name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30)
    for stage in ['spice','cad']:
        result=engine.run_stage(session,stage)
        if result['exit_code']!=0: raise RuntimeError(stage+' witness failed: '+str(result))
    result=engine.release(session); engine.write(evidence/'positive_witness.json',result)
    if not result['goal']: raise RuntimeError('positive witness not feasible')
    artifacts=[{'path':str(p),'sha256':engine.sha(p)} for p in sorted((session/'private/runs').rglob('*')) if p.is_file()]
    artifacts += [{'path':str(evidence/'baseline.json'),'sha256':engine.sha(evidence/'baseline.json')},{'path':str(evidence/'positive_witness.json'),'sha256':engine.sha(evidence/'positive_witness.json')}]
    raw_command=list(sys.orig_argv); command=list(raw_command)
    command[command.index(sys.argv[0])]=str(Path(__file__).resolve())
    report={'schema':'sf5-01-native-full-task/v1','scope':'full_task','executed':True,'exit_code':0,'argv':command,'raw_argv':raw_command,'resolved_argv':command,'cwd':str(Path.cwd()),'observed_interpreter':sys.executable,'native_tools':['OpenROAD','Yosys','KLayout','ngspice','FreeCADCmd'],'runtime_images':[engine.ORFS,engine.NATIVE],'artifacts':artifacts,'baseline_goal':False,'witness_goal':True,'production_code':engine.code_inventory()}
    engine.write(evidence/'native_full_task.json',report)
    print(json.dumps({'goal':True,'native_full_task':str(evidence/'native_full_task.json')},sort_keys=True))

if __name__=='__main__': main()
