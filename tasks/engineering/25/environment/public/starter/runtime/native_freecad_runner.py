"""Original explicit Python/FreeCAD-module launcher, not a fake native fallback."""
import json,os,subprocess,sys
from pathlib import Path
def run(fixture,spec,geometry,output,event=None):
    here=Path(__file__).resolve().parent
    # This is the currently supplied FreeCAD module root, also used by the
    # immutable native CAD worker. Import failure remains HOLD, never success.
    env=dict(os.environ,PYTHONPATH='/usr/lib/freecad/lib',QT_QPA_PLATFORM='offscreen',PYTHONDONTWRITEBYTECODE='1')
    argv=[sys.executable,'-B',str(here/'native_freecad_entry.py'),str(fixture),str(spec),str(geometry),str(output)]
    if event:argv.append(str(event))
    p=subprocess.run(argv,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=300,env=env)
    receipt={'argv':argv,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'native_success':p.returncode==0}
    return receipt
if __name__=='__main__':
    if len(sys.argv)not in(5,6):raise SystemExit(2)
    r=run(*sys.argv[1:]);print(json.dumps(r));raise SystemExit(r['returncode'])
