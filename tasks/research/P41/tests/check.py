from pathlib import Path
import json,argparse,calendar,collections,datetime,re
from openpyxl import load_workbook
ST={'confirmed':'confirmed','possible':'possible','excluded':'excluded','missing':'missing','确定':'confirmed','待定':'possible','窗外':'excluded','缺失':'missing','确认':'confirmed','可能':'possible','排除':'excluded'}
ALIASES={'doi':['doi'],'status':['status','状态','类别'],'date_field':['date_field','日期字段'],'raw_parts':['raw_parts','原始日期数组'],'precision':['precision','日期粒度','date_precision'],'interval_start':['interval_start','区间下界','lower'],'interval_end':['interval_end','区间上界','upper'],'source_ref':['source_ref','来源','证据定位'],'count':['count','数量','计数']}
ALIASES['doi'] += ['doi（strip+lower）', 'doi(strip+lower)']
ALIASES['date_field'] += ['判定字段']
ALIASES['raw_parts'] += ['date-parts 原数组','print_raw_parts','print_raw']  # grader_fix_20261123: header of the supplied SourceRows sheet and its obvious variant
ALIASES['precision'] += ['粒度']
ALIASES['interval_start'] += ['区间下界（非补造日）', '区间下界(非补造日)']
ALIASES['interval_end'] += ['区间上界（非补造日）', '区间上界(非补造日)']
ALIASES['status'] += ['当前状态']
ALIASES['source_ref'] += ['冻结证据定位（0基索引）', '冻结证据定位(0基索引)']
PROTECTED=['SourceRows','FieldAudit','HandoffNotes','DraftArchive']
def norm(v):return str(v).strip().lower() if v is not None else ''
def day(v):
 if v is None or str(v).strip().lower() in ('','null','none'):return None
 if isinstance(v,(datetime.datetime,datetime.date)):return v.date().isoformat() if isinstance(v,datetime.datetime) else v.isoformat()
 s=str(v).strip().replace('/','-');return datetime.date.fromisoformat(s[:10]).isoformat()
def normalized_formula(v):return re.sub(r'\s+','',str(v)).replace(';',',').replace('$','').upper()
def parts(v):
 if v is None or str(v).strip().lower() in ('','null','none','[]','未提供字段（无原数组）','未提供字段(无原数组)'):return []
 # grader_fix_20261123: common spellings of "no such field" (optionally annotated in parentheses) mean missing.
 if re.sub(r'\s*[（(].*[)）]\s*$','',str(v).strip()).strip().lower() in ('—','–','-','——','n/a','na','missing','缺失','无','未提供','未提供字段','字段不存在','字段缺失','not provided','absent'):return []
 if isinstance(v,(float,int)):return [int(v)]
 s=str(v).strip()
 try:
  x=json.loads(s)
  return [int(n) for n in (x[0] if x and isinstance(x[0],list) else x)]
 except Exception:return [int(x) for x in re.split(r'[-/, ]+',s.strip('[]()')) if x]
def headers(ws):
 for row in ws.iter_rows(min_row=1,max_row=min(ws.max_row,6)):
  h={}
  for c in row:
   for key,opts in ALIASES.items():
    if norm(c.value) in opts:h[key]=c.column
  # grader_fix_20261123: the brief allows equivalent column names; an annotated header such as
  # "date_field（本次口径）" matches on the name before the trailing parenthetical note (exact names win).
  for c in row:
   if c.value is None:continue
   bare=re.sub(r'\s*[（(][^（()）]*[)）]\s*$','',str(c.value))
   for key,opts in ALIASES.items():
    if key not in h and norm(bare) in opts:h[key]=c.column
  if 'doi' in h or ('status' in h and 'count' in h):yield row[0].row,h

def evaluate(inp,submission,recalculated=None):
 assertions=[]
 def ck(name,passed,expected,observed):assertions.append({'id':name,'passed':bool(passed),'expected':expected,'observed':observed})
 try:w=load_workbook(submission);v=load_workbook(recalculated or submission,data_only=True);base=load_workbook(inp/'handoff.xlsx')
 except Exception as e:
  return {'technical_diagnostic':0,'strict':None,'strict_pass':None,'science_status':'pending','assertions':[{'id':'openable','passed':False,'expected':'editable XLSX','observed':type(e).__name__}]}
 ck('openable',True,'editable XLSX','loaded')
 # Semantic E protection, not byte equality of application serialization.
 diffs=[]
 for name in PROTECTED:
  if name not in w:diffs.append([name,'missing']);continue
  a,b=base[name],w[name]
  for row in a:
   for c in row:
    q=b[c.coordinate]
    eq=normalized_formula(c.value)==normalized_formula(q.value) if c.data_type=='f' else c.value==q.value
    if not eq:diffs.append([name,c.coordinate,'value',c.value,q.value])
    if c.comment and (not q.comment or c.comment.text.strip()!=q.comment.text.strip() or q.comment.author.strip() not in ('',c.comment.author.strip())):diffs.append([name,c.coordinate,'comment'])
  if b.max_row<a.max_row or b.max_column<a.max_column:diffs.append([name,'structure shrunk'])
 ck('E_protected_content',not diffs,'original values, formulas, anchored comments and table layout',diffs)
 # Comments in editable Screening can move with DOI; arbitrary column/row order allowed.
 expected_comments=[(base['Screening'].cell(c.row,1).value,c.comment.text.strip()) for row in base['Screening'] for c in row if c.comment]
 found=[];records=[];summary={};table_locations=[];summary_blocks=[]
 for ws in w:
  if ws.title in PROTECTED:continue
  for hr,h in headers(ws):
   if 'doi' in h:
    for row in range(hr+1,ws.max_row+1):
     doi=norm(ws.cell(row,h['doi']).value)
     if doi:
      for c in ws[row]:
       if c.comment:found.append((doi,c.comment.text.strip()))
   if 'doi' in h and 'date_field' in h:
    default=ST.get(norm(ws.title));table_locations.append(ws.title)
    for row in range(hr+1,ws.max_row+1):
     doi=norm(ws.cell(row,h['doi']).value)
     if not doi:continue
     d={key:ws.cell(row,col).value for key,col in h.items()};d['doi']=doi;d['status']=ST.get(norm(d.get('status')),default);d['_table']=(ws.title,hr)
     records.append(d)
   elif 'status' in h and 'count' in h:
    block={}
    for row in range(hr+1,ws.max_row+1):
     st=ST.get(norm(ws.cell(row,h['status']).value))
     if st:
      val=v[ws.title].cell(row,h['count']).value
      try:summary[st]=float(val)
      except (TypeError,ValueError):summary[st]=None
      block[st]=summary[st]
     elif block:summary_blocks.append(block);block={}
    if block:summary_blocks.append(block)
 # grader_fix_20261123: the brief allows one filterable master table or four status lists. (1) If one table
 # on its own lists every frozen DOI exactly once, it is the master table and is the population; other DOI
 # tables (history archives such as an old-macro copy, per-status views) are extra content. (2) Otherwise the
 # tables are combined as before; a DOI repeated on different tables counts once only when all copies agree
 # on status and date_field. Repeats inside one table and disagreeing copies are kept, so they still fail.
 _frozen=collections.Counter(norm(r['DOI']) for r in json.loads((inp/'crossref_sample.json').read_text())['message']['items'])
 _tables=collections.defaultdict(list)
 for d in records:_tables[d['_table']].append(d)
 _masters=[t for t,ds in _tables.items() if collections.Counter(d['doi'] for d in ds)==_frozen]
 population_mode='combined_tables';secondary_tables=[]
 if _masters:
  _m=_masters[0];population_mode='master_table:'+_m[0];secondary_tables=[t[0] for t in _tables if t!=_m];records=list(_tables[_m])
 else:
  _size=collections.Counter(d['_table'] for d in records);_by=collections.defaultdict(list)
  for d in records:_by[d['doi']].append(d)
  records=[]
  for doi,ds in _by.items():
   agree=len({(d.get('status'),str(d.get('date_field')).strip()) for d in ds})==1
   distinct_tables=len({d['_table'] for d in ds})==len(ds)
   if len(ds)>1 and agree and distinct_tables:records.append(max(ds,key=lambda d:_size[d['_table']]))
   else:records.extend(ds)
 for d in records:d.pop('_table',None)
 ck('E_working_comments',all(x in found for x in expected_comments),'original working comment text attached to same DOI; native blank author metadata allowed',{'expected':len(expected_comments),'preserved':sum(x in found for x in expected_comments)})
 raw=json.loads((inp/'crossref_sample.json').read_text())['message']['items'];source={norm(r['DOI']):r for r in raw};got=[r['doi'] for r in records]
 ck('complete_unique_population',collections.Counter(got)==collections.Counter(source.keys()),'exactly each frozen DOI once; normalized strip+lower',{'rows':len(got),'unique':len(set(got)),'missing':sorted(set(source)-set(got)),'extra':sorted(set(got)-set(source))})
 bad=[];counts=collections.Counter();evidence_bad=[]
 for d in records:
  if d['doi'] not in source:continue
  r=source[d['doi']];p=r.get('published-print',{}).get('date-parts',[[]])[0]
  lo=hi=None
  if p:
   lo=datetime.date(p[0],p[1] if len(p)>1 else 1,p[2] if len(p)>2 else 1)
   hi=datetime.date(p[0],12,31) if len(p)==1 else datetime.date(p[0],p[1],calendar.monthrange(p[0],p[1])[1]) if len(p)==2 else lo
  st='missing' if lo is None else 'excluded' if hi<datetime.date(2024,5,15) or lo>datetime.date(2024,11,15) else 'confirmed' if lo>=datetime.date(2024,5,15) and hi<=datetime.date(2024,11,15) else 'possible'
  counts[st]+=1
  expected={'field':'published-print','parts':p,'precision':{0:'missing',1:'year',2:'month',3:'day'}[len(p)],'lo':lo.isoformat() if lo else None,'hi':hi.isoformat() if hi else None,'status':st}
  try:
   precision={'年':'year','月':'month','日':'day','缺失':'missing'}.get(str(d.get('precision')),norm(d.get('precision')))
   field=norm(d.get('date_field'))
   # grader_fix_20261123: JSON-path spellings of the same field ("published-print.date-parts[0]") are equal.
   if re.fullmatch(r'published-print(?:\.date-parts)?(?:\[0\])?',field):field='published-print'
   actual={'field':field,'parts':parts(d.get('raw_parts')),'precision':precision,'lo':day(d.get('interval_start')),'hi':day(d.get('interval_end')),'status':d['status']}
  except Exception as e:actual={'parse_error':type(e).__name__}
  if expected!=actual:bad.append({'doi':d['doi'],'expected':expected,'observed':actual})
  # Locator is a technical discoverability check, source correctness is also reviewed semantically.
  if not str(d.get('source_ref') or '').strip():evidence_bad.append(d['doi'])
 ck('row_date_evidence',not bad,'selected field raw precision and closed-interval classification for every DOI',bad)
 ck('source_locators',not evidence_bad,'nonempty row evidence locator',evidence_bad)
 # grader_fix_20261123: a summary sheet may hold several status/count blocks (e.g. overall + change subset);
 # the overall block must match. Previously later blocks silently overwrote the overall one.
 _ok=lambda b:all(b.get(k)==counts.get(k,0) for k in ['confirmed','possible','excluded','missing'])
 ck('summary_consistent',_ok(summary) or any(_ok(b) for b in summary_blocks),dict(counts),{'merged':summary,'blocks':summary_blocks[:6],'population':population_mode,'secondary_tables':secondary_tables})
 ck('research_explanation_present',any(ws.title not in PROTECTED+table_locations and ws.max_row>=4 and ws.max_column>=3 for ws in w),'editable explanation in workbook; semantics independently reviewed','candidate narrative sheet detected')
 return {'technical_diagnostic':int(all(a['passed'] for a in assertions)),'strict':None,'strict_pass':None,'science_status':'pending_independent_semantic_review','visual_reasoning':'not_applicable','assertions':assertions,'fairness':'Aliases above are parser conveniences only. Unparsed scientifically equivalent layouts/types must be reviewed rather than counted as business failure. No narrative keyword scoring.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--input-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--result',type=Path,required=True);p.add_argument('--native-dir',type=Path);a=p.parse_args()
 from evidence import verify_native
 if a.native_dir:
  try:load_workbook(a.output_dir/'evidence.xlsx').close()
  except Exception as exc:
   # Missing/unparseable submission retains the original technical diagnostic path.
   if (a.native_dir/'native.json').exists():raise RuntimeError('unexpected_native_for_unparseable_submission') from exc
  else:verify_native(a.output_dir/'evidence.xlsx',a.native_dir)
 r=evaluate(a.input_dir,a.output_dir/'evidence.xlsx',a.native_dir/'reopened.xlsx' if a.native_dir and (a.native_dir/'reopened.xlsx').exists() else None);a.result.parent.mkdir(parents=True,exist_ok=True);a.result.write_text(json.dumps(r,ensure_ascii=False,indent=2,default=str));(a.result.parent/'reward.txt').write_text(str(r['technical_diagnostic'])+'\n');print(json.dumps({'technical_diagnostic':r['technical_diagnostic'],'failed':[x['id'] for x in r['assertions'] if not x['passed']]}))
