"""Execute the submission under both versions as uid 65534, with no network/host data.
The enclosing verifier image keeps /tests accessible to root only. Expected values
are calculated with the standard library, never imported from submitted code.
"""
import argparse,csv,json,hashlib,math,statistics,subprocess,tempfile,shutil,os,signal,resource,ast
from pathlib import Path
from datetime import datetime,timezone
from xml.etree import ElementTree as ET
p=argparse.ArgumentParser();p.add_argument('--submission',default='/work/out');p.add_argument('--input-dir',default='/tests/public/input');p.add_argument('--result',default='/logs/verifier/evaluation.json');a=p.parse_args();out=Path(a.submission);inp=Path(a.input_dir);checks=[];errors=[];executions=[]
def need(ok,label):checks.append({'id':label,'passed':bool(ok)});errors.extend([] if ok else [label])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):
 with p.open() as f:return list(csv.DictReader(f))
def j(p):return json.loads(p.read_text())
def close(x,y):
 try:return math.isfinite(float(x)) and abs(float(x)-float(y))<=1e-6
 except (ValueError,TypeError):return False
def expected(source):
 included={};missing=0;group={f'2023Q{i}':[] for i in range(1,5)}
 for fn in ['part_a.csv','part_b.csv']:
  for r in rows(source/fn):
   if not r['depth_km']:missing+=1;continue
   try:depth=float(r['depth_km']);mag=float(r['magnitude']);dt=datetime.fromisoformat(r['time_utc'].replace('Z','+00:00')).astimezone(timezone.utc)
   except (ValueError,TypeError):continue
   if r['event_type']=='earthquake' and dt.year==2023 and math.isfinite(depth) and math.isfinite(mag) and depth>=0 and mag>=6:
    q=f'2023Q{(dt.month-1)//3+1}';included[r['event_id']]=(q,depth,mag);group[q].append((depth,mag))
 return included,group,missing
def evaluate(folder,source,version,label):
 included,group,missing=expected(source);actual=rows(folder/'included.csv');need(len(actual)==len(included) and len({r['event_id'] for r in actual})==len(included),label+' membership cardinality')
 for r in actual:
  e=included.get(r['event_id']);need(e is not None and r['quarter']==e[0] and close(r['depth_km'],e[1]) and close(r['magnitude'],e[2]),label+' event '+r['event_id'])
 actual=rows(folder/'quarterly.csv');need(len(actual)==4 and {r['quarter'] for r in actual}==set(group),label+' four quarters')
 for r in actual:
  e=group[r['quarter']];need(int(r['count'])==len(e),label+' count '+r['quarter']);need(close(r['median_depth_km'],statistics.median(x[0] for x in e)) if e else r['median_depth_km']=='',label+' median '+r['quarter']);need(close(r['max_magnitude'],max(x[1] for x in e)) if e else r['max_magnitude']=='',label+' maximum '+r['quarter'])
 run=j(folder/'run.json');need(run['pandas_version']==version,label+' actual pandas version');need(run['input_hashes']=={fn:sha(source/fn) for fn in ['part_a.csv','part_b.csv']},label+' current input hashes');need(run['eligible']==len(included) and run['excluded_missing_depth']==missing,label+' missingness and eligibility')
def drop_privileges():
 os.setsid();os.setgroups([]);os.setgid(65534);os.setuid(65534)
 resource.setrlimit(resource.RLIMIT_CPU,(35,35));resource.setrlimit(resource.RLIMIT_FSIZE,(20*1024*1024,20*1024*1024));resource.setrlimit(resource.RLIMIT_NPROC,(64,64))
try:
 code=out/'pipeline.py';need(code.is_file() and not code.is_symlink(),'pipeline file')
 root=ast.parse(code.read_text());need(any(isinstance(n,ast.Import) and any(x.name=='pandas' for x in n.names) or isinstance(n,ast.ImportFrom) and n.module=='pandas' for n in ast.walk(root)),'pandas library used in submitted source')
 for short,version in [('15','1.5.3'),('22','2.2.3')]:evaluate(out/('pandas'+short),inp,version,'delivered '+version)
 migration=j(out/'migration.json');need(migration['versions']==['1.5.3','2.2.3'] and migration['pipeline_sha256']==sha(code) and migration['equivalent'] is True,'migration contract');need(migration['output_hashes']=={v+'/quarterly.csv':sha(out/v/'quarterly.csv') for v in ['pandas15','pandas22']},'version output bindings')
 need(len((out/'report.md').read_text())>400,'research migration explanation');need(len(rows(out/'evidence.csv'))>=4,'source and output evidence');svg=ET.parse(out/'comparison.svg');need(len(svg.findall('.//{http://www.w3.org/2000/svg}text'))>=4,'editable comparison chart')
 with tempfile.TemporaryDirectory(prefix='q56_') as td:
  td=Path(td);td.chmod(0o755);copy=td/'pipeline.py';shutil.copy2(code,copy);copy.chmod(0o444)
  for variant in ['baseline','changed_numeric_missing','utc_boundary']:
   source=td/variant;source.mkdir(mode=0o755)
   for fn in ['part_a.csv','part_b.csv']:shutil.copy2(inp/fn,source/fn)
   if variant!='baseline':
    path=source/'part_a.csv';data=rows(path);columns=list(data[0])
    if variant=='changed_numeric_missing':data[0]['magnitude']='7.9';data[0]['depth_km']='12.345';data[1]['depth_km']=''
    else:data[0]['time_utc']='2023-04-01T00:30:00+02:00';data[1]['time_utc']='2023-01-01T00:15:00+02:00'
    with path.open('w',newline='') as f:w=csv.DictWriter(f,columns);w.writeheader();w.writerows(data)
   # Only copies staged for the unprivileged submitted program are readable.
   for current in source.iterdir():current.chmod(0o444)
   for short,version in [('15','1.5.3'),('22','2.2.3')]:
    dest=td/(variant+short);dest.mkdir(mode=0o777);dest.chmod(0o777)
    cmd=['/opt/pandas'+short+'/bin/python',str(copy),'--input-dir',str(source),'--output-dir',str(dest)]
    proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,cwd=td,env={'PATH':'/usr/bin:/bin','HOME':str(dest),'LANG':'C.UTF-8','TZ':'UTC','OPENBLAS_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'},preexec_fn=drop_privileges)
    timed=False
    try:stdout,stderr=proc.communicate(timeout=50)
    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);stdout,stderr=proc.communicate();timed=True
    executions.append({'variant':variant,'version':version,'exit_code':proc.returncode,'timeout':timed,'uid':65534,'stdout':stdout[-1500:],'stderr':stderr[-1500:]});need(proc.returncode==0 and not timed,variant+' executes '+version)
    if proc.returncode==0:evaluate(dest,source,version,variant+' '+version)
except Exception as e:need(False,type(e).__name__+': '+str(e))
result={'task_id':'Q56','technical_pass':not errors,'checks':checks,'errors':errors,'executions':executions,'evaluation_status':'pending','scientific_pass':None,'strict_pass':None}
target=Path(a.result);target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(result,indent=2)+'\n');(target.parent/'reward.json').write_text(json.dumps({'technical_diagnostic':int(not errors)})+'\n')
