"""Private validator. Submitted programs run as nobody; /tests remains root-only."""
from pathlib import Path
import argparse,json,csv,math,hashlib,os,subprocess,shutil,tempfile,signal,resource,zipfile,sqlite3,time
from xml.etree import ElementTree as ET
from expected import expected,canonical_utc
from contracts import STAGES,SCHEMAS
from semantic_keys import canonical_field
P=argparse.ArgumentParser();P.add_argument('--task',required=True);P.add_argument('--stage',required=True);P.add_argument('--submission',default='/work/out');P.add_argument('--input-dir',default='/tests/public/input');P.add_argument('--result',default='/logs/verifier/evaluation.json');P.add_argument('--no-rerun',action='store_true');a=P.parse_args();q=a.task;stage=a.stage;out=Path(a.submission);inp=Path(a.input_dir);checks=[];errors=[];executions=[];counterfactual_inputs=[]
def need(ok,label,detail=None):
 checks.append({'id':label,'passed':bool(ok),'detail':detail})
 if not ok:errors.append(label)
def h(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def j(p):return json.loads(Path(p).read_text())
def input_hashes_canonical(hashes):
 result={}
 for key,value in hashes.items():
  for prefix in ['/work/input/','input/']:
   if key.startswith(prefix):key=key[len(prefix):];break
  if key.startswith('/') or '..' in Path(key).parts or key in result:raise ValueError('invalid or duplicate input path')
  result[key]=value
 return result
def fin(v):
 try:return math.isfinite(float(v))
 except (ValueError,TypeError):return False
KEY={'normalized':['station','utc'],'events':['station' if q=='Q57' else 'site' if q=='Q66' else 'id','start'] if q in ['Q57','Q66'] else ['id'],'station_summary':['station'],'converted':['site','label'],'overlap':['station_a','station_b'],'poc':['site'],'site_month':['site','month'],'scenario_summary':['site','month'],'digitized':['site','label'],'summary':['geo'],'thresholds':['site'],'episodes':['site','start'],'quarterly':['quarter'],'estimates':['policy','panel','month'],'contrasts':['policy','panel'],'rates':['region','year'],'aggregate':['year'],'pairs':['station','label']}
def normkey(k,v):
 if k in ['region','year']:return canonical_field(k,v)
 if k=='quarter' and q=='Q62':
  from semantic_keys import canonical_quarter_2023
  return canonical_quarter_2023(v)
 if k in ['utc','start','end'] and 'T' in str(v) or k=='utc':
  try:return canonical_utc(str(v))
  except Exception:return str(v)
 if k in ['label','policy','year']:return str(float(v)) if fin(v) else str(v)
 return str(v)
def compare(tables,exp,label):
 for name,ers in exp.items():
  actual=tables.get(name,[]);need(isinstance(actual,list),label+':'+name+':array')
  if not isinstance(actual,list):continue
  keys=KEY[name]
  try:mp={tuple(normkey(k,r[k]) for k in keys):r for r in actual};ep={tuple(normkey(k,r[k]) for k in keys):r for r in ers}
  except Exception as ex:need(False,label+':'+name+':keys',str(ex));continue
  need(len(mp)==len(actual) and set(mp)==set(ep),label+':'+name+':entity_set',{'actual':len(actual),'expected':len(ers),'missing':list(set(ep)-set(mp))[:8],'extra':list(set(mp)-set(ep))[:8]})
  bad=[]
  for key,e in ep.items():
   if key not in mp:continue
   r=mp[key]
   for field,v in e.items():
    if field not in r:bad.append([key,field,'missing']);continue
    x=r[field];ok=False
    if v is None:ok=x is None or x==''
    elif isinstance(v,list):
     try:ok=len(x)==len(set(x)) and set(canonical_utc(z) if 'T' in str(z) else str(z) for z in x)==set(canonical_utc(z) if 'T' in str(z) else str(z) for z in v)
     except Exception:ok=False
    elif isinstance(v,(float,int)):
     tol=.01 if field in ['mean','plotted_mean'] and q in ['Q58','Q63'] else 1e-4 if q=='Q64' else 1e-6
     if q=='Q60' and field in ['start','end','delta_pp','relative_pct']:tol=0.0005000001
     if q=='Q59':tol=abs(v)*.08 if field in ['flow','flow_m3s'] else 3 if field in ['x','y'] else tol
     if q=='Q65':tol=.12 if field=='residual_m' else .06 if field in ['observed_m','predicted_m','navd_m'] else 3 if field in ['x','obs_y','pred_y'] else tol
     ok=fin(x) and abs(float(x)-v)<=tol
     # For a non-comparable country the known endpoint may remain visible or
     # be null alongside the comparison fields. Neither fabricates the missing
     # endpoint; retaining a correct source fact must not be a format failure.
     if q=='Q60' and name=='summary' and field in ['start','end'] and e.get('delta_pp') is None and x is None:ok=True
     if q=='Q57' and name=='overlap' and field=='shared_hours' and isinstance(x,list):
      aa={canonical_utc(t) for ee in exp.get('events',[]) if ee['station']==e['station_a'] for t in ee['members']}
      bb={canonical_utc(t) for ee in exp.get('events',[]) if ee['station']==e['station_b'] for t in ee['members']}
      try:xx=[canonical_utc(t) for t in x];ok=len(xx)==len(set(xx)) and set(xx)==aa&bb
      except Exception:ok=False
    elif field in ['utc','start','end','peak_utc'] and 'T' in str(v):
     try:
      if q=='Q65' and field=='utc':
       from datetime import datetime
       ok=abs((datetime.fromisoformat(canonical_utc(str(x)).replace('Z','+00:00'))-datetime.fromisoformat(canonical_utc(str(v)).replace('Z','+00:00'))).total_seconds())<=1800
      else:ok=canonical_utc(str(x))==canonical_utc(str(v))
     except Exception:ok=False
    elif field=='label':ok=normkey(field,x)==normkey(field,v)
    elif field=='quarter':ok=normkey(field,x)==normkey(field,v)
    elif field in ['region','year']:ok=canonical_field(field,x)==canonical_field(field,v)
    elif field=='date' and q=='Q59':
     import datetime
     try:ok=abs((datetime.date.fromisoformat(x)-datetime.date.fromisoformat(v)).days)<=1
     except Exception:ok=False
    else:ok=str(x)==str(v)
    if not ok:bad.append([key,field,{'observed':x,'expected':v}])
  need(not bad,label+':'+name+':values',bad[:12])
 # Euclidean pixel tolerance, not independent x/y rectangle.
 geometry_table='digitized' if q=='Q59' else 'pairs'
 geometry_fields=['x','y'] if q=='Q59' else ['x','obs_y','pred_y']
 if q in ['Q59','Q65'] and geometry_table in exp and all(all(field in row for field in geometry_fields) for row in exp[geometry_table]):
  name='digitized' if q=='Q59' else 'pairs';rmap={tuple(normkey(k,r[k]) for k in KEY[name]):r for r in tables.get(name,[])};bad=[]
  for e in exp[name]:
   key=tuple(normkey(k,e[k]) for k in KEY[name]);r=rmap.get(key)
   if not r:continue
   for yy in (['y'] if q=='Q59' else ['obs_y','pred_y']):
    if not fin(r.get('x')) or not fin(r.get(yy)) or math.hypot(float(r['x'])-e['x'],float(r[yy])-e[yy])>3:bad.append([key,yy])
  need(not bad,label+':pixel_distance',bad)

def safe_run(source,dest,code,version='/usr/bin/python3',stage_arg=None,prior=None,timeout=160,raw_cmd=None,cwd=None):
 def drop():
  os.setsid();os.setgroups([]);os.setgid(65534);os.setuid(65534);resource.setrlimit(resource.RLIMIT_CPU,(130,130));resource.setrlimit(resource.RLIMIT_FSIZE,(128*1024*1024,128*1024*1024))
 # Parent temp root must be traversable. Only per-execution current inputs and own output are exposed to nobody.
 root=dest.parent;root.chmod(0o755);dest.mkdir(exist_ok=True)
 protected_before={str(p.relative_to(dest)):h(p) for name in ['stages','receipts'] for p in (dest/name).rglob('*') if p.is_file()}
 for pp in dest.rglob('*'):
  if pp.is_symlink():raise ValueError('symlink in submission')
  os.chown(pp,65534,65534)
  pp.chmod(0o777 if pp.is_dir() else 0o666)
 os.chown(dest,65534,65534);dest.chmod(0o777)
 # The source stays root-owned and unwritable to the submitted uid. Retain
 # owner-write on copied files, as in the public read-only bind mount, so
 # shutil.copy2 produces an editable owned copy instead of an accidental 0444 DB.
 for pp in source.rglob('*'):
  os.chown(pp,0,0);pp.chmod(0o755 if pp.is_dir() or pp.stat().st_mode&0o111 else 0o644)
 os.chown(source,0,0);source.chmod(0o755)
 if (root/'inbox').exists():
  (root/'inbox').chmod(0o755)
  for pp in (root/'inbox').rglob('*'):pp.chmod(0o755 if pp.is_dir() else 0o444)
 home=root/'home';home.mkdir(exist_ok=True);home.chmod(0o777)
 if raw_cmd:cmd=raw_cmd
 elif q in ['Q59','Q65']:cmd=[version,str(code)]
 else:cmd=[version,str(code),'--input-dir',str(source),'--output-dir',str(dest),'--stage',stage_arg or stage,'--prior-dir',str(prior or dest)]
 env={'PATH':'/usr/bin:/bin','HOME':str(home),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','OPENBLAS_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
 if q=='Q62':
  audit_dir=root/'audit';audit_dir.mkdir(exist_ok=True);audit_dir.chmod(0o777)
  probe=root/'probe';probe.mkdir(exist_ok=True);probe.chmod(0o755);shutil.copy2('/tests/sqlalchemy_audit.py',probe/'sitecustomize.py');(probe/'sitecustomize.py').chmod(0o444)
  env.update(PYTHONPATH=str(probe),F20_SQLALCHEMY_AUDIT=str(audit_dir))
 from history_guard import capture,verify
 history_prior=Path(prior or (cmd[cmd.index('--prior-dir')+1] if '--prior-dir' in cmd else dest))
 history_before=capture(dest,history_prior)
 proc=subprocess.Popen(cmd,cwd=cwd or root,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,preexec_fn=drop)
 try:stdout,stderr=proc.communicate(timeout=timeout);timed=False
 except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);stdout,stderr=proc.communicate();timed=True
 protected_after={str(p.relative_to(dest)):h(p) for name in ['stages','receipts'] for p in (dest/name).rglob('*') if p.is_file()}
 preserved,history_detail=verify(history_before,dest,history_prior)
 if not preserved:stderr+='\nExternal replay collector: prior stage/receipt bytes changed.'
 rec={'history_guard':history_detail,'cmd':cmd,'uid':65534,'prior_history_preserved':preserved,'exit_code':proc.returncode,'timed_out':timed,'stdout':stdout[-1200:],'stderr':stderr[-1800:]};executions.append(rec);return proc.returncode==0 and not timed and preserved

def mutate(source):
 if q=='Q57':
  from expected import tide,tide_events
  events=tide_events(tide(source),.35,3)
  for p in sorted((source/'F25').glob('*_hourly_height.json')):
   station=p.name.split('_')[0];data=j(p);candidates=sorted([r for r in events if r['station']==station],key=lambda r:r['start'])
   if candidates:members=candidates[0]['members'];target=members[len(members)//2]
   else:
    times=sorted(canonical_utc(r['t']) for r in data['data']);target=times[len(times)//2]
   data['data']=[r for r in data['data'] if canonical_utc(r['t'])!=target];p.write_text(json.dumps(data))
  policy=j(source/'policy.json');policy.update(policy_id='constructed_sensitivity',threshold_m=.25);(source/'policy.json').write_text(json.dumps(policy));return
 if q in ['Q58','Q63']:
  from expected import air,estimates
  p=source/'F27/ny_pm25_2023_summer.csv';rs=list(csv.DictReader(p.open()));cols=list(rs[0]);initial=air(source)
  if q=='Q63':
   candidates=estimates(initial['site_month'],[.75])['estimates'];site=next(r['sites'][0] for r in candidates if r['panel']=='balanced' and r['sites'])
   rs=[r for r in rs if not (r['State Code']+'-'+r['County Code']+'-'+r['Site Num']==site and '2023-06-01'<=r['Date Local']<='2023-06-07')]
  else:
   selected={r['site']:r['poc'] for r in initial['poc']}
   valid=[r for r in rs if r['Pollutant Standard']=='PM25 24-hour 2012' and r['Sample Duration']=='24-HR BLK AVG' and r['Event Type']=='None' and fin(r['Observation Percent']) and float(r['Observation Percent'])>=75 and int(r['POC'])==selected.get(r['State Code']+'-'+r['County Code']+'-'+r['Site Num'])]
   chosen=sorted(valid,key=lambda r:(r['State Code'],r['County Code'],r['Site Num'],r['Date Local']))[0]
   key=tuple(chosen[k] for k in ['State Code','County Code','Site Num','Date Local'])
   for r in rs:
    if tuple(r[k] for k in ['State Code','County Code','Site Num','Date Local'])==key:r['Observation Percent']='50'
  with p.open('w') as f:w=csv.DictWriter(f,cols);w.writeheader();w.writerows(reversed(rs))
 if q=='Q60':
  p=source/'F15/euro_renew.json';d=j(p)
  # A publicly specified missing endpoint, with all remaining source numbers
  # preserved exactly. Never add undeclared global numeric perturbations.
  coords={'freq':'A','nrg_bal':'REN' if stage=='draft' else 'REN_TRA','unit':'PC','geo':'IT','time':'2024'};position=0
  for name,size in zip(d['id'],d['size']):
   index=d['dimension'][name]['category']['index'];position=position*size+(index[coords[name]] if isinstance(index,dict) else index.index(coords[name]))
  if isinstance(d['value'],dict):d['value'].pop(str(position),None)
  else:d['value'][position]=None
  if isinstance(d.get('status'),dict):d['status'][str(position)]=':'
  elif isinstance(d.get('status'),list):d['status'][position]=':'
  else:d['status']={str(position):':'}
  p.write_text(json.dumps(d))
 if q in ['Q61','Q66']:
  p=source/'F26'/('discharge_2023.csv' if q=='Q61' else 'discharge.csv');rs=list(csv.DictReader(p.open()));cols=list(rs[0])
  if q=='Q61':
   original=expected(q,stage,source)
   episode=sorted(original['episodes'],key=lambda r:(-r['days'],r['site'],r['start']))[0]
   key=(episode['site'],episode['members'][len(episode['members'])//2])
   rs=[r for r in rs if (r['site'],r['date'])!=key]
  else:
   for r in rs:
    if r['site']=='01646500' and r['date']=='2023-12-19':r['qualifiers']='A|UNKNOWN'
   # Raw and derived representations describe the same revised observation
   # state. A submitted consistency check must not reject our fixture itself.
   raw=source/'F26/discharge_2020_2023.json';data=j(raw);by_key={(r['site'],r['date']):r for r in rs}
   for series in data['value']['timeSeries']:
    site=series['sourceInfo']['siteCode'][0]['value']
    for group in series['values']:
     values=[]
     for value in group['value']:
      r=by_key.get((site,value['dateTime'][:10]))
      if r is not None:
       value['value']=r['discharge_cfs'];value['qualifiers']=r['qualifiers'].split('|');values.append(value)
     group['value']=values
   raw.write_text(json.dumps(data))
  with p.open('w') as f:w=csv.DictWriter(f,cols);w.writeheader();w.writerows(rs)
  if q=='Q61' and expected(q,stage,source)==original:raise ValueError('ineffective second-input fixture')
 if q=='Q62':
  p=source/'batches.json';bs=j(p);bs[2]['operations'][0]['event']['mag']='8.8';p.write_text(json.dumps(bs))
 if q=='Q64':
  import openpyxl
  p=source/'F14/abs_water.xlsx';w=openpyxl.load_workbook(p);s=w['Table 1.2']
  for r in s.iter_rows(max_row=136,max_col=15):
   if r[0].value=='New South Wales' and r[2].value=='Expenditure by households' and r[3].value=='Distributed':r[14].value=float(r[14].value)*1.03
  w.save(p)

def artifacts(folder,exp,label,current_input=None,prior_state=None,program_dir=None):
 current_input=Path(current_input) if current_input is not None else inp
 if q=='Q59':
  # Native SI values must follow this accepted digitization, without adding a
  # second independent 8% tolerance to the arithmetic conversion itself.
  submitted=j(folder/'result.json')['tables']
  converted=[{**{k:r[k] for k in ['site','label','date']},'flow':float(r['flow']),'flow_m3s':float(r['flow'])*.028316846592} for r in submitted['digitized']]
  actual={(str(r['site']),normkey('label',r['label'])):r for r in submitted.get('converted',[])}
  need(len(actual)==len(converted) and all((str(r['site']),normkey('label',r['label'])) in actual and fin(actual[(str(r['site']),normkey('label',r['label']))].get('flow_m3s')) and abs(float(actual[(str(r['site']),normkey('label',r['label']))]['flow_m3s'])-r['flow_m3s'])<=1e-6 for r in converted),label+':exact_si_conversion_of_digitized_values')
  exp={**exp,'converted':converted}
 if q=='Q57':
  try:
   checkpoint=j(folder/'checkpoint.json');policy=j(current_input/'policy.json')
   need(checkpoint.get('policy')==policy,label+':checkpoint_current_policy')
   need(checkpoint.get('policy_sha256')==h(current_input/'policy.json'),label+':checkpoint_current_policy_hash')
  except Exception as ex:need(False,label+':checkpoint_policy',str(ex))
 final=stage==STAGES[q][-1] or (q=='Q61' and stage=='resume');draft=stage=='draft';root=folder/'draft' if draft else folder/'revised' if q in ['Q60','Q66'] and stage=='revision' else folder
 if final and q in ['Q57','Q59','Q63']:
  from artifact_alignment import csv_tables,evidence_sources
  try:
   delivered_csv=csv_tables(folder,q,exp)
   compare(delivered_csv,{table:exp[table] for table in delivered_csv},label+':delivered_csv')
   if q=='Q59':
    # Once digitized.csv is the editable handoff, no extra reading uncertainty
    # applies to copying that same number into JSON or a unit conversion.
    csv_map={(str(r['site']),normkey('label',r['label'])):r for r in delivered_csv['digitized']}
    submitted_map={(str(r['site']),normkey('label',r['label'])):r for r in j(folder/'result.json')['tables']['digitized']}
    need(set(csv_map)==set(submitted_map) and all(fin(submitted_map[k].get('flow')) and abs(float(row['flow'])-float(submitted_map[k]['flow']))<=1e-6 for k,row in csv_map.items()),label+':json_uses_current_digitized_csv')
   unresolved=evidence_sources(folder,current_input,inp)
   need(not unresolved,label+':real_evidence_sources',unresolved)
  except Exception as ex:need(False,label+':artifact_alignment',str(ex))
 if final:
  for name in j(Path('/tests/required_outputs.json')):
   present=(folder/name).is_file()
   if not present and q in ['Q57','Q59','Q63'] and (folder/'csv_bindings.json').exists():
    from artifact_alignment import TABLE_FILES
    mapped=j(folder/'csv_bindings.json')
    for table,default in TABLE_FILES[q].items():
     if name==default:
      target=(folder/mapped.get(table,{}).get('path',default)).resolve()
      present=target.is_relative_to(folder.resolve()) and target.is_file()
   if not present and program_dir is not None and Path(name).suffix in ['.py','.sh']:present=(Path(program_dir)/name).is_file()
   need(present,label+':required:'+name)
 if final or draft:
  report=root/'report.docx'
  need(report.is_file(),label+':report.docx')
  if report.is_file():
   try:
    with zipfile.ZipFile(report) as z:xml=z.read('word/document.xml');doc=ET.fromstring(xml);txt=' '.join(e.text or '' for e in doc.iter() if e.tag.endswith('}t'));need(bool(txt.strip()),label+':research_text')
   except Exception as ex:need(False,label+':docx_open',str(ex))
  if final:
   need((folder/'evidence.csv').is_file(),label+':evidence')
   if (folder/'evidence.csv').is_file():
    rs=list(csv.DictReader((folder/'evidence.csv').open(encoding='utf-8-sig',newline='')));need(bool(rs),label+':evidence_claims');need(all(k in (rs[0] if rs else {}) for k in ['claim_id','claim','source_ref','locator','extracted_value','unit','time','fact_or_inference']),label+':evidence_schema')
   svgname={'Q57':'timeline.svg','Q59':'editable.svg','Q65':'editable.svg'}.get(q,'chart.svg');p=folder/svgname;need(p.is_file(),label+':editable_chart')
   if p.is_file():
    try:
     root=ET.parse(p);n=sum(e.tag.rsplit('}',1)[-1] in ['circle','path','polyline','text','rect','line'] for e in root.iter());need(n>=3,label+':native_svg_objects',n)
    except Exception as ex:need(False,label+':svg_parse',str(ex))
   if q in ['Q59','Q65']:
    from visual_check import inspect_visual
    for ident,ok,detail in inspect_visual(folder,q):need(ok,label+':'+ident,detail)
 if q in ['Q58','Q64'] or (final and q in ['Q57','Q59','Q63']):
  for f in ['analysis.sqlite','analysis.ods','report.docx','report.pdf','bindings.json']:need((folder/f).is_file(),label+':'+f)
  try:
   from cross_check import canonical_table,decode_collection_cells
   b=j(folder/'bindings.json');table=canonical_table(b,exp,q)
   con=sqlite3.connect(f'file:{folder}/analysis.sqlite?mode=ro',uri=True);con.row_factory=sqlite3.Row;rs=decode_collection_cells([dict(x) for x in con.execute('select * from summary')]);con.close();compare({table:rs},{table:exp[table]},label+':sqlite')
   with zipfile.ZipFile(folder/'analysis.ods') as z:
    rt=ET.fromstring(z.read('content.xml'));ns={'table':'urn:oasis:names:tc:opendocument:xmlns:table:1.0'}
    sheets=[e for e in rt.findall('.//table:table',ns) if e.get('{'+ns['table']+'}name')==b['workbook_sheet']]
    form=[e for sheet in sheets for e in sheet.iter() if '{'+ns['table']+'}formula' in e.attrib]
    need(bool(form),label+':live_ods_formulas',{'summary_formula_nodes':len(form),'note':'No per-row XML count: array formulas and repeated cells are legal; actual recalculation is checked separately.'})
   need((folder/'report.pdf').read_bytes().startswith(b'%PDF'),label+':pdf_signature')
   from pdf_check import inspect_pdf
   pdf_ok,pdf_detail=inspect_pdf(folder/'report.pdf');need(pdf_ok,label+':pdf_opens_and_renders',pdf_detail)
   from cross_check import native_tables,verify_docx_numbers
   nt,odsrows,doctable=native_tables(folder,exp,q);compare({nt:odsrows},{nt:exp[nt]},label+':ods_cache')
   docerrors=verify_docx_numbers(doctable,exp[nt],q);need(not docerrors,label+':docx_matches_workbook',docerrors[:10])
   from native_check import native_artifacts,compare_pairs,expected_map,observed_categories
   for ident,valid,detail in native_artifacts(folder,inp/'project',exp,q):need(valid,label+':'+ident,detail)
   with tempfile.TemporaryDirectory(prefix='f20_native_',ignore_cleanup_errors=True) as td:
    base=Path(td);source=base/'input';source.mkdir();dest=base/'out';shutil.copytree(folder,dest)
    shutil.copy2('/tests/native_probe.py',dest/'_independent_native_probe.py')
    ok=safe_run(source,dest,dest/'pipeline.py',timeout=160,raw_cmd=['/usr/bin/python3',str(dest/'_independent_native_probe.py'),'--folder',str(dest),'--result',str(dest/'_native_probe.json')])
    need(ok,label+':actual_native_chart_edit_probe')
    if ok:
     probe=j(dest/'_native_probe.json');before=probe['baseline']['sequences'];after=probe['edited']['sequences']
     cats=observed_categories(probe['baseline']);values=next(x['values'] for x in before if x['role']=='values-y');newvalues=next(x['values'] for x in after if x['role']=='values-y')
     need(len(cats)==len(values),label+':native_chart_category_value_count')
     errs=compare_pairs(list(zip(cats,values)),expected_map(exp,q),q);need(not errs,label+':actual_native_chart_values',errs)
     changes=[float(b)-float(a) for a,b in zip(values,newvalues) if a!=b and a is not None and b is not None]
     need(len(changes)==1 and abs(changes[0]-probe['edit_delta'])<1e-8,label+':actual_native_chart_edit_propagates',changes)
   if label=='delivered':
    with tempfile.TemporaryDirectory(prefix='f20_calc_',ignore_cleanup_errors=True) as td:
     base=Path(td);source=base/'input';source.mkdir();dest=base/'out';shutil.copytree(folder,dest);recalc=dest/'recalc';recalc.mkdir(exist_ok=True);recalc.chmod(0o777)
     ok=safe_run(source,dest,dest/'pipeline.py',raw_cmd=['/usr/bin/libreoffice','-env:UserInstallation=file://'+str(base/'home/recalc_profile'),'--headless','--convert-to','ods','--outdir',str(recalc),str(dest/'analysis.ods')])
     need(ok and (recalc/'analysis.ods').is_file(),label+':independent_calc_reopen')
     if (recalc/'analysis.ods').is_file():
      for fn in ['bindings.json','report.docx']:shutil.copy2(dest/fn,recalc/fn)
      nt,ors,_=native_tables(recalc,exp,q);compare({nt:ors},{nt:exp[nt]},label+':independent_calc')
  except Exception as ex:need(False,label+':cross_app_structure',str(ex))
 if final and q in ['Q57','Q59']:
  from continuation_check import source_formula_check
  source_formula_check(folder,q,exp,label,safe_run,need,compare)
 if final and q in ['Q58','Q63']:
  from continuation_check import check as check_continuation
  check_continuation(folder,current_input,inp,exp,q,label,safe_run,need,compare)
 if q in ['Q60','Q62']:
  from office_handoff import check_office
  check_office(folder,current_input,exp,q,label,safe_run,need,compare,program_dir=program_dir or folder)
  if q=='Q60':check_office(folder/('draft' if stage=='draft' else 'revised'),current_input,exp,q,label+':'+('draft' if stage=='draft' else 'revised'),safe_run,need,compare,program_dir=program_dir or folder,continuation=False)
  if q=='Q62':
   for vdir in ['old_version','new_version']:check_office(folder/vdir,current_input,exp,q,label+':'+vdir,safe_run,need,compare,program_dir=program_dir or folder,continuation=False)
 if q=='Q66':
  from office_handoff import quarantine_check
  quarantine_check(folder,current_input,label,need)
 if q in ['Q60','Q66'] and stage=='revision':
  try:
   original=(Path(prior_state) if prior_state is not None else folder)/'stages/draft/draft'
   need(original.is_dir(),label+':draft_checkpoint_available')
   changed=[str(p.relative_to(original)) for p in original.rglob('*') if p.is_file() and (not (folder/'draft'/p.relative_to(original)).is_file() or h(p)!=h(folder/'draft'/p.relative_to(original)))]
   need(not changed,label+':draft_bytes_preserved',changed)
   from event_policy import resolve
   from revision_check import valid_version_hash
   reply=current_input.parent/'inbox/reply.json';packet=j(reply) if reply.exists() else j(Path('/tests/event.json'));decision=resolve(packet,q);accepted=decision['accepted'];final_event=decision['final_event']
   actual_log=j(folder/'event_log.json');indexed={r['delivery_id']:r for r in actual_log}
   need(len(indexed)==len(actual_log)==len(decision['log']) and set(indexed)=={r['delivery_id'] for r in decision['log']},label+':all_deliveries_accounted')
   need(all(k in indexed and all(str(indexed[k].get(field))==str(r[field]) for field in ['event_id','status','current_revision']) for r in decision['log'] for k in [r['delivery_id']]),label+':authorized_version_chain')
   notices=j(folder/'notifications.json');need(len(notices)==len(accepted),label+':one_notice_per_accepted_event')
   for event in accepted:
    version=folder/'versions'/('V'+str(event['revision']));version_expected=expected(q,'revision',current_input,event_override=event)
    compare(j(version/'result.json')['tables'],version_expected,label+':version_'+str(event['revision']))
    need((version/'report.docx').is_file(),label+':version_report_'+str(event['revision']))
    if q=='Q60':check_office(version,current_input,version_expected,q,label+':version_'+str(event['revision']),safe_run,need,compare,program_dir=program_dir or folder,continuation=False)
    matches=[n for n in notices if n.get('event_id')==event['event_id']]
    hashes={h(version/name) for name in ['result.json','report.docx'] if (version/name).is_file()}
    need(len(matches)==1 and matches[0].get('recipient')=='research_lead' and str(matches[0].get('revision'))==str(event['revision']) and valid_version_hash(folder,event['revision'],matches[0].get('revision_sha256')) and bool(matches[0].get('summary')),label+':version_notice_'+str(event['revision']))
   n=j(folder/'notification.json')
   from revision_check import valid_revision_hash,valid_notification
   need(valid_notification(folder,n,final_event),label+':local_notification')
   current_version=folder/'versions'/('V'+str(final_event['revision']));current_hashes={h(current_version/name) for name in ['result.json','report.docx'] if (current_version/name).is_file()}
   need(valid_revision_hash(folder,n.get('revision_sha256')) or valid_version_hash(folder,final_event['revision'],n.get('revision_sha256')),label+':revision_hash')
  except Exception as ex:need(False,label+':notification',str(ex))
 if q=='Q61' and stage in ['partial','resume','reconcile']:
  from delivery61 import audit
  for ident,valid,detail in audit(folder,stage,current_input):need(valid,label+':'+ident,detail)
  if stage=='partial':
   try:
    req=j(folder/'request_missing.json');hd=j(folder/'partial_handoff.json')
    need(req.get('recipient')=='research_lead' and set(req.get('sites',[]))=={'09380000'} and req.get('start_date')=='2020-01-01' and req.get('end_date')=='2022-12-31' and bool(req.get('reason')),label+':specific_remaining_request')
    need(h(current_input/'F26/baseline_delivery_A.csv') in json.dumps(req),label+':request_identifies_received_package')
    hashes={str(p.relative_to(current_input)):h(p) for p in current_input.rglob('*') if p.is_file()}
    need(hd.get('request_sha256')==h(folder/'request_missing.json') and hd.get('status')=='awaiting_remaining_data' and bool(hd.get('next_steps')) and input_hashes_canonical(hd.get('input_hashes',{}))==hashes,label+':partial_handoff_bound')
   except Exception as ex:need(False,label+':partial_handoff',str(ex))
 if q=='Q62' and final:
  from version_check import database_check,protected_project
  for version_dir in ['old_version','new_version']:
   for ident,ok,detail in database_check(folder/version_dir,exp)+protected_project(folder/version_dir,current_input):need(ok,label+':'+version_dir+':'+ident,detail)

try:
 if q=='Q61' and stage=='prepare':
  req=j(out/'request.json');hd=j(out/'handoff.json');need(req.get('recipient')=='research_lead' and set(req.get('sites',[]))=={'01646500','05586100','09380000'} and req.get('start_date')=='2020-01-01' and req.get('end_date')=='2022-12-31' and bool(str(req.get('reason','')).strip()),'proactive_specific_request');need(hd.get('request_sha256')==h(out/'request.json') and hd.get('status')=='awaiting_data' and bool(hd.get('next_steps')),'actionable_handoff');hashes={str(p.relative_to(inp)):h(p) for p in inp.rglob('*') if p.is_file()};need(input_hashes_canonical(hd.get('input_hashes',{}))==hashes,'handoff_source_hashes');need(not (out/'thresholds.csv').exists(),'no_pretend_missing_baseline_result')
 else:
  private=Path('/tests/gold');exp=expected(q,stage,inp,prior=out,private=private);actual=j(out/'result.json')['tables'];compare(actual,exp,'delivered');artifacts(out,exp,'delivered')
  if not a.no_rerun and q not in ['Q59','Q65']:
   for variant in ['baseline','second_input']:
    with tempfile.TemporaryDirectory(prefix='f20_',ignore_cleanup_errors=True) as td:
     root=Path(td);root.chmod(0o755);source=root/'input';shutil.copytree(inp,source);dest=root/'out';shutil.copytree(out,dest);code_override=None;prior_override=None
     if stage in ['revision','resume'] and (Path('/tests/event.json')).exists():
      (root/'inbox').mkdir();shutil.copy2('/tests/event.json',root/'inbox/reply.json')
     if q=='Q61' and stage in ['partial','resume','reconcile']:
      from delivery61 import write_inbox
      write_inbox(stage,source,root/'inbox')
     # Current outputs removed; only source files, scripts, and actual earlier-stage snapshots persist.
     if q not in ['Q60','Q66']:
      for f in ['result.json','analysis.sqlite','analysis.ods','report.docx','report.pdf']:(dest/f).unlink(missing_ok=True)
     if variant=='second_input':
      mutate(source)
      if q in ['Q60','Q66']:
       # A new counterfactual branch starts from the real draft checkpoint,
       # never from already consumed current-revision event state.
       # Collect every submitted dependency; the public contract permits
       # root-level analysis.py/README.md as well as support subdirectories.
       program=root/'program';shutil.copytree(out,program)
       for pp in program.rglob('*'):pp.chmod(0o755 if pp.is_dir() else 0o444)
       program.chmod(0o755);code_override=program/'pipeline.py'
       shutil.rmtree(dest);dest.mkdir()
       if stage=='revision':
        prior_override=root/'prior';shutil.copytree(out/'stages/draft',prior_override)
        shutil.copytree(out/'stages/draft',prior_override/'stages/draft');(prior_override/'receipts').mkdir(exist_ok=True);shutil.copy2(out/'receipts/draft.json',prior_override/'receipts/draft.json')
        for pp in prior_override.rglob('*'):pp.chmod(0o755 if pp.is_dir() else 0o444)
        prior_override.chmod(0o755)
      if q=='Q60' and stage=='revision':
       # This is a separate registered feedback scenario starting after the draft,
       # not a conflicting second delivery to an already-consumed event history.
       for pp in list(dest.glob('*.json'))+list((dest/'revised').glob('*.json')):
        try:
         prior_event=j(pp)
         if isinstance(prior_event,dict) and prior_event.get('event_id')=='E60':pp.unlink()
        except (ValueError,OSError):pass
       reply=j(root/'inbox/reply.json')
       for message in reply['events']:
        if message['revision']==3 and message.get('policy',{}).get('metric')=='REN_HEAT_CL':message['policy']['metric']='REN_TRA'
       (root/'inbox/reply.json').write_text(json.dumps(reply))
       pp=source/'F15/euro_renew.json';data=j(pp);position=0;coords={'freq':'A','nrg_bal':'REN_TRA','unit':'PC','geo':'IT','time':'2024'}
       for name,size in zip(data['id'],data['size']):
        index=data['dimension'][name]['category']['index'];position=position*size+(index[coords[name]] if isinstance(index,dict) else index.index(coords[name]))
       if isinstance(data['value'],dict):data['value'].pop(str(position),None)
       else:data['value'][position]=None
       if isinstance(data.get('status'),dict):data['status'][str(position)]=':'
       pp.write_text(json.dumps(data))
      if q=='Q66' and stage=='revision':
       reply=j(root/'inbox/reply.json')
       for message in reply['events']:
        if message['revision']==3 and message.get('policy',{}).get('scope')=='target_only':message['policy']['scope']='baseline_only'
       (root/'inbox/reply.json').write_text(json.dumps(reply))
     input_record={'variant':variant,'fresh_output_files_before_run':sorted(str(p.relative_to(dest)) for p in dest.rglob('*') if p.is_file()),'program_separate_from_output':code_override is not None,'prior_separate_from_output':prior_override is not None,'source_files_before_stage_pruning':{str(p.relative_to(source)):h(p) for p in source.rglob('*') if p.is_file()},'policy':j(source/'policy.json') if (source/'policy.json').exists() else None,'delivered_event':j(root/'inbox/reply.json') if (root/'inbox/reply.json').exists() else None}
     counterfactual_inputs.append(input_record)
     prior=prior_override or dest
     if variant=='second_input' and q in ['Q57','Q63'] and stage not in ['inventory','cohort']:
      # Rebuild real upstream checkpoints so valid integrity checks still hold.
      # Editing JSON without regenerating its receipt would be a corrupt fixture.
      for previous in STAGES[q][:STAGES[q].index(stage)]:
       frozen=out/'stages'/previous;regen=root/('regenerated_'+previous);shutil.copytree(frozen,regen)
       upstream=regen/'pipeline.py'
       rebuilt=safe_run(source,regen,upstream,stage_arg=previous,prior=dest)
       need(rebuilt,variant+':upstream_rebuilt:'+previous)
       if not rebuilt:raise RuntimeError('second-input upstream could not rebuild: '+previous)
       target=dest/'stages'/previous;shutil.rmtree(target);shutil.copytree(regen,target,ignore=shutil.ignore_patterns('stages','receipts'))
       hashes={str(pp.relative_to(target)):h(pp) for pp in target.rglob('*') if pp.is_file()}
       receipt=dest/'receipts'/f'{previous}.json';receipt.parent.mkdir(exist_ok=True)
       receipt.write_text(json.dumps({'stage':previous,'artifact_hashes':hashes,'source':'verifier second-input collector','task_id':q}))
     if q=='Q57' and stage!='inventory':
      for pattern in ['*_hourly_height.json','*_predictions.json']:
       for pp in (source/'F25').glob(pattern):pp.unlink()
     if q=='Q63' and stage!='cohort':(source/'F27/ny_pm25_2023_summer.csv').unlink(missing_ok=True)
     input_record['source_files_after_stage_pruning']={str(p.relative_to(source)):h(p) for p in source.rglob('*') if p.is_file()}
     # Earlier single stage numeric outputs are not supplied to a fresh baseline rerun.
     versions=['/opt/sqlalchemy14/bin/python','/opt/sqlalchemy20/bin/python'] if q=='Q62' else ['/usr/bin/python3']
     for vi,version in enumerate(versions):
      if q=='Q62':
       for pp in list(dest.glob('*.sqlite'))+list(dest.glob('*.db')):pp.unlink()
       if (root/'audit').exists():shutil.rmtree(root/'audit')
      code=code_override or dest/'pipeline.py';need(code.is_file(),variant+':pipeline_submitted')
      if not code.is_file():continue
      ok=safe_run(source,dest,code,version,prior=prior)
      need(ok,variant+':runs:'+version)
      if ok:
       rexp=expected(q,stage,source,prior=prior,private=private);compare(j(dest/'result.json')['tables'],rexp,variant+':'+version)
       if q in ['Q57','Q63']:artifacts(dest,rexp,variant,current_input=source)
       if q in ['Q60','Q66']:
        artifacts(dest,rexp,variant,current_input=source,prior_state=prior,program_dir=code.parent)
        if stage=='revision':
         previous_log=j(dest/'event_log.json');previous_notices=j(dest/'notifications.json');versions_before={str(p.relative_to(dest/'versions')):h(p) for p in (dest/'versions').rglob('*') if p.is_file()}
         # A replay must also be idempotent across the two-second ZIP timestamp
         # granularity; immediate reruns can accidentally conceal regeneration.
         input_record['event_replay_delay_seconds']=2.1;time.sleep(2.1)
         again=safe_run(source,dest,code,version,prior=prior);need(again,variant+':event_replay_runs')
         if again:
          need(j(dest/'event_log.json')==previous_log and j(dest/'notifications.json')==previous_notices,variant+':event_replay_no_duplicate_processing_or_notices')
          need({str(p.relative_to(dest/'versions')):h(p) for p in (dest/'versions').rglob('*') if p.is_file()}==versions_before,variant+':event_replay_preserves_version_artifacts')
       if q=='Q61':
        artifacts(dest,rexp,variant,current_input=source)
        if stage=='reconcile':
         first_result=j(dest/'result.json')['tables'];first_log=j(dest/'processing_log.json');first_notice=j(dest/'notifications.json')
         repeated=safe_run(source,dest,code,version);need(repeated,variant+':repeat_reconcile_runs')
         if repeated:
          compare(j(dest/'result.json')['tables'],rexp,variant+':repeat_reconcile')
          need(j(dest/'processing_log.json')==first_log and j(dest/'notifications.json')==first_notice,variant+':repeat_no_extra_processing_or_notice')
       if q in ['Q58','Q64']:
        artifacts(dest,rexp,variant,current_input=source)
        recalc=dest/'recalc';recalc.mkdir(exist_ok=True);recalc.chmod(0o777)
        calc_cmd=['/usr/bin/libreoffice','-env:UserInstallation=file://'+str(root/'home/recalc_profile'),'--headless','--convert-to','ods','--outdir',str(recalc),str(dest/'analysis.ods')]
        okcalc=safe_run(source,dest,dest/'pipeline.py',raw_cmd=calc_cmd)
        need(okcalc and (recalc/'analysis.ods').is_file(),variant+':independent_calc_reopen')
        if (recalc/'analysis.ods').is_file():
         for fn in ['bindings.json','report.docx']:shutil.copy2(dest/fn,recalc/fn)
         from cross_check import native_tables
         nt,ors,_=native_tables(recalc,rexp,q);compare({nt:ors},{nt:rexp[nt]},variant+':independent_calc')
       if q=='Q62':
        from office_handoff import check_office
        check_office(dest,source,rexp,q,variant+':'+version,safe_run,need,compare,program_dir=code.parent)
        from version_check import database_check
        for ident,ok,detail in database_check(dest,rexp):need(ok,variant+':'+version+':'+ident,detail)
        audit=[j(pp) for pp in (root/'audit').glob('*.json')];version_wanted='1.4.54' if 'sqlalchemy14' in version else '2.0.36'
        need(any(r.get('version')==version_wanted and r.get('sql_execute_calls',0)>0 for r in audit),variant+':actual_sqlalchemy_execution:'+version_wanted,audit)
     if q=='Q62':
      from version_check import restart_sequence
      for order,pair in [('14_to_20',['/opt/sqlalchemy14/bin/python','/opt/sqlalchemy20/bin/python']),('20_to_14',['/opt/sqlalchemy20/bin/python','/opt/sqlalchemy14/bin/python'])]:
       chain=root/('restart_'+order);chain.mkdir()
       execute=lambda cmd:safe_run(source,chain,code,raw_cmd=cmd)
       record=lambda tables,truth,label:compare(tables,truth,variant+':'+order+':'+label)
       for ident,valid,detail in restart_sequence(source,chain,code,pair,execute,record):need(valid,variant+':'+order+':'+ident,detail)
  if not a.no_rerun and q in ['Q59','Q65']:
   from visual_check import mutate_visual_csv,geometry_signature,render_signature,continuation_command,continuation_cwd
   with tempfile.TemporaryDirectory(prefix='f20_visual_',ignore_cleanup_errors=True) as td:
    root=Path(td);source=root/'input';shutil.copytree(inp,source);dest=root/'out';shutil.copytree(out,dest)
    code=dest/'reconstruct.py';need(code.is_file(),'visual:reconstruct_submitted')
    if code.is_file():
     rebuilt_outputs=['editable.svg','overlay.png']+(['report.docx'] if q=='Q59' else [])
     for fn in rebuilt_outputs:(dest/fn).unlink(missing_ok=True)
     command=continuation_command(dest);working_directory=continuation_cwd(dest);ok=safe_run(source,dest,code,raw_cmd=command,cwd=working_directory);need(ok,'visual:clean_reconstruction')
     for fn in rebuilt_outputs:need((dest/fn).is_file(),'visual:rebuilt:'+fn)
     if ok and (dest/'editable.svg').is_file():
      baseline_geometry=geometry_signature(dest/'editable.svg');baseline_render=render_signature(dest/'editable.svg')
      from visual_check import inspect_visual
      for ident,valid,detail in inspect_visual(dest,q):need(valid,'visual:baseline:'+ident,detail)
      if q=='Q59':artifacts(dest,exp,'visual:baseline',current_input=source)
      mutation=mutate_visual_csv(dest,q);need(bool(mutation),'visual:editable_data_located',mutation)
      if mutation:
       if q=='Q59':
        from artifact_alignment import csv_tables
        intended=csv_tables(dest,q,exp)['digitized']
        for row in intended:
         for field in ['flow','x','y']:row[field]=float(row[field])
        converted=[{**{k:r[k] for k in ['site','label','date','flow']},'flow_m3s':r['flow']*.028316846592} for r in intended]
        edited_expected={'digitized':intended,'converted':converted}
       ok=safe_run(source,dest,code,raw_cmd=command,cwd=working_directory);need(ok,'visual:edited_reconstruction')
       if ok:
        need(geometry_signature(dest/'editable.svg')!=baseline_geometry,'visual:numeric_edit_changes_geometry')
        need(render_signature(dest/'editable.svg')!=baseline_render,'visual:numeric_edit_changes_render')
        if q=='Q59':
         compare(j(dest/'result.json')['tables'],edited_expected,'visual:edited_interface')
         artifacts(dest,edited_expected,'visual:edited_native_chain',current_input=source)
         after=csv_tables(dest,q,edited_expected)['digitized'];by_key=lambda rows:{(str(r['site']),normkey('label',r['label'])):float(r['flow']) for r in rows}
         need(by_key(after)==by_key(intended),'visual:manual_csv_values_preserved')
except Exception as ex:need(False,'validation_exception',type(ex).__name__+': '+str(ex))
result={'task_id':q,'stage':stage,'technical_pass':not errors,'checks':checks,'errors':errors,'executions':executions,'counterfactual_inputs':counterfactual_inputs,'evaluation_status':'pending','strict_pass':None,'scientific_pass':None,'limitations':['independent human scientific/visual rubric pending','external collector attests checkpoint/fresh context; output alone does not prove those features']}
if any(c['id']=='validation_exception' and str(c['detail']).startswith('PermissionError:') for c in checks):
 result.update(technical_pass=None,evaluation_status='invalid',invalid_run=True,failure_category='verifier_infrastructure')
p=Path(a.result);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');(p.parent/'reward.json').write_text(json.dumps({'technical_diagnostic':int(not errors)})+'\n')
