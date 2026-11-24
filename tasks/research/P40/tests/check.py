from display_rounding import compare_display
"""Private cross-app hydrology verifier. Arithmetic, native state, policy and gaps."""
from pathlib import Path
from xml.etree import ElementTree as ET
import threading
from launch_probe import OfficeObserver
from pdf_rows import check_groups
from evidence import check_evidence
from representation import UnsupportedRepresentation
from svg_reader import editable_svg
import argparse,csv,hashlib,json,os,re,shutil,signal,sqlite3,subprocess,tempfile,time
from expected import expected,compare,mutate,SITES
HERE=Path(__file__).resolve().parent
REQUIRED=['analysis.ods','report.docx','report.pdf','seasonality.svg','pipeline.py','refresh.py','evidence.csv','lineage.json','bindings.json','result.json','README.md']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(p):return json.loads(p.read_text())
def tree(p):
    if any(f.is_symlink() for f in p.rglob('*')):raise ValueError('symlinks not collected')
    return {str(f.relative_to(p)):sha(f) for f in sorted(p.rglob('*')) if f.is_file() and '__pycache__' not in f.parts}
def permissions(base,writable=False):
    base.chmod(0o777 if writable else 0o755)
    for p in base.rglob('*'):p.chmod(0o777 if p.is_dir() and writable else 0o755 if p.is_dir() else 0o666 if writable else 0o444)
class InfrastructureFailure(RuntimeError):pass
class InfrastructureTimeout(InfrastructureFailure):pass
# grader_fix_20261123: programming faults inside the checker (not data defects of the submission) are an
# infrastructure outcome (evaluation_status=invalid, no numeric reward), never a business 0.
GRADER_FAULTS=(TypeError,AttributeError,NameError,UnboundLocalError,RecursionError)
def header_aliases(report_headers):
    # Brief: bindings.report_headers maps canonical field -> actual header. A per-table nesting
    # ({"annual": {...}, "monthly": {...}}) is an unambiguous equivalent; flat entries win on conflicts.
    out={}
    for k,v in (report_headers or {}).items():
        if isinstance(v,str):out[v]=k
    for k,v in (report_headers or {}).items():
        if isinstance(v,dict):
            for k2,v2 in v.items():
                if isinstance(v2,str):out.setdefault(v2,k2)
    return out
def water_year_key(value):
    # Report tables may show the water year as "WY2021" / "水文年2021" / "2021年"; the key is the year.
    text=re.sub(r'^\s*(?:wy|水文年)\s*','',str(value).strip(),flags=re.I)
    return int(float(re.sub(r'\s*年\s*$','',text)))

def run(command,cwd,home,seconds=600):
    env={'TMPDIR':str(home),'HOME':str(home),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONDONTWRITEBYTECODE':'1'}
    def restrict():
        os.setsid();os.setgroups([]);os.setgid(65534);os.setuid(65534)
    start=time.monotonic();p=subprocess.Popen(command,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,preexec_fn=restrict);timeout=False
    observer=OfficeObserver(p.pid);stop=threading.Event()
    def observe():
        import ctypes
        libc=ctypes.CDLL(None)
        libc.setfsgid(65534);libc.setfsuid(65534)
        while not stop.is_set():observer.sample();stop.wait(.005)
        observer.sample()
    monitor=threading.Thread(target=observe);monitor.start()
    try:stdout,stderr=p.communicate(timeout=seconds)
    except subprocess.TimeoutExpired:
        timeout=True;os.killpg(p.pid,signal.SIGKILL);stdout,stderr=p.communicate()
    finally:
        stop.set();monitor.join()
        try:os.killpg(p.pid,signal.SIGKILL)
        except ProcessLookupError:pass
    record={'command':command,'exit_code':p.returncode,'timed_out':timeout,'elapsed_seconds':round(time.monotonic()-start,6),'stdout':stdout[-3000:],'stderr':stderr[-3000:],'external_launcher_trace':observer.result(),'uid':65534}
    if timeout:
        (home/('infrastructure_timeout_'+str(p.pid)+'.json')).write_text(json.dumps(record,indent=2))
        raise InfrastructureTimeout('Verifier watchdog expired; infrastructure invalid, not a business/performance failure')
    if observer.errors:raise InfrastructureFailure('Trusted process observation unavailable: '+str(observer.errors))
    return record

def native(out,work,home,executions,label,include=None):
    p=work/'office_probe.py';shutil.copy2(HERE/'office_probe.py',p);p.chmod(0o444);dest=work/(label+'_native.json');dest.touch();dest.chmod(0o666)
    cmd=['/usr/bin/python3',str(p),'--out',str(out),'--result',str(dest)]
    if include is not None:cmd+=['--include',str(include)]
    r=run(cmd,work,home);r.update(kind='trusted_native_probe',label=label);executions.append(r)
    if r['exit_code'] or r['timed_out']:raise ValueError('native probe failed: '+r['stderr'])
    result=js(dest);dest.chmod(0o600);return result
def matrix(rows):return [dict(zip(rows[0],r)) for r in rows[1:] if any(x!='' for x in r)] if rows else []
def normalize(rows,binding,table):
    aliases=binding.get('field_aliases',{}).get(table,{})
    inverse={v:k for k,v in aliases.items()}
    units=binding.get('units',{}).get(table,{})
    factors={'m3/s':1/0.028316846592,'m³/s':1/0.028316846592,'m3':1/0.028316846592,'m³':1/0.028316846592}
    result=[]
    for row in rows:
        row={inverse.get(k,k):v for k,v in row.items()}
        for k,unit in units.items():
            if row.get(k) not in [None,''] and unit in factors:row[k]=float(row[k])*factors[unit]
        result.append(row)
    return result

def report_expected(wanted,binding):
    units=binding.get('units',{}).get('report',{})
    result=[]
    for row in wanted:
        r=dict(row)
        for k,unit in units.items():
            if r.get(k) is not None and unit in ['m3/s','m³/s','m3','m³']:r[k]*=0.028316846592
        result.append(r)
    return result

def validate(out,inp,wanted,include,need,label,work,home,executions):
    binding=js(out/'bindings.json')
    result=js(out/'result.json');need(float(result['policy']['include_estimated'])==include,label+':policy')
    for name,rows in wanted.items():need(not (err:=compare(result['tables'][name],rows,name)),label+':json:'+name,err[:5])
    n=native(out,work,home,executions,label);need(n['include_estimated']==include,label+':native_policy');need(n['calc_service'] and n['writer_service'],label+':actual_native_services')
    for name in ['monthly','annual']:
        for key in ['values','recalculated']:need(not (err:=compare(normalize(matrix(n['tables'][name][key]),binding,name),wanted[name],name)),label+':calc:'+name+':'+key,err[:5])
    a=n['tables']['annual'];headers=[{v:k for k,v in binding.get('field_aliases',{}).get('annual',{}).items()}.get(h,h) for h in a['values'][0]];formulas=a['formulas'];cols=[headers.index(k) for k in ['day_weighted_mean_cfs','equal_month_mean_cfs']]
    need(a['pivot_count']>0 or all(str(row[c]).startswith('=') for row in formulas[1:] for c in cols),label+':native_means_formulas_or_pivot')
    mi=n['tables']['monthly']['sheet_index'];need(any(r['sheet']==mi and r['end_row']>r['start_row'] for c in n['charts'] for r in c['ranges']),label+':live_monthly_chart')
    aliases=header_aliases(n['report_headers']);joined={};groups=[];conflicts=[]
    for table in n['writer_tables']:
        if not table:continue
        table=[list(table[0])]+[list(r) for r in table[1:]];table[0]=[aliases.get(h,h) for h in table[0]]
        if not {'site','water_year'}<=set(table[0]):continue
        rows=matrix(table);groups.append((table[0],rows))
        # grader_fix_20261123: a month-level table (with a month column) is not an annual table; it does not
        # take part in the annual field join/conflict check (monthly data are checked via the workbook/JSON).
        if 'month' in table[0]:continue
        for row in rows:
            key=(str(row['site']),water_year_key(row['water_year']));target=joined.setdefault(key,{})
            for k,v in row.items():
                if k in target and target[k]!=v:conflicts.append(k)
                target[k]=v
    need(not conflicts and not (err:=compare_display(list(joined.values()),report_expected(wanted['annual'],binding))),label+':writer_annual_tables',conflicts or (err[:5] if not conflicts else []))
    for good,key in check_groups(n['pdf_words'],groups,report_expected(wanted['annual'],binding)):
        need(good,label+':pdf_row:'+key)
    need(bool(groups) and 0<n['pdf_pages'],label+':pdf_tables_and_length')
    need(('include_estimated='+str(include)) in n['writer_text'] and ('include_estimated='+str(include)) in n['pdf_text'],label+':report_policy_current')
    try:need(editable_svg(out/'seasonality.svg'),label+':editable_seasonality')
    except UnsupportedRepresentation as ex:need(None,label+':editable_seasonality',str(ex))
    if n.get('svg_render_pending'):need(None,label+':svg_render',n['svg_render_pending'])
    evidence=list(csv.DictReader((out/'evidence.csv').open()))
    errors=check_evidence(evidence,inp,SITES)
    need(False if errors else None if errors.pending else True,label+':evidence_locators',{'errors':list(errors),'pending_semantic_review':errors.pending})
    lineage=js(out/'lineage.json');need(lineage.get('workbook_sha256')==sha(out/'analysis.ods'),label+':lineage_current_files');need(lineage.get('input_sha256')=={'F26/discharge_2020_2023.json':sha(inp/'F26/discharge_2020_2023.json')},label+':source_hash')

def evaluate(submission,inputs):
    checks=[];executions=[]
    def need(ok,label,detail=None):checks.append({'id':label,'passed':None if ok is None else bool(ok),'detail':detail})
    missing=[name for name in REQUIRED if not (submission/name).is_file()];need(not missing,'required_outputs',missing)
    if missing:return checks,executions
    original=tree(submission);public=tree(inputs)
    with __import__('contextlib').nullcontext(str(ARTIFACTS)) as tmp:
        root=Path(tmp);root.mkdir(parents=True,exist_ok=True);root.chmod(0o755);home=root/'home';home.mkdir(mode=0o777);home.chmod(0o777)
        work=root/'submitted';work.mkdir(mode=0o755);out=work/'out';shutil.copytree(submission,out);permissions(out,True)
        try:validate(out,inputs,expected(inputs),0,need,'submitted',work,home,executions)
        except InfrastructureFailure:raise
        except Exception as ex:
            if isinstance(ex,GRADER_FAULTS):raise InfrastructureFailure('grader exception during submitted parse: '+type(ex).__name__+': '+str(ex)) from ex
            need(False,'submitted:parse',str(ex))
        if SUBMITTED_ONLY:return checks,executions
        work.chmod(0o700)
        work=root/'replay';work.mkdir(mode=0o755);source=work/'input';shutil.copytree(inputs,source);permissions(source);code=work/'code';shutil.copytree(submission,code);permissions(code);out=work/'out';out.mkdir(mode=0o777);out.chmod(0o777)
        # Submitted programs run directly; parent observes every descendant.
        for label,include,change in [('primary',0,None),('include_estimated',1,None),('missing_week',1,'missing_week'),('edge_controls',0,'edge_controls'),('edge_include',1,None),('empty_year',1,'empty_year'),('repeat',1,None)]:
            try:
                if label!='primary':native(out,work,home,executions,'edit_'+label,include)
                if change:executions.append(mutate(source,change));permissions(source)
                before=tree(source);entry=code/'pipeline.py' if label=='primary' else out/'refresh.py' if (out/'refresh.py').is_file() else code/'refresh.py';cmd=['/usr/bin/python3',str(entry),'--input-dir',str(source),'--output-dir',str(out)]
                if label!='primary':cmd+=['--refresh']
                r=run(cmd,work,home);r.update(kind='submission_execution',label=label,input_hashes=before);executions.append(r);need(r['exit_code']==0 and not r['timed_out'],label+':execution',r['stderr']);need(tree(source)==before,label+':readonly_input');trace=r['external_launcher_trace'];need(bool(trace.get('office_commands')),label+':actual_office_execution')
                if r['exit_code']:break
                validate(out,source,expected(source,include),include,need,label,work,home,executions)
                snapshot=root/('snapshot_'+label);shutil.copytree(out,snapshot);permissions(snapshot)
                shutil.copytree(source,root/('input_'+label));
                if change:(root/('mutation_'+label+'.json')).write_text(json.dumps(executions[-2] if False else {'kind':'constructed_control','change':change,'csv_unchanged':True}))
            except InfrastructureFailure:raise
            except Exception as ex:
                if isinstance(ex,GRADER_FAULTS):raise InfrastructureFailure('grader exception during '+label+' parse: '+type(ex).__name__+': '+str(ex)) from ex
                need(False,label+':parse',str(ex));break
    need(tree(submission)==original,'original_submission_unchanged');need(tree(inputs)==public,'public_unchanged');return checks,executions
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--submitted-only',action='store_true');ap.add_argument('--submission',type=Path,default=Path('/work/out'));ap.add_argument('--input-dir',type=Path,default=HERE/'public/input');ap.add_argument('--result',type=Path,default=Path('/logs/verifier/evaluation.json'));a=ap.parse_args()
    global ARTIFACTS,SUBMITTED_ONLY
    SUBMITTED_ONLY=a.submitted_only
    ARTIFACTS=a.result.parent/'evidence'
    try:
        checks,executions=evaluate(a.submission,a.input_dir);r={'task_id':'P40','evaluator_version':'p40-v4','evaluation_status':'scored','technical_diagnostic_pass':False if any(c['passed'] is False for c in checks) else None if any(c['passed'] is None for c in checks) else True,'strict_pass':None,'formal_acceptance':False,'human_rubric_status':'pending','unsupported_representation':[c for c in checks if c['passed'] is None],'checks':checks,'executions':executions,'partial_score':sum(c['passed'] is True for c in checks)/len(checks),'scope':'Technical diagnostics only; every snapshot requires scientific and visual adjudication under public rubric'}
    except Exception as ex:r={'task_id':'P40','evaluation_status':'invalid','technical_diagnostic_pass':None,'strict_pass':None,'error':type(ex).__name__+': '+str(ex)}
    # grader_fix_20261123, r2 reward convention (_global G-pending-reward-convention, scheme A):
    # - evaluator could not run (InfrastructureFailure / checker fault): no reward file, reason recorded,
    #   non-zero exit -> platform infrastructure error, never a business 0;
    # - items routed to manual review (passed=None, no definite failure): numeric 0 published with
    #   reward_status=pending_review (not a business judgement of wrong);
    # - otherwise 1 / 0 as before.
    invalid=r.get('evaluation_status')=='invalid'
    pending=not invalid and r.get('technical_diagnostic_pass') is None
    r['reward_status']='infrastructure_invalid' if invalid else 'pending_review' if pending else 'scored'
    status={'reward_status':r['reward_status'],'pending_items':[c['id'] for c in r.get('unsupported_representation',[])][:60],'error':r.get('error'),
            'note':'pending_review: recorded as 0 until manual review; not a business wrong answer' if pending else None}
    a.result.parent.mkdir(parents=True,exist_ok=True);a.result.write_text(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    (a.result.parent/'reward_status.json').write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in r.items() if k not in ['checks','executions']}))
    if invalid:
        (a.result.parent/'reward.json').unlink(missing_ok=True);raise SystemExit(3)
    (a.result.parent/'reward.json').write_text(json.dumps({'technical_diagnostic':0.0 if pending else float(r['technical_diagnostic_pass'])})+'\n')
if __name__=='__main__':main()
