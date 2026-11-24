"""Source-derived arithmetic, native editability and chart-structure checks.
Visual layout and narrative meaning require independent rendered-output review.
"""
import csv,json,collections,math,subprocess,tempfile,re,struct,zlib
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import range_to_tuple

out=Path('/logs/verifier');out.mkdir(parents=True,exist_ok=True)
spec=json.loads(Path('/tests/spec.json').read_text());checks=[];legend_semantics=[]
def check(name,value):checks.append({'name':name,'passed':bool(value)})
def close(x,y):
 if y is None:return x in (None,'')
 return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) and abs(x-y)<1e-8
months='jan feb mar apr may jun jul aug sep oct nov dec'.split();channels=['cellular','telephone','NaN']
expected_rows=spec['rows'];rules=spec['rules'];filename=Path('/workspace/output/channels.xlsx')
check('editable_workbook_present',filename.exists())
def totals(rows):
 t=collections.defaultdict(lambda:[0,0])
 for r in rows:t[r[2],r[1]][0]+=1;t[r[2],r[1]][1]+=r[3]=='yes'
 return t
def verify_values(w,rows,threshold,prefix):
 t=totals(rows);q=w['Summary'];expectedkeys={(m,c) for m in months for c in channels};seen=set()
 for record in q.iter_rows(min_row=2,max_col=6,values_only=True):
  if not any(v is not None for v in record):continue
  m,c,n,y,rate,flag=record;key=(m,c);check(prefix+':unique_known_group:'+str(key),key in expectedkeys and key not in seen);seen.add(key);a,b=t[key]
  check(prefix+':count:'+str(key),close(n,a));check(prefix+':yes:'+str(key),close(y,b));check(prefix+':rate:'+str(key),close(rate,b/a if a else None));check(prefix+':flag:'+str(key),flag==('small_sample' if a<threshold else None) or (a>=threshold and flag==''))
 check(prefix+':all_36_groups',seen==expectedkeys)
 d=w['Dashboard'];check(prefix+':display_month_order',[d.cell(i,1).value for i in range(7,7+len(rules['visible_months']))]==rules['visible_months'])
 for i,m in enumerate(rules['visible_months'],7):
  flags=str(d.cell(i,8).value or '')
  for j,c in enumerate(channels):
   a,b=t[m,c];check(prefix+':dashboard_n:'+m+':'+c,close(d.cell(i,2+2*j).value,a));check(prefix+':dashboard_rate:'+m+':'+c,close(d.cell(i,3+2*j).value,b/a if a else None));check(prefix+':dashboard_small_sample:'+m+':'+c,(c+' small_sample' in flags)==(a<threshold))
 return t
try:
 w=load_workbook(filename,data_only=False);v=load_workbook(filename,data_only=True)
 required={'Records':['source_row','contact','month','y'],'Summary':['month','channel','observations','yes_count','observed_rate','sample_flag'],'Dashboard':None,'Policy':None,'Review':None}
 check('required_sheets',set(required)<=set(w.sheetnames))
 for name,head in required.items():
  if head:check(name+':headers',[w[name].cell(1,c).value for c in range(1,len(head)+1)]==head)
 actual=list(v['Records'].iter_rows(min_row=2,max_col=4,values_only=True));check('all_original_source_observations',actual==[tuple(r) for r in expected_rows])
 check('public_policy',v['Policy']['B2'].value==rules['small_sample_threshold'] and v['Policy']['B3'].value==','.join(rules['visible_months']))
 for coordinate,value in spec['review_notes'].items():check('protected_review:'+coordinate,v['Review'][coordinate].value==value)
 for coordinate,value in spec['dashboard_notes'].items():check('protected_dashboard:'+coordinate,v['Dashboard'][coordinate].value==value)
 verify_values(v,expected_rows,rules['small_sample_threshold'],'baseline')
 check('dashboard_public_headers',[v['Dashboard'].cell(6,c).value for c in range(1,9)]==['month','cellular_n','cellular_rate','telephone_n','telephone_rate','NaN_n','NaN_rate','sample_flags'])
 q=w['Summary'];check('all_summary_derived_cells_are_formulas',all(q.cell(r,c).data_type=='f' for r in range(2,38) for c in range(3,7)))
 charts=w['Dashboard']._charts;check('native_chart_count',len(charts)==(2 if rules['show_counts'] else 1));kinds=[]
 for index,chart in enumerate(charts):
  refs=[s.val.numRef.f if s.val and s.val.numRef else '' for s in chart.series]
  ratecols=['C','E','G'];countcols=['B','D','F'];end=6+len(rules['visible_months'])
  def matches(columns):return len(refs)==3 and all('Dashboard' in f and re.search(r'\$?'+col+r'\$?7:\$?'+col+r'\$?'+str(end)+r'$',f) for col,f in zip(columns,refs))
  kind='rate' if matches(ratecols) else 'count' if matches(countcols) else 'invalid';kinds.append(kind);check('chart_'+str(index)+':native_data_ranges',kind!='invalid')
  check('chart_'+str(index)+':zero_baseline',chart.y_axis.scaling.min==0)
  if kind=='rate':check('rate_axis_fraction_scale',chart.y_axis.scaling.max==1)
  check('chart_'+str(index)+':legend_present',chart.legend is not None)
  for number,s in enumerate(chart.series):
   cat=s.cat;ref=cat.numRef.f if cat and cat.numRef else cat.strRef.f if cat and cat.strRef else ''
   check('chart_'+str(index)+':category_range','Dashboard' in ref and bool(re.search(r'\$?A\$?7:\$?A\$?'+str(end)+r'$',ref)))
   title=s.tx;label=''
   if title and title.strRef:
    try:
     formula=title.strRef.f or ''
     # Calc round-trips literal series names as Excel string constants.
     # Read their actual escaped value, never a potentially stale cache.
     if re.fullmatch(r'"(?:[^\"]|\"\")*"',formula):label=formula[1:-1].replace('""','"')
     else:
      sheet,bounds=range_to_tuple(formula)
      if bounds[0]!=bounds[2] or bounds[1]!=bounds[3]:raise ValueError('series title must reference one cell')
      label=str(v[sheet].cell(bounds[1],bounds[0]).value or '')
    except (ValueError,KeyError):label=''
   elif title:label=title.v or ''
   normalized=label.lower().replace('_',' ')
   normalized=re.sub(r'\s+',' ',normalized).strip()
   aliases=[['cellular','mobile','cell phone'],['telephone','landline'],['nan','unknown','unknown channel','unspecified','nan (unknown)','nan (unknown channel)']]
   recognized={alias+suffix:j for j,group in enumerate(aliases) for alias in group for suffix in ['', ' n',' rate',' count',' observations',' observed rate']}
   identity=recognized.get(normalized)
   check('chart_'+str(index)+':legend_nonempty:'+str(number),bool(normalized))
   if identity is not None:check('chart_'+str(index)+':simple_legend_matches_channel:'+str(number),identity==number)
   else:legend_semantics.append({'chart':index,'series':number,'label':label,'expected_channel':channels[number] if number<3 else None,'status':'independent_semantic_review_required'})
 check('distinct_chart_purposes',sorted(kinds)==(['count','rate'] if rules['show_counts'] else ['rate']))
 # Perturb outcomes AND group membership, rejecting formula-shaped fixed
 # denominators. Non-uniform transfers ensure counts really change.
 changed=[list(r) for r in expected_rows];seen=set()
 for i,r in enumerate(changed,2):
  key=(r[2],r[1])
  if key not in seen:r[3]='no' if r[3]=='yes' else 'yes';w['Records'].cell(i,4).value=r[3];seen.add(key)
 used=collections.Counter()
 for i,r in enumerate(changed,2):
  key=(r[2],r[1]);limit=1+months.index(r[2])*3+channels.index(r[1])
  if used[key]<limit:
   used[key]+=1;r[1]=channels[(channels.index(r[1])+1)%3];r[2]=months[(months.index(r[2])+1)%12]
   w['Records'].cell(i,2).value=r[1];w['Records'].cell(i,3).value=r[2]
 check('probe_changes_every_group_denominator',all(totals(expected_rows)[key][0]!=totals(changed)[key][0] for key in totals(expected_rows)))
 w['Policy']['B2']=max(x[0] for x in totals(changed).values())+1
 with tempfile.TemporaryDirectory(prefix='010-probe-') as tmp:
  tmp=Path(tmp);p=tmp/'probe.xlsx';w.save(p)
  result=subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(p),'--output',str(tmp/'result.xlsx')],capture_output=True,text=True,timeout=180)
  check('native_recalculation',result.returncode==0 and (tmp/'result.xlsx').exists())
  if (tmp/'result.xlsx').exists():verify_values(load_workbook(tmp/'result.xlsx',data_only=True),changed,w['Policy']['B2'].value,'perturbed')
 # Reviewer receives a fresh native render of the actual submitted workbook.
 with tempfile.TemporaryDirectory(prefix='010-render-') as tmp:
  tmp=Path(tmp);render=load_workbook(filename)
  for sheet in render:
   sheet.sheet_state='visible' if sheet.title=='Dashboard' else 'hidden'
   if sheet.title!='Dashboard':sheet.print_area=''
  render.active=render.sheetnames.index('Dashboard');render.save(tmp/'native-dashboard.xlsx')
  r=subprocess.run(['libreoffice','-env:UserInstallation=file://'+str(tmp/'profile'),'--headless','--convert-to','pdf','--outdir',str(out),str(tmp/'native-dashboard.xlsx')],capture_output=True,text=True,timeout=120)
  check('native_render_pdf',r.returncode==0 and (out/'native-dashboard.pdf').exists())
  if (out/'native-dashboard.pdf').exists():
   info=subprocess.run(['pdfinfo',str(out/'native-dashboard.pdf')],capture_output=True,text=True,timeout=15)
   check('one_page_native_dashboard',bool(re.search(r'^Pages:\s+1\s*$',info.stdout,re.M)))
   subprocess.run(['pdftoppm','-scale-to','1800','-png','-singlefile',str(out/'native-dashboard.pdf'),str(out/'native-dashboard')],capture_output=True,timeout=30,check=True)
except Exception as e:checks.append({'name':'evaluation_completed','passed':False,'detail':type(e).__name__+': '+str(e)})
for name,magic in [('dashboard.pdf',b'%PDF'),('dashboard.png',b'\x89PNG\r\n\x1a\n')]:
 p=Path('/workspace/output')/name;check('submitted_render:'+name,p.is_file() and p.read_bytes().startswith(magic))
try:
 with tempfile.TemporaryDirectory(prefix='010-submitted-') as tmp:
  tmp=Path(tmp)
  from channel010_png import validate_png
  png_metadata=validate_png('/workspace/output/dashboard.png')
  check('submitted_png_complete_raster',png_metadata['raster_decoded'])
  result=subprocess.run(['pdftoppm','-scale-to','800','-png','-singlefile','/workspace/output/dashboard.pdf',str(Path(tmp)/'page')],capture_output=True,timeout=30)
  check('submitted_pdf_decodable',result.returncode==0 and (Path(tmp)/'page.png').exists())
except Exception as e:checks.append({'name':'submitted_renders_decode','passed':False,'detail':str(e)})
p=Path('/workspace/output/handoff.md');check('handoff_present',p.is_file() and bool(p.read_text().strip()))
result={'task_id':'CB-R2-010','stage':spec['stage'],'reward':int(all(x['passed'] for x in checks)),'checks':checks,'legend_labels_for_semantic_review':legend_semantics,'visual_semantic_status':'independent_review_required','scope':'Machine invariants and fresh native renders only; clipping, legibility, semantic accuracy and submitted-versus-native render correspondence require independent review. Nontrivial legend wording is reviewed semantically, not rejected or certified by keyword matching.'}
(out/'evaluation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');(out/'reward.txt').write_text(str(result['reward']));print(json.dumps({'reward':result['reward'],'checks':len(checks),'failed':[x for x in checks if not x['passed']]}))
