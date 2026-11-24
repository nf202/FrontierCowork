"""Container-only instrumentation; preserve real Calc inputs/outputs/parameters/logs."""
import hashlib,json,shutil,subprocess,sys,time,os
from pathlib import Path
root=Path(os.environ.get('R50_CAPTURE_ROOT','/logs/verifier/native-recalc'));root.mkdir(parents=True,exist_ok=True)
out=root/('%04d'%(len(list(root.iterdir()))+1));out.mkdir()
args=sys.argv[1:];files={};returncode=None;error=None;started=time.monotonic()
original=Path(__file__).with_name('native_calc.original-hash-contract.py')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def capture(flag,name,required=False):
 if flag not in args:
  if required:raise ValueError('missing required native argument')
  return
 if args.count(flag)!=1:raise ValueError('duplicate native argument')
 path=Path(args[args.index(flag)+1])
 if not path.is_file() or path.is_symlink():
  if required:raise ValueError('native artifact missing/nonregular')
  return
 target=out/(name+path.suffix);shutil.copyfile(path,target)
 files[name]={'argument_path':str(path),'retained_file':target.name,'sha256':sha(target),'bytes':target.stat().st_size}
try:
 capture('--input','input',True);capture('--mutations','mutations','--mutations' in args)
 with (out/'stdout.log').open('wb') as stdout,(out/'stderr.log').open('wb') as stderr:
  result=subprocess.run([sys.executable,str(original),*args],stdout=stdout,stderr=stderr,timeout=210)
 returncode=result.returncode
except BaseException as exc:error=type(exc).__name__
finally:
 try:capture('--output','output')
 except BaseException as exc:error=error or type(exc).__name__
 record={'argv':args,'command':[sys.executable,str(original),*args],'returncode':returncode,'error':error,'seconds':time.monotonic()-started,'files':files,'wrapper_sha256':sha(Path(__file__)),'original_native_calc_sha256':sha(original)}
 (out/'invocation.json').write_text(json.dumps(record,indent=2)+'\n')
 for name,stream in [('stdout.log',sys.stdout.buffer),('stderr.log',sys.stderr.buffer)]:
  if (out/name).is_file():stream.write((out/name).read_bytes())
raise SystemExit(returncode if returncode is not None and error is None else 3)
