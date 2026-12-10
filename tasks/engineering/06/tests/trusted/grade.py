"""Re-execute the immutable feeder utility over candidate DATA only."""
import csv,hashlib,importlib.util,json,os,pathlib,shutil,subprocess,sys,tempfile,zipfile
R=pathlib.Path(__file__).resolve().parent;P=pathlib.Path('/workspace/output');LOG=pathlib.Path('/logs/verifier')
class Invalid(Exception):pass
def need(v,s):
    if not v:raise Invalid(s)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(p):return json.loads(p.read_text(),parse_constant=lambda s:(_ for _ in ()).throw(Invalid('nonfinite JSON')))
def main():
    verify_trusted()
    # Probe an infrastructure prerequisite before reading any candidate claim.
    probe=subprocess.run(['/usr/local/bin/energyplus','--version'],capture_output=True,text=True,timeout=30)
    if probe.returncode or '22.1.0-ed759b17ee' not in probe.stdout:raise RuntimeError('exact EnergyPlus binary unavailable')
    with tempfile.TemporaryDirectory(prefix='feeder-runtime-smoke-') as temp:
        d=pathlib.Path(temp)
        probe=subprocess.run(['/usr/local/bin/energyplus','-w',str(R/'starter/assets/weather.epw'),'-d',str(d),str(R/'starter/assets/load.idf')],capture_output=True,text=True,timeout=180)
        end=d/'eplusout.end'
        if probe.returncode or not end.is_file() or 'Completed Successfully' not in end.read_text():raise RuntimeError('native EnergyPlus functional smoke failed: '+probe.stdout[-1000:]+probe.stderr[-1000:])
    need(P.is_dir(),'no engineering packet')
    allfiles=list(P.rglob('*'));need(len(allfiles)<3000,'excess output entries')
    for p in allfiles:
        need(not p.is_symlink(),'symlink output rejected')
        if p.is_file():need(p.stat().st_size<80_000_000,'oversized output artifact')
    m=js(P/'revision.json');need(m['schema']=='feeder-restoration-r3' and m['revision']=='r1' and m['decision'] in ['release','hold'],'revision contract')
    need(m['files']=={str(p.relative_to(P)):sha(p) for p in allfiles if p.is_file() and p.name!='revision.json'},'full artifact hash binding')
    need(len((P/'engineering_decision.md').read_text())>=300,'missing engineering rationale')
    spec=importlib.util.spec_from_file_location('trusted_feeder',R/'starter/tools/run_study.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
    correction_spec=importlib.util.spec_from_file_location('feeder_corrections',R/'run_study_r3.py');corrections=importlib.util.module_from_spec(correction_spec);correction_spec.loader.exec_module(corrections);corrections.configure(t)
    W=P/'work';state=W/'state'
    for snapshot in [state/'baseline_snapshot.json',*state.glob('restoration_snapshot*.json')]:
        for rel in js(snapshot)['files']:
            q=pathlib.PurePosixPath(rel);need(not q.is_absolute() and '..' not in q.parts,'unsafe snapshot path')
    t.verify_snapshot(W,state/'baseline_snapshot.json')
    restoration=list(state.glob('restoration_snapshot*.json'));need(len(restoration)==1,'one immutable restoration suffix required')
    t.verify_snapshot(W,restoration[0]);t.validate_ledger_state(state,restoration)
    BOOK={}
    for phase in ['baseline','restoration']:
        d=P/('submission_'+phase);need(d.is_dir(),'missing '+phase+' editable submission')
        # audit-r2: the public runner documents workbook.ods as an accepted alias of agent_workbook.ods.
        names={p.name for p in d.iterdir()};books=[n for n in ('agent_workbook.ods','workbook.ods') if n in names]
        need(len(books)==1 and names=={'feeder.xml','topology.svg','switch_state.csv',books[0]},'submission must contain only engineering data')
        BOOK[phase]=d/books[0]
        with zipfile.ZipFile(BOOK[phase]) as z:
            need(sum(i.file_size for i in z.infolist())<15_000_000 and all(i.file_size<10_000_000 for i in z.infolist()),'unsafe ODS archive')
        guard_spec=importlib.util.spec_from_file_location('feeder_numeric_guard_r4',R/'numeric_guard_r4.py');guard=importlib.util.module_from_spec(guard_spec);guard_spec.loader.exec_module(guard)
        guard.validate_xml(BOOK[phase])
        guard.validate_tables(t.read_workbook_contract(BOOK[phase]),phase)  # grader_fix_20261123: phase-aware pre-bulletin allowance
    with tempfile.TemporaryDirectory(prefix='feeder-independent-') as temp:
        tmp=pathlib.Path(temp);s=tmp/'starter';shutil.copytree(R/'starter',s);shutil.copyfile(R/'run_study_r3.py',tmp/'run_study_r3.py');w=tmp/'work'
        env=dict(os.environ,SF07_FROZEN_MANIFEST=str(R/'runtime/frozen_source_manifests/07.json'),ENERGYPLUS_BIN='/usr/local/bin/energyplus',PYTHONDONTWRITEBYTECODE='1')
        for phase in ['reset','baseline','restoration']:
            cmd=[sys.executable,'-I',str(tmp/'run_study_r3.py'),'--root',str(s),'--workspace',str(w),'--phase',phase]
            if phase!='reset':cmd+=['--submission',str(P/('submission_'+phase))]
            proc=subprocess.run(cmd,capture_output=True,text=True,timeout=400,env=env)
            (LOG/(phase+'.stdout')).write_text(proc.stdout);(LOG/(phase+'.stderr')).write_text(proc.stderr)
            if proc.returncode==125:raise RuntimeError('native feeder runtime held: '+proc.stderr[-500:])
            need(proc.returncode==0,'independent '+phase+' rejected: '+proc.stderr[-600:])
            if phase!='reset':
                book=t.read_workbook_contract(BOOK[phase])
                guard.validate_expected(book,js(w/'artifacts'/('reliability_'+phase+'.json')),t.read_csv(w/'artifacts'/('load_'+phase+'.csv')),t.read_csv(R/'starter/assets/params.csv'),phase)
        for f in ['reliability_baseline.json','reliability_restoration.json','load_baseline.csv','load_restoration.csv','reconciliation.csv','load_baseline.idf','load_restoration.idf']:
            need((W/'artifacts'/f).read_bytes()==(w/'artifacts'/f).read_bytes(),'derived engineering mismatch '+f)
        for phase in ['baseline','restoration']:
            a=W/'artifacts'/('energyplus_'+phase);b=w/'artifacts'/('energyplus_'+phase)
            for f in ['eplusout.end','eplusout.err','eplusout.eio','eplusout.eso']:
                need((a/f).is_file() and (a/f).stat().st_size>0,'missing candidate native '+phase+'/'+f)
            # Ignore volatile wall clock headers; compare numerical ESO observations.
            def observations(q):
                lines=q.read_text(errors='replace').splitlines();i=next(i for i,x in enumerate(lines) if x.strip()=='End of Data Dictionary');return [x.strip() for x in lines[i+1:] if x and x[0].isdigit()]
            need(observations(a/'eplusout.eso')==observations(b/'eplusout.eso'),'native ESO feedback mismatch '+phase)
        mb=js(W/'artifacts/manifest_baseline.json');mr=js(W/'artifacts/manifest_restoration.json')
        need(mb['energyplus']['variant_idf_sha256']!=mr['energyplus']['variant_idf_sha256'],'native load did not change with restoration')
        need(js(W/'artifacts/reliability_restoration.json')['telemetry_dropout_rows']>0,'dropout handling absent')
    return {'scored':True,'status':'MACHINE_CONTRACT_PASS','reward':1.0,'candidate_code_executed':False,'independent_native_phases':2,'physical_switching_authorized':False}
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
except (Invalid,KeyError,ValueError,TypeError,FileNotFoundError,zipfile.BadZipFile) as exc:result={'scored':True,'status':'MODEL_FAILURE','reward':0.0,'reason':str(exc)}
except Exception as exc:
    (LOG/'result.json').write_text(json.dumps({'scored':False,'status':'INFRASTRUCTURE_ERROR','reason':repr(exc)},indent=2)+'\n');raise
(LOG/'result.json').write_text(json.dumps(result,indent=2)+'\n');(LOG/'reward.txt').write_text(str(result['reward'])+'\n')
