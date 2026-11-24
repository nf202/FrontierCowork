import argparse,csv,json,math,os,re,shutil,subprocess,tempfile,zipfile,hashlib
from pathlib import Path
from decimal import Decimal
from docx import Document
from gold import extract,derive,R,Y
from semantic_keys import canonical_field
from native_check import native_artifacts,observed_categories,compare_pairs,expected_map,chart_pairs
from probe_selection import selected_regions
from representation import UnsupportedRepresentation
P=argparse.ArgumentParser();P.add_argument('--submission',required=True);P.add_argument('--input-dir',required=True);P.add_argument('--result',required=True);P.add_argument('--no-replay',action='store_true');a=P.parse_args()
F=Path(a.submission).resolve();I=Path(a.input_dir).resolve();result=Path(a.result).resolve();result.parent.mkdir(parents=True,exist_ok=True);T=Path(__file__).parent
checks=[]
def need(k,ok,detail=None):checks.append({'id':k,'passed':None if ok is None else bool(ok),'observed':detail})
def chart_observation(path,label):
 d=load(path)
 if d.get('status')=='UnsupportedRepresentation':
  need(label+':representation',None,d);return None
 return d
def load(p):return json.loads(Path(p).read_text())
def key(r,fields):return tuple(canonical_field(k,r[k]) for k in fields)
def eq(x,y,display=False):
 if y is None:return x is None or str(x).strip().lower() in ['', 'np','na','n/a','null','none','unavailable','—']
 if isinstance(y,bool):return str(x).strip().lower() in (['true','yes','1','1.0','是'] if y else ['false','no','0','0.0','否'])
 try:
  sx=str(x).replace(',','').strip();v=float(sx);tol=1e-4
  if display:tol=max(tol,min(.500001,.500001*10**Decimal(sx).as_tuple().exponent))
  return math.isfinite(v) and abs(v-float(y))<=tol
 except Exception:return x==y

def compare(actual,wanted,table,display=False,columns=None):
 fields=['region','year'] if table=='rates' else ['year'] if table=='aggregate' else ['region'];bad=[]
 try:
  indexed={key(r,fields):r for r in actual}
  if len(indexed)!=len(actual):bad.append('duplicates')
  target={key(r,fields):r for r in wanted}
  if set(indexed)!=set(target):bad.append('entity_set')
  for k,w in target.items():
   for f,v in w.items():
    if f in fields or columns and f not in columns:continue
    if f not in indexed.get(k,{}) or not eq(indexed[k][f],v,display):bad.append(str(k)+':'+f)
 except Exception as e:bad.append(type(e).__name__+': '+str(e))
 return bad

def run_probe(folder,name,mode='capture'):
 target=result.parent/(name+'.json');log=result.parent/(name+'.log')
 cmd=['/usr/bin/python3',str(T/'extension_probe.py'),'--folder',str(folder),'--mode',mode,'--result',str(target)]
 with log.open('w') as f:p=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=120)
 need(name+':native_open',p.returncode==0,{'exit_code':p.returncode,'evidence':target.name})
 return load(target) if p.returncode==0 else None

def truth_from(probe):
 rows=[r['values'] for r in probe['source']]
 for r in rows:
  r['region']=canonical_field('region',r['region']);r['year']=canonical_field('year',r['year'])
 inc=sorted(selected_regions([r['values'] for r in probe['tables']['selection']]))
 return derive(rows,inc),inc

def docx_heads(headers,mapping):
 """r2: docx_columns may be {display header: field} (original), {field: 0-based column index} or {field: display header}."""
 heads=list(headers);mapping=mapping or {}
 isidx=lambda v:not isinstance(v,bool) and (isinstance(v,int) or (isinstance(v,str) and v.strip().isdigit()))
 if mapping and all(isidx(v) for v in mapping.values()):
  for field,v in mapping.items():
   if 0<=int(v)<len(heads):heads[int(v)]=field
 elif any(h in mapping for h in headers):
  heads=[mapping.get(h,h) for h in headers]
 else:
  for field,v in mapping.items():
   if v in headers:heads[headers.index(v)]=field
 return heads

def check_doc(folder,truth,b,label):
 d=Document(folder/'report.docx')
 for table,spec,cols in [('rates',b,['region','year','fee_per_kl','expenditure_per_household']),('cost_bridge',b['extension_tables']['cost_bridge'],['region','is_included','fee_effect_m','volume_effect_m','total_change_m'])]:
  t=d.tables[spec['docx_table_index']];heads=docx_heads([c.text for c in t.rows[0].cells],spec.get('docx_columns',{}));data=[dict(zip(heads,[c.text for c in row.cells])) for row in t.rows[1:]]
  errors=compare(data,truth[table],table,True,cols);need(label+':docx_'+table,not errors,errors)
 # Only evidence export here; professional assertions are adjudicated against public anchors, not keywords.
 text='\n'.join(p.text for p in d.paragraphs);(result.parent/(label+'_narrative.txt')).write_text(text)
 try:
  import fitz
  pdf=fitz.open(folder/'report.pdf');need(label+':pdf_open',len(pdf)>0,{'pages':len(pdf)})
  texts=[]
  for n,page in enumerate(pdf):
   texts.append(page.get_text());page.get_pixmap(matrix=fitz.Matrix(1,1)).save(str(result.parent/(label+f'_page_{n+1}.png')))
  (result.parent/(label+'_pdf.txt')).write_text('\n'.join(texts));pdf.close()
 except Exception as e:need(label+':pdf_open',False,str(e))

def inspect(folder,truth,inc,label,probe=None):
 try:
  b=load(folder/'bindings.json');tables=load(folder/'result.json')['tables']
  for table in ['rates','aggregate','cost_bridge']:
   errors=compare(tables.get(table,[]),truth[table],table);need(label+':json_'+table,not errors,errors)
  for table in ['rates','cost_bridge']:
   errors=compare(list(csv.DictReader((folder/(table+'.csv')).open())),truth[table],table);need(label+':csv_'+table,not errors,errors)
  probe=probe or run_probe(folder,label+'_reopen')
  if probe:
   for table in ['rates','aggregate','cost_bridge']:
    errors=compare([r['values'] for r in probe['after']['tables'][table]],truth[table],table);need(label+':calc_'+table,not errors,errors)
   fields={'rates':['fee_per_kl','expenditure_per_household'],'cost_bridge':['fee_effect_m','volume_effect_m','total_change_m']}
   for name,fs in fields.items():need(label+':native_formulas_'+name,all(str(probe['after']['formulas'][name][f]).startswith('=') for f in fs),probe['after']['formulas'][name])
  selected={'rates':[r for r in truth['rates'] if r['region'] in inc]}
  for k,ok,detail in native_artifacts(folder,I/'project',selected,'Q64'):need(label+':'+k,ok,detail)
  check_doc(folder,truth,b,label)
  if label!='baseline':
   chart_path=result.parent/(label+'_chart.json')
   with (result.parent/(label+'_chart.log')).open('w') as log:proc=subprocess.run(['/usr/bin/python3',str(T/'native_probe.py'),'--folder',str(folder),'--result',str(chart_path)],stdout=log,stderr=subprocess.STDOUT,timeout=120)
   need(label+':chart_reopen',proc.returncode==0)
   if proc.returncode==0:
    observation=chart_observation(chart_path,label)
    if observation:
     check_chart(observation,truth,inc,label)
 except UnsupportedRepresentation as e:need(label+':representation',None,str(e))
 except Exception as e:need(label+':inspect',False,type(e).__name__+': '+str(e))

def check_chart(observed,truth,inc,label):
 # Independent truth remains rooted in public inputs/current replay Source.
 selected=lambda table:{'rates':[r for r in table['rates'] if r['region'] in inc]}
 wanted=expected_map(selected(truth),'Q64')
 errors=compare_pairs(chart_pairs(observed['baseline']),wanted,'Q64')
 need(label+':chart_baseline_pairs',not errors,errors)
 edit=observed['edit'];source=[dict(r) for r in truth['rates']]
 target=next(r for r in source if (r['region'],r['year'])==(edit['region'],edit['year']))
 valid=edit['field']=='expenditure_m' and eq(edit['old'],target['expenditure_m']) and eq(edit['new'],target['expenditure_m']+10.)
 need(label+':chart_source_edit',valid,edit)
 target['expenditure_m']+=10.
 wanted=expected_map(selected(derive(source,inc)),'Q64')
 for phase in ['edited','reopened']:
  errors=compare_pairs(chart_pairs(observed[phase]),wanted,'Q64')
  need(label+':chart_live_'+phase,valid and not errors,{'errors':errors,'tolerance_per_entity':1e-4,'expected':[dict(region=k[0],year=k[1],fee_per_kl=v) for k,v in wanted.items()]})

def drop():
 os.setgroups([]);os.setgid(65534);os.setuid(65534)

def refresh(src,dest,name):
 dest.mkdir(exist_ok=True)
 for root in [src,dest]:
  for p in [root,*root.rglob('*')]:
   os.chown(p,65534,65534)
   if p.is_dir():p.chmod(0o755)
   else:p.chmod(0o644)
 cmd=['/usr/bin/python3',str(src/'refresh.py'),'--input-dir',str(src),'--output-dir',str(dest),'--mode','workbook']
 with (result.parent/(name+'.log')).open('w') as f:
  p=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=180,preexec_fn=drop if os.getuid()==0 else None,env={'PATH':'/usr/bin:/bin','HOME':'/tmp','PYTHONDONTWRITEBYTECODE':'1','LANG':'C.UTF-8'})
 need(name+':refresh_exit',p.returncode==0,p.returncode);return p.returncode==0

def digests(folder):return {str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.rglob('*') if p.is_file()}

try:
 for name in ['analysis.ods','report.docx','report.pdf','rates.csv','cost_bridge.csv','evidence.csv','result.json','bindings.json','pipeline.py','refresh.py','README.md']:need('file:'+name,(F/name).is_file())
 if all(c['passed'] for c in checks):
  scope=load(I/'analysis_scope.json')['included_regions'];truth=derive(extract(I),scope)
  inspect(F,truth,scope,'baseline')
  # Edit public Source input and verify all chart entities before/after save and reopen.
  chart_path=result.parent/'chart_native.json'
  with (result.parent/'chart_native.log').open('w') as f:p=subprocess.run(['/usr/bin/python3',str(T/'native_probe.py'),'--folder',str(F),'--result',str(chart_path)],stdout=f,stderr=subprocess.STDOUT,timeout=120)
  need('chart_native_probe',p.returncode==0,p.returncode)
  if p.returncode==0:
   observed=chart_observation(chart_path,'baseline')
   if observed:
    check_chart(observed,truth,scope,'baseline')
  if not a.no_replay:
   replay=result.parent/'replays';replay.mkdir(exist_ok=True);replay.chmod(0o755)
   # /tests and results are root-only while submitted code executes with an unprivileged UID.
   # Replays live outside private evidence so the child cannot read gold or observations.
   with tempfile.TemporaryDirectory(prefix='p27-replay-') as tmp:
    root=Path(tmp);root.chmod(0o755);current=root/'current';shutil.copytree(F,current);expected_notes=[]
    for step,mode in enumerate(['edit-expenditure','edit-selection','edit-missing'],1):
     name='replay'+str(step);p=run_probe(current,name+'_edit',mode)
     if not p:break
     wanted,inc=truth_from(p['after']);expected_notes.extend(p['after']['notes'])
     for table in ['rates','aggregate','cost_bridge']:
      errors=compare([r['values'] for r in p['after']['tables'][table]],wanted[table],table);need(name+':immediate_formulas_'+table,not errors,errors)
     target=current if step==1 else root/('updated'+str(step));before=digests(current)
     if not refresh(current,target,name):break
     if step>1:need(name+':input_unchanged',before==digests(current))
     inspect(target,wanted,inc,name)
     cap=run_probe(target,name+'_final_capture')
     if cap:need(name+':notes_retained',set(expected_notes)<=set(cap['after']['notes']))
     shutil.copytree(target,replay/name);current=target
except UnsupportedRepresentation as e:need('representation',None,str(e))
except Exception as e:need('verifier_exception',False,type(e).__name__+': '+str(e))
decided=[c for c in checks if c['passed'] is not None]
score=sum(c['passed'] for c in decided)/len(decided) if decided else None
report={'task_id':'P27','technical_diagnostic':score,'strict':None,'representation_review':'pending_semantic_review' if len(decided)!=len(checks) else 'not_required','scientific_review':'pending_independent_review','visual_review':'pending_independent_review','checks':checks,'note':'No technical score constitutes business acceptance. UnsupportedRepresentation is undecided, never a pass or technical failure. Review every replay narrative and chart, including uncertainty, against public anchors.'}
result.write_text(json.dumps(report,ensure_ascii=False,indent=2));(result.parent/'reward.json').write_text(json.dumps({'technical_diagnostic':score}));print(json.dumps({'technical_diagnostic':score,'checks':len(checks),'undecided':[x['id'] for x in checks if x['passed'] is None],'failed':[x['id'] for x in checks if x['passed'] is False]}))
