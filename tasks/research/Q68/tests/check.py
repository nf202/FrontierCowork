"""Private Q68 verifier; shared unprivileged replay function is inserted at build."""
from pathlib import Path
from collections import Counter
from xml.etree import ElementTree as ET
import argparse,csv,hashlib,json,os,resource,shutil,signal,subprocess,tempfile,zipfile
from expected import expected,mutate,compare,code_set

HERE=Path(__file__).resolve().parent
VERSIONS={'old_version':('/opt/shapely18/bin/python','1.8.5.post1'),'new_version':('/opt/shapely20/bin/python','2.0.6')}
REQUIRED=['pipeline.py','old_version/assignments.csv','new_version/assignments.csv','candidate_audit.csv','map.svg','report.docx','evidence.csv','migration.md','result.json','README.md','legacy_diagnostics.json','run_receipts.json']
EVIDENCE=['claim_id','claim','source_ref','locator','extracted_value','unit','time','fact_or_inference']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tree(p):
    if any(f.is_symlink() for f in p.rglob('*')):raise ValueError('symlinks not collectable')
    return {str(f.relative_to(p)):sha(f) for f in sorted(p.rglob('*')) if f.is_file()}
def csv_rows(p):
    with p.open(newline='') as f:return list(csv.DictReader(f))
def js(p):return json.loads(p.read_text())
def assignments(p):return js(p)['tables']['assignments']

def validate_common(out,wanted,need,prefix,root=False):
    rows=assignments(out/'result.json');errors=compare(rows,wanted);need(not errors,prefix+':result',errors[:12])
    if not root:
        errors=compare(csv_rows(out/'assignments.csv'),wanted);need(not errors,prefix+':csv',errors[:12])
    audit=csv_rows(out/'candidate_audit.csv');by_id={r['event_id']:r for r in audit}
    ok=len(by_id)==len(audit) and set(by_id)=={r['id'] for r in wanted}
    for r in wanted:
        a=by_id.get(r['id'],{})
        try:ok=ok and float(a['candidate_count'])==r['candidate_count'] and float(a['final_count'])==len(r['codes']) and code_set(a.get('codes'))==set(r['codes'])
        except (ValueError,KeyError,TypeError):ok=False
    need(ok,prefix+':candidate_audit')
    with zipfile.ZipFile(out/'report.docx') as z:
        need(z.testzip() is None,prefix+':docx_zip')
        rootdoc=ET.fromstring(z.read('word/document.xml'))
    ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    counts=None
    for table in rootdoc.findall('.//w:tbl',ns):
        rs=[[''.join(c.itertext()) for c in r.findall('w:tc',ns)] for r in table.findall('w:tr',ns)]
        if rs and {'label_status','count'}<=set(rs[0]):
            counts={r[rs[0].index('label_status')]:float(r[rs[0].index('count')]) for r in rs[1:]};break
    expected_counts=Counter(r['label_status'] for r in wanted)
    need(counts is not None and all(counts.get(k,0)==v for k,v in expected_counts.items()) and not any(v and k not in expected_counts for k,v in (counts or {}).items()),prefix+':docx_counts')
    svg=ET.parse(out/'map.svg').getroot();tags=[e.tag.rsplit('}',1)[-1] for e in svg.iter()]
    visible=subprocess.run(['/usr/bin/python3',str(HERE/'svg_visible.py'),str(out/'map.svg')],capture_output=True,text=True,timeout=45)
    need(visible.returncode==0,prefix+':editable_map',visible.stdout.strip())
    with (out/'evidence.csv').open(newline='') as f:
        reader=csv.DictReader(f);rows=list(reader);need(bool(rows) and set(EVIDENCE)<=set(reader.fieldnames or []),prefix+':evidence_structure')

def run_submission(submission,source,parent,label,python):
    work=parent/label;work.mkdir(mode=0o755)
    inp=work/'input';shutil.copytree(source,inp)
    code=work/'code';shutil.copytree(submission,code)
    out=work/'out';out.mkdir(mode=0o777);out.chmod(0o777)
    home=work/'home';home.mkdir(mode=0o777);home.chmod(0o777)
    probe=work/'probe.py';shutil.copy2(HERE/'probe.py',probe);probe.chmod(0o444)
    for base in [code,inp]:
        base.chmod(0o755)
        for p in base.rglob('*'):p.chmod(0o755 if p.is_dir() else 0o444)
    before=tree(inp)
    command=[python,str(probe),str(code/'pipeline.py'),'--input-dir',str(inp),'--output-dir',str(out),'--stage','migrate','--prior-dir',str(out)]
    env={'HOME':str(home),'PATH':'/usr/bin:/bin','TZ':'UTC','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1','OPENBLAS_NUM_THREADS':'1'}
    def restrict():
        os.setsid();os.setgroups([]);os.setgid(65534);os.setuid(65534)
        resource.setrlimit(resource.RLIMIT_CPU,(110,110));resource.setrlimit(resource.RLIMIT_FSIZE,(64*1024*1024,64*1024*1024))
    proc=subprocess.Popen(command,cwd=work,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,preexec_fn=restrict)
    timeout=False
    try:stdout,stderr=proc.communicate(timeout=150)
    except subprocess.TimeoutExpired:
        timeout=True;os.killpg(proc.pid,signal.SIGKILL);stdout,stderr=proc.communicate()
    traces=[]
    for line in stdout.splitlines():
        if line.startswith('Q68_SHAPELY_TRACE='):
            try:traces.append(json.loads(line.split('=',1)[1]))
            except ValueError:pass
    record={'uid':65534,'cmd':command,'exit_code':proc.returncode,'timed_out':timeout,'stdout':stdout[-14000:],'stderr':stderr[-2500:],
        'trace':traces[-1] if len(traces)==1 else {},'input_unchanged':tree(inp)==before,'input_hashes':before,'output_hashes':tree(out),'pipeline_sha256':sha(code/'pipeline.py')}
    return out,record


from receipt_checks import diagnostic_records,version_receipts

def evaluate(submission,inputs):
    checks=[];executions=[];infra=[]
    def need(ok,label,detail=None):checks.append({'id':label,'passed':bool(ok),'detail':detail})
    original=tree(submission);input_original=tree(inputs)
    missing=[name for name in REQUIRED if not (submission/name).is_file() or not (submission/name).stat().st_size]
    need(not missing,'required_outputs',missing)
    if missing:return checks,executions,infra
    wanted=expected(inputs)
    try:
        for label in VERSIONS:
            errors=compare(csv_rows(submission/label/'assignments.csv'),wanted);need(not errors,'submitted:'+label,errors[:12])
        validate_common(submission,wanted,need,'submitted',root=True)
        receipts=js(submission/'run_receipts.json');need(version_receipts(receipts),'submitted:version_receipts')
        diagnostic=diagnostic_records(js(submission/'legacy_diagnostics.json'))
    except (ValueError,TypeError,KeyError,OSError,zipfile.BadZipFile,ET.ParseError) as ex:
        need(False,'submitted:parseable',str(ex));return checks,executions,infra
    for label,(exe,version) in VERSIONS.items():
        probe=subprocess.run([exe,'-c','import shapely;print(shapely.__version__)'],capture_output=True,text=True,timeout=20)
        if probe.returncode or probe.stdout.strip()!=version:
            infra.append({'version':version,'reason':'pinned version unavailable','stderr':probe.stderr});continue
        old=subprocess.run([exe,str(inputs/'legacy.py')],capture_output=True,text=True,timeout=20)
        reported=diagnostic.get(label,{})
        need(reported.get('shapely_version')==version and reported.get('exit_code')==old.returncode,'legacy:'+label+':actual_outcome')
        if old.returncode:need('wkt' in reported.get('stderr',''),'legacy:'+label+':return_type_diagnosis')
        else:need(reported.get('stdout','').strip()==old.stdout.strip(),'legacy:'+label+':old_output')
    if infra:return checks,executions,infra
    with tempfile.TemporaryDirectory(prefix='q68-verifier-') as tmp:
        parent=Path(tmp);parent.chmod(0o755)
        for variant in ['primary','reordered','controls','wrapped_longitudes']:
            source=parent/('input_'+variant);shutil.copytree(inputs,source)
            if variant!='primary':mutate(source,variant)
            wanted=expected(source)
            for label,(exe,version) in VERSIONS.items():
                name=variant+'_'+label
                try:
                    out,record=run_submission(submission,source,parent,name,exe)
                    record.update(variant=variant,version=version);executions.append(record)
                    need(record['exit_code']==0 and not record['timed_out'],name+':execution',{'exit_code':record['exit_code'],'stderr':record['stderr']})
                    need(record['input_unchanged'],name+':input_unchanged')
                    trace=record['trace'];calls=trace.get('calls',{})
                    need(trace.get('shapely_version')==version,name+':actual_version')
                    need(any('strtree' in k and k.endswith('.query') and n for k,n in calls.items()),name+':index_query_observed')
                    need(any(k.endswith('.covers') and n for k,n in calls.items()),name+':covers_observed')
                    if record['exit_code']==0:validate_common(out,wanted,need,name)
                except (ValueError,TypeError,KeyError,OSError,zipfile.BadZipFile,ET.ParseError) as ex:need(False,name+':outputs_parseable',str(ex))
    need(tree(submission)==original,'submission_unchanged');need(tree(inputs)==input_original,'public_snapshot_unchanged')
    return checks,executions,infra

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--submission',type=Path,default=Path('/work/out'));ap.add_argument('--input-dir',type=Path,default=HERE/'public/input');ap.add_argument('--result',type=Path,default=Path('/logs/verifier/evaluation.json'));a=ap.parse_args()
    try:
        checks,executions,infra=evaluate(a.submission,a.input_dir)
        result={'task_id':'Q68','evaluator_version':'q68-r6','evaluation_status':'invalid' if infra else 'scored','technical_pass':None if infra else all(c['passed'] for c in checks),'strict_pass':None,'formal_acceptance':False,'human_rubric_status':'pending','partial_score':None if infra else sum(c['passed'] for c in checks)/len(checks),'checks':checks,'executions':executions,'infrastructure_errors':infra,'scope':'author technical calibration only; no independent solution or model difficulty claim'}
    except Exception as ex:result={'task_id':'Q68','evaluation_status':'invalid','technical_pass':None,'strict_pass':None,'error':type(ex).__name__+': '+str(ex)}
    a.result.parent.mkdir(parents=True,exist_ok=True);a.result.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n');(a.result.parent/'reward.json').write_text(json.dumps({'technical_diagnostic':float(result.get('technical_pass') is True)})+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ['checks','executions']},ensure_ascii=False))
if __name__=='__main__':main()
