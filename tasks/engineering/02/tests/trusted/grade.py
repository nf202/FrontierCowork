"""Fresh native replay with explicitly unprivileged candidate-controller runs."""
import csv,hashlib,importlib.util,json,os,pathlib,resource,shutil,signal,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent;P=pathlib.Path('/workspace/output');LOG=pathlib.Path('/logs/verifier')
class Invalid(Exception):pass
def need(v,s):
    if not v:raise Invalid(s)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(p):return json.loads(p.read_text(),parse_constant=lambda s:(_ for _ in ()).throw(Invalid('nonfinite JSON')))
def rows(p):
    with p.open(newline='') as f:return list(csv.DictReader(f))
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
REPLAY={}
def readonly_snapshot(src,dst):
    """audit-r2: copy the replay run directory (regular files only) for the sandbox; the trusted tree itself is never exposed."""
    for path in sorted(src.rglob('*')):
        rel=path.relative_to(src)
        if path.is_symlink() or any(part.startswith('.') for part in rel.parts) or path.suffix in ('.sqlite','.db'):continue
        target=dst/rel
        if path.is_dir():target.mkdir(parents=True,exist_ok=True)
        elif path.is_file() and path.stat().st_size<80_000_000:
            target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,target)
    for path in sorted(dst.rglob('*'),reverse=True):path.chmod(0o555 if path.is_dir() else 0o444)
def isolated_policy(cmd):
    """Only this child executes candidate Python. No trusted replay path is exposed.
    audit-r2: the public runner executes the submitted policy in place, so sibling policy modules and files of the
    same run directory are part of the public controller interface. The sandbox now receives a read-only snapshot of
    the replay run directory with the original relative layout (script name, policies/ package, observations) instead
    of a single renamed script and flattened observation copies. Traces must still match the native run exactly."""
    script=pathlib.Path(cmd[1]).resolve();options=dict(zip(cmd[2::2],cmd[3::2]));output=pathlib.Path(options.pop('--output'))
    root=REPLAY['root'].resolve();need(script.is_relative_to(root),'controller outside replay submission')
    with tempfile.TemporaryDirectory(prefix='policy-readonly-') as name:
        b=pathlib.Path(name);b.chmod(0o755);run=b/'run';run.mkdir();readonly_snapshot(root,run);p=run/script.relative_to(root)
        need(p.is_file(),'controller missing from replay snapshot')
        argv=[sys.executable,'-E','-s',str(p)]
        for idx,(key,value) in enumerate(options.items()):
            v=pathlib.Path(value).resolve()
            if v.is_relative_to(root) and (run/v.relative_to(root)).is_file():argv += [key,str(run/v.relative_to(root))]
            else:
                q=b/('observed-'+str(idx)+v.suffix);shutil.copyfile(v,q);q.chmod(0o444);argv += [key,str(q)]
        argv += ['--output','/proc/self/fd/1'];b.chmod(0o555)
        def demote():
            os.setgroups([]);os.setgid(65534);os.setuid(65534)
            resource.setrlimit(resource.RLIMIT_CPU,(10,10));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2))
            resource.setrlimit(resource.RLIMIT_FSIZE,(4*1024**2,4*1024**2));resource.setrlimit(resource.RLIMIT_NPROC,(16,16));resource.setrlimit(resource.RLIMIT_NOFILE,(64,64));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
        try:
            with tempfile.TemporaryFile() as stdout,tempfile.TemporaryFile() as stderr:
                # CLI programs reopen --output through /proc/self/fd/1. Give
                # only that anonymous capture inode to the sandbox UID, never
                # a trusted replay path or the verifier's reward files.
                os.fchown(stdout.fileno(),65534,65534)
                proc=subprocess.Popen(argv,cwd=run,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','HOME':'/nonexistent','PYTHONDONTWRITEBYTECODE':'1'},stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,start_new_session=True,preexec_fn=demote)
                try:proc.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid,signal.SIGKILL);proc.wait();raise Invalid('controller resource/time limit')
                finally:
                    try:os.killpg(proc.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                stdout.seek(0);data=stdout.read(4*1024**2+1);stderr.seek(0);err=stderr.read(1000).decode(errors='replace')
                need(proc.returncode==0 and len(data)<=4*1024**2,'isolated controller refused: '+err)
                output.write_bytes(data)
        finally:
            b.chmod(0o755)
            for path in [run,*run.rglob('*')]:
                if path.is_dir() and not path.is_symlink():path.chmod(0o755)
    return 0,'controller executed as UID65534 with readonly observations; captured stdout\n'
def main():
    verify_trusted()
    for cmd,signature in [(['energyplus','--version'],'22.1.0-ed759b17ee'),(['sumo','--version'],'1.15.0')]:
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=20)
        if p.returncode or signature not in p.stdout:raise RuntimeError('native engine prerequisite failed')
    with tempfile.TemporaryDirectory(prefix='depot-native-smoke-') as name:
        d=pathlib.Path(name);weather=d/'weather.epw'
        subprocess.run([sys.executable,str(R/'starter/tools/make_synthetic_epw.py'),'--output',str(weather)],capture_output=True,text=True,check=True,timeout=30)
        p=subprocess.run(['energyplus','-x','-r','-w',str(weather),'-d',str(d),str(R/'starter/assets/SFH.idf')],cwd=d,capture_output=True,text=True,timeout=180)
        if p.returncode or not (d/'eplusout.end').is_file() or 'Completed Successfully' not in (d/'eplusout.end').read_text():raise RuntimeError('native EnergyPlus functional smoke failed: '+p.stdout[-500:]+p.stderr[-500:])
    need(P.is_dir(),'no engineering package');files=list(P.rglob('*'));need(len(files)<2000,'excess artifacts')
    for p in files:
        need(not p.is_symlink(),'symlink output rejected')
        if p.is_file():need(p.stat().st_size<80_000_000,'oversized artifact')
    manifest=js(P/'package_manifest.json');need(manifest['schema']=='ev-depot-recovery-r3' and manifest['revision']=='r1' and manifest['decision'] in ['release','hold'],'package revision contract')
    need(manifest['files']=={str(p.relative_to(P)):sha(p) for p in files if p.is_file() and p.name!='package_manifest.json'},'full artifact hash binding')
    need(len((P/'engineering_decision.md').read_text())>=500,'engineering decision absent')
    native=P/'native'
    # audit-r2: the public runner may target /workspace/output itself; accept that identical runner layout.
    if not native.is_dir() and (P/'revision.json').is_file() and (P/'submission').is_dir():native=P
    T=pathlib.Path('/public/starter/tools');sys.path.insert(0,str(T))
    protected={'sumo/'+n:n for n in ['nodes.nod.xml','edges.edg.xml','demand.rou.xml','detectors.add.xml','signals.add.xml','load_schedule.csv','policy_contract.yaml','reservation_events.jsonl','reservation_schema.yaml']}
    protected.update({'thermal/'+n:n for n in ['SFH.idf','arrivals.csv','tariff.csv']})
    for name,source in protected.items():need((native/'submission'/name).read_bytes()==(R/'starter/assets'/source).read_bytes(),'source observation/protection contract changed '+name)
    base=load('run_baseline',T/'run_baseline.py');original_run=base.run
    numeric=load('depot_numeric_guard_r4',R/'numeric_guard_r4.py');numeric.install(base)
    for folder in ['', 'suffix/']:
        for name in ['controller_hvac_only.csv','controller_hvac_plus_charging.csv']:
            numeric.controller(native/folder/name)
    def secure_run(cmd):
        if len(cmd)>1 and pathlib.Path(cmd[1]).parent.name=='policies':return isolated_policy(cmd)
        return original_run(cmd)
    base.run=secure_run
    suffix=load('run_suffix',T/'run_suffix.py');release=load('release_bulletin',T/'release_bulletin.py')
    correction=load('suffix_r3_corrections',R/'run_suffix_r3.py');correction.configure(suffix)
    os.environ['SF02_FROZEN_MANIFEST']=str(R/'runtime/frozen_source_manifests/02.json')
    # This reads hashes/logs/SQLite only. It never executes candidate policy code.
    for receipt_file in ['baseline_receipt.json','suffix_receipt.json']:
        receipt=js(native/receipt_file)
        for key in ['input_sha256','output_sha256']:
            for rel in receipt[key]:
                q=pathlib.PurePosixPath(rel);need(not q.is_absolute() and '..' not in q.parts,'unsafe receipt path')
    try:suffix.verify_baseline(native)
    except SystemExit as error:raise Invalid('baseline provenance rejected: '+str(error))
    sr=js(native/'suffix_receipt.json');need(sr.get('native') is True and sr.get('versions',{}).get('sumo_exit_code')==0 and sr.get('versions',{}).get('energyplus_exit_code')==0,'missing suffix native receipt')
    for rel,h in sr['output_sha256'].items():
        q=pathlib.PurePosixPath(rel);need(not q.is_absolute() and '..' not in q.parts,'unsafe suffix receipt path');need(sha(native/rel)==h,'suffix artifact changed '+rel)
    with tempfile.TemporaryDirectory(prefix='depot-trusted-') as name:
        root=pathlib.Path(name);root.chmod(0o700);W=root/'native';W.mkdir();REPLAY['root']=W;shutil.copytree(native/'submission',W/'submission');shutil.copyfile(native/'revision.json',W/'revision.json')
        for script in (W/'submission/policies').glob('*.py'):need(script.stat().st_size<=200_000,'oversized controller')
        for module,argv in [(base,['--output',str(W)]),(release,['--receipt',str(W/'baseline_receipt.json'),'--output',str(W/'late_bulletin.json')]),(suffix,['--output',str(W),'--bulletin',str(W/'late_bulletin.json')])]:
            sys.argv=[str(module.__file__),*argv]
            try:rc=module.main()
            except SystemExit as e:raise Invalid('independent native study rejected: '+str(e))
            need(rc in [0,None],'native study failed')
        for folder in ['', 'suffix/']:
            for name in ['arrivals.reconciled.csv','thermal_feedback.csv','controller_hvac_only.csv','controller_hvac_plus_charging.csv']:
                need((native/folder/name).read_bytes()==(W/folder/name).read_bytes(),'causal controller/reservation/native feedback mismatch '+folder+name)
            def observed(q):
                data=[json.loads(x) for x in q.read_text().splitlines() if x.strip()]
                for row in data:
                    row['observed_source']=pathlib.Path(row['observed_source']).name;row['schema_source']=pathlib.Path(row['schema_source']).name
                return data
            need(observed(native/folder/'reservation_snapshots.jsonl')==observed(W/folder/'reservation_snapshots.jsonl'),'causal reservation state mismatch '+folder)
            expected=base.traffic_metrics(W/folder/'sumo/tripinfo.xml',W/folder/'sumo/summary.xml');actual=base.traffic_metrics(native/folder/'sumo/tripinfo.xml',native/folder/'sumo/summary.xml')
            need(expected['trip_count']==actual['trip_count'] and abs(expected['mean_duration_s']-actual['mean_duration_s'])<1e-9,'traffic replay mismatch '+folder)
            base.energyplus_error_summary(native/folder/'energyplus');actualep=base.parse_energyplus_eso(native/folder/'energyplus/eplusout.eso');expectedep=base.parse_energyplus_eso(W/folder/'energyplus/eplusout.eso')
            need(actualep==expectedep,'EnergyPlus actual observations mismatch '+folder)
        need(js(native/'late_bulletin.json')['effective_epoch']==4500,'incorrect event boundary')
        need(js(native/'suffix/checkpoint_feedback_receipt.json')==js(W/'suffix/checkpoint_feedback_receipt.json'),'checkpoint/native hybrid feedback provenance mismatch')
        a=rows(native/'controller_hvac_only.csv');b=rows(native/'controller_hvac_plus_charging.csv');need(any((x['hvac_kw'],x['charger_kw'])!=(y['hvac_kw'],y['charger_kw']) for x,y in zip(a,b)),'two policies are duplicates')
    return {'scored':True,'status':'NATIVE_DEPOT_CONTRACT_PASS','reward':1.0,'candidate_controller_uid':65534,'candidate_controller_isolated':True,'native_replays':['baseline','independent-bulletin-replay','suffix'],'historical_score_inherited':False}
def verify_trusted():
    root=pathlib.Path(__file__).resolve().parent
    try:
        frozen=json.loads((root/'frozen_inputs.json').read_text())
        for rel,digest in frozen.items():
            q=pathlib.PurePosixPath(rel)
            if q.is_absolute() or '..' in q.parts:raise ValueError('unsafe frozen fixture path')
            for base in [root,pathlib.Path('/public')]:
                p=base/rel
                if not p.is_file() or p.is_symlink() or sha(p)!=digest:raise ValueError('missing/mismatched trusted fixture '+str(p))
    except Exception as error:raise RuntimeError('trusted runtime source closure invalid: '+str(error)) from error
LOG.mkdir(parents=True,exist_ok=True)
try:result=main()
except (Invalid,KeyError,ValueError,TypeError,FileNotFoundError) as exc:result={'scored':True,'status':'MODEL_FAILURE','reward':0.0,'reason':str(exc)}
except Exception as exc:
    (LOG/'result.json').write_text(json.dumps({'scored':False,'status':'INFRASTRUCTURE_ERROR','reason':repr(exc)},indent=2)+'\n');raise
(LOG/'result.json').write_text(json.dumps(result,indent=2)+'\n');(LOG/'reward.txt').write_text(str(result['reward'])+'\n')
