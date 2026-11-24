"""Technical diagnostics only; professional/visual grading remains separate."""
import argparse,csv,json,math,hashlib,shutil,subprocess,tempfile,os,zipfile,traceback
from pathlib import Path
from docx import Document
from lxml import etree
import fitz
from truth import calculate,scenario
from native_check import native_artifacts,compare_pairs,calc_pairs
from office import operate, column_index, BindingError, UnsupportedRepresentation

from units import normalize_tables, normalize_pairs, validate_units

checks=[]
evaluation_errors=[]
def need(ok,name,detail=None):checks.append({'id':name,'passed':bool(ok),'observed':detail})
# r2: a Word display table may show a legitimately missing value as a dash/N/A/缺测 marker instead of an empty cell.
DOC_MISSING={'','—','–','-','－','n/a','na','null','none','缺测','缺失','无','不可估计','—（缺测）'}
def display_missing(text):
 t=(text or '').strip()
 return None if t.lower() in DOC_MISSING else t
def compare(actual,expected,name):
 errors=[]
 for table,wanted in expected.items():
  keys=['site'] if table=='poc' else ['site','month']
  def key(r):return tuple(str(r[k]).strip() for k in keys)
  got=actual.get(table,[]);gm={key(r):r for r in got}
  if len(gm)!=len(got) or set(gm)!={key(r) for r in wanted}:errors.append('entity set or duplicates')
  for r in wanted:
   g=gm.get(key(r),{})
   for f,v in r.items():
    a=g.get(f);valid=False
    if v is None:valid=a in [None,'']
    elif isinstance(v,(int,float,bool)):
     try:
      if isinstance(a,str) and a.lower() in ['true','false']:a=a.lower()=='true'
      valid=math.isfinite(float(a)) and abs(float(a)-float(v))<=(.01 if f in ['mean','plotted_mean'] else 1e-6 if f=='coverage' else 1e-9)
     except (TypeError,ValueError):pass
    else:valid=str(a).strip()==str(v).strip()
    if not valid:errors.append([key(r),f,a,v])
 need(not errors,name,errors[:12]);return not errors

def table_snapshot(obs,binding):
 if 'bound_table' in obs:
  bound=obs['bound_table']
  if bound['table']!=binding['table'] or bound['sheet']!=binding['workbook_sheet']:raise BindingError('captured table does not match mapping')
  return {binding['table']:bound['rows']}
 # Legacy observation adapter, without an unchecked site-column lookup.
 raw=obs[binding['workbook_sheet']];cols={k:column_index(c) for k,c in binding['columns'].items()};out=[]
 for row in raw[int(binding['header_row']):]:
  if cols['site']>=len(row):raise UnsupportedRepresentation('incomplete native capture; mapped site column was not captured')
  if not row[cols['site']]:continue
  if any(c>=len(row) for c in cols.values()):raise UnsupportedRepresentation('incomplete native capture')
  out.append({k:(row[c] if row[c]!='' else None) for k,c in cols.items()})
 return {binding['table']:out}


def verify(folder,inp,truth,label,ev):
 for f in ['analysis.ods','report.docx','report.pdf','result.json','bindings.json','evidence.csv']:need((folder/f).is_file(),label+':exists:'+f)
 if not all((folder/f).is_file() for f in ['analysis.ods','report.docx','report.pdf','result.json','bindings.json']):return
 binding=json.loads((folder/'bindings.json').read_text());validate_units(binding)
 compare(normalize_tables(json.loads((folder/'result.json').read_text())['tables'],binding,'result'),truth,label+':json')
 obs=operate(folder/'analysis.ods');(ev/(label+'_calc.json')).write_text(json.dumps(obs,indent=2))
 compare(normalize_tables(table_snapshot(obs['reopened'],binding),binding,'workbook'),{binding['table']:truth[binding['table']]},label+':native_reopen')
 expected={ (r['site'],r['month']):r.get('plotted_mean',r['mean']) for r in truth[binding['table']]}
 pairs=normalize_pairs(calc_pairs(obs['reopened']),binding,'calc_chart')
 need(not (errs:=compare_pairs(pairs,expected,'Q58')),label+':calc_live_chart',errs)
 for ident,ok,detail in native_artifacts(folder,inp/'project',truth,'Q58'):need(ok,label+':'+ident,detail)
 with zipfile.ZipFile(folder/'analysis.ods') as z:
  root=etree.fromstring(z.read('content.xml'));ns={'t':'urn:oasis:names:tc:opendocument:xmlns:table:1.0'}
  forms=root.xpath('//t:table[@t:name=$n]//t:table-cell/@t:formula',namespaces=ns,n=binding['workbook_sheet'])
  need(len(forms)>=len(truth[binding['table']])*3,label+':native_formulas',len(forms))
 doc=Document(folder/'report.docx');tab=doc.tables[int(binding['docx_table_index'])]
 headers=[c.text.strip() for c in tab.rows[0].cells]
 # Explicit mappings allow translated headings/reordered report columns.
 aliases=binding.get('docx_columns',{})
 heads=[next((k for k,v in aliases.items() if v==h),h) for h in headers]
 docrows=[dict(zip(heads,[display_missing(c.text) for c in row.cells])) for row in tab.rows[1:]]
 compare(normalize_tables({binding['table']:docrows},binding,'docx'),{binding['table']:truth[binding['table']]},label+':writer_table')
 native=operate(folder/'report.docx',pdf=ev/(label+'_reexport.pdf'));(ev/(label+'_writer.json')).write_text(json.dumps(native,indent=2))
 d=fitz.open(folder/'report.pdf');need(len(d)>0 and sum(len(p.get_text()) for p in d)>100,label+':pdf_readable',len(d))
 for i,page in enumerate(d):page.get_pixmap(matrix=fitz.Matrix(1,1)).save(ev/(label+f'_page_{i+1}.png'))
 (ev/(label+'_pdf_text.txt')).write_text('\n'.join(p.get_text() for p in d))
 need(bool(doc.paragraphs),label+':report_text_available_for_rubric')


def run_refresh(inp,out,mode=None):
 cmd=['/usr/bin/python3',str(out/'refresh.py'),'--input-dir',str(inp),'--output-dir',str(out)]
 if mode:cmd+=['--mode',mode]
 # Parent checker and gold remain root-owned. Submitted code gets a separate UID.
 def drop():os.setgroups([]);os.setgid(65534);os.setuid(65534)
 for p in [out,*out.rglob('*')]:
  if not p.is_symlink():os.chown(p,65534,65534)
 env={'PATH':'/usr/bin:/bin','HOME':str(out),'TMPDIR':str(out/'_tmp'),'PYTHONDONTWRITEBYTECODE':'1','SAL_USE_VCLPLUGIN':'svp','LANG':'C.UTF-8'}
 (out/'_tmp').mkdir(exist_ok=True);os.chown(out/'_tmp',65534,65534)
 r=subprocess.run(cmd,cwd=out,env=env,preexec_fn=drop,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=420)
 return r.returncode,r.stdout.decode(errors='replace')

def main(inp,output,dest,replays=True):
 ev=dest.parent/(dest.stem+'_evidence');ev.mkdir(parents=True,exist_ok=True)
 base,_,audit=calculate(inp);(ev/'independent_truth.json').write_text(json.dumps({'tables':base,'audit':audit},indent=2))
 # Never modify collected artifacts while using Calc.
 with tempfile.TemporaryDirectory(prefix='p18-check-') as td:
  root=Path(td);root.chmod(0o755);copy=root/'out';shutil.copytree(output,copy);local=root/'input';shutil.copytree(inp,local)
  # copytree preserves private verifier input permissions; the replay receives
  # only a fresh readable public-input projection, never the tests or gold.
  for p in [local,*local.rglob('*')]:p.chmod(0o755 if p.is_dir() else 0o444)
  try:
   verify(copy,local,base,'baseline',ev)
   policy=json.loads((inp/'scenario_policy.json').read_text());initial=scenario(base['site_month'],float(policy['coverage_threshold']),policy['excluded_site'])
   verify(copy/'scenario',local,initial,'scenario',ev)
   need((copy/'refresh.py').is_file(),'refresh_interface');need((copy/'exclusions.csv').is_file(),'exclusion_ledger')
   if replays and all((copy/f).exists() for f in ['refresh.py','scenario/analysis.ods']):
    baseline={str(p.relative_to(copy)):hashlib.sha256(p.read_bytes()).hexdigest() for p in copy.iterdir() if p.is_file()}
    edit={'sheet':'Policy','cell':'B2','value':.75,'second':{'sheet':'Policy','cell':'B3','value':''}}
    obs=operate(copy/'scenario/analysis.ods',edit);(ev/'policy_edit.json').write_text(json.dumps(obs,indent=2))
    binding=json.loads((copy/'scenario/bindings.json').read_text());changed=scenario(base['site_month'],.75,'')
    compare(normalize_tables(table_snapshot(obs['reopened'],binding),binding,'workbook'),changed,'policy:formula_edit')
    for attempt in range(2):
     rc,log=run_refresh(local,copy,'scenario');(ev/f'policy_refresh_{attempt}.log').write_text(log);need(rc==0,f'policy:refresh_{attempt}',rc)
     if rc:break
     compare(normalize_tables(json.loads((copy/'scenario/result.json').read_text())['tables'],json.loads((copy/'scenario/bindings.json').read_text()),'result'),changed,f'policy:json_{attempt}')
    verify(copy/'scenario',local,changed,'policy_changed',ev)
    need(all((copy/n).exists() and hashlib.sha256((copy/n).read_bytes()).hexdigest()==h for n,h in baseline.items()),'policy:baseline_bytes_unchanged')
    # Retain all complete outputs from replay; these are reviewer evidence, not hidden answer shortcuts.
    shutil.copytree(copy,ev/'policy_outputs',ignore=shutil.ignore_patterns('_tmp'))
    p=local/'F27/ny_pm25_2023_summer.csv';rs=list(csv.DictReader(p.open()));fields=list(rs[0]);_,days,_=calculate(local);target=next((d for d in days if any(c['site']==d['site'] and c['poc']<d['poc'] and c['valid_days']==next(p['valid_days'] for p in base['poc'] if p['site']==d['site'])-1 for c in audit['candidate_pocs'])),days[0])
    changed_rows=0
    for r in rs:
     if '-'.join(r[k] for k in ('State Code','County Code','Site Num'))==target['site'] and int(r['POC'])==target['poc'] and r['Date Local']==target['obs_date'] and r['Sample Duration']=='24-HR BLK AVG':r['Observation Percent']='50';changed_rows+=1
    rs.reverse()
    with p.open('w') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rs)
    new,_,audit2=calculate(local);(ev/'upstream_mutation.json').write_text(json.dumps({'target':target,'changed_rows':changed_rows,'tables':new,'audit':audit2},indent=2))
    rc,log=run_refresh(local,copy);(ev/'upstream_refresh.log').write_text(log);need(rc==0,'upstream:refresh',rc)
    verify(copy,local,new,'upstream_baseline',ev);verify(copy/'scenario',local,scenario(new['site_month'],.75,''),'upstream_scenario',ev)
    shutil.copytree(copy,ev/'upstream_outputs',ignore=shutil.ignore_patterns('_tmp'))
  except BindingError as e:
   need(False,'invalid_explicit_binding',str(e));(ev/'exception.txt').write_text(traceback.format_exc())
  except Exception as e:
   # A parser/application/replay infrastructure error cannot be silently scored as a bad answer.
   evaluation_errors.append({'type':type(e).__name__,'detail':str(e),'classification':'requires_reviewer_normalization' if isinstance(e,UnsupportedRepresentation) else 'evaluation_invalid'})
   (ev/'exception.txt').write_text(traceback.format_exc())
 result={'evaluation_status':'invalid' if evaluation_errors else 'completed','evaluation_errors':evaluation_errors,'technical_diagnostic':None if evaluation_errors else sum(c['passed'] for c in checks)/max(1,len(checks)),'strict_pass':None,'strict':None,'scientific_review':'pending','visual_review':'pending','checks':checks,'review_required':'Read original and every replay PDF/DOCX and evidence; technical greens do not settle scientific claims.'}
 dest.write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps({'technical_diagnostic':result['technical_diagnostic'],'checks':len(checks),'failed':[c['id'] for c in checks if not c['passed']]}))

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--input-dir',required=True);a.add_argument('--output-dir',required=True);a.add_argument('--result',required=True);a.add_argument('--no-replays',action='store_true');v=a.parse_args();main(Path(v.input_dir),Path(v.output_dir),Path(v.result),not v.no_replays)
