"""Mechanical evidence only. Unknown layouts/formulas go to semantic review, never strict failure."""
from pathlib import Path
import argparse, ast, re, json, math, zipfile
from openpyxl import load_workbook
from docx import Document
from docx.oxml.ns import qn
HERE=Path(__file__).resolve().parent
TOL=.011
class Unparsed(Exception):pass
class Values:
 def __init__(self,w): self.w=w;self.active=set()
 def cell(self,s,c):
  key=(s,c.replace('$',''))
  if key in self.active:raise Unparsed('cyclic formula')
  v=self.w[s][key[1]].value
  if not isinstance(v,str) or not v.startswith('='):return v
  self.active.add(key)
  try:return self.expr(v[1:],s)
  finally:self.active.remove(key)
 def expr(self,x,s):
  def ref(m):return repr(self.cell(m.group(1) or m.group(2) or s,m.group(3)))
  # Support the inherited arithmetic and SUM, without evaluating arbitrary Python/code.
  def sum_range(m):
   a,b=m.group(1),m.group(2)
   return str(sum(self.cell(s,c.coordinate) for row in self.w[s][a+':'+b] for c in row))
  x=re.sub(r'SUM\(([A-Z]+\d+):([A-Z]+\d+)\)',sum_range,x,flags=re.I)
  x=re.sub(r"(?:(?:'([^']+)'|([A-Za-z_][A-Za-z_0-9]*))!)?(\$?[A-Z]+\$?\d+)",ref,x)
  try:n=ast.parse(x,mode='eval').body
  except Exception as e:raise Unparsed(str(e))
  def ev(n):
   if isinstance(n,ast.Constant) and isinstance(n.value,(int,float)):return n.value
   if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.USub,ast.UAdd)):return (-1 if isinstance(n.op,ast.USub) else 1)*ev(n.operand)
   if isinstance(n,ast.BinOp):
    a,b=ev(n.left),ev(n.right)
    if isinstance(n.op,ast.Add):return a+b
    if isinstance(n.op,ast.Sub):return a-b
    if isinstance(n.op,ast.Mult):return a*b
    if isinstance(n.op,ast.Div):return a/b
   if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id.upper()=='SUM':return sum(ev(a) for a in n.args)
   raise Unparsed('unsupported Excel expression')
  return ev(n)
def norm(x):return re.sub(r'[\s_\-]+','',str(x or '').lower())
ALIASES={
 'year':['Year','年度','年份','FY','Fiscal year','财年','财务年度'], 'metric':['Metric','指标'],
 'original':['Original','原报','Original as filed'], 'baseline':['Note2 baseline','Note 2基准','比较基准'], 'restated':['Restated','重述'],
 'presentation':['Presentation gap','前桥','列报桥'], 'delta':['Restatement delta','本次调整'], 'total':['Total delta','总差'],
 'CFO':['CFO','Operating cash flow','经营现金流'], 'CFI':['CFI','Investing cash flow','投资现金流'],
 'CFF':['CFF','Financing cash flow','筹资现金流'], 'Net cash change':['Net change','Net cash change','净变动','净现金变动'],
 'Closing cash':['Closing cash','期末现金','现金及现金等价物期末余额'], 'version':['Version','版本']}
METRIC={norm(x):k for k,ls in {'Net income':['Net income','净利润'],'Operating cash flow':ALIASES['CFO'],'Investing cash flow':ALIASES['CFI'],'Financing cash flow':ALIASES['CFF'],'FX effect':['FX effect','汇率影响'],'Net cash change':ALIASES['Net cash change'],'Opening cash':['Opening cash','期初现金'],'Closing cash':ALIASES['Closing cash']}.items() for x in ls}
def field(v):
 for k,vs in ALIASES.items():
  if norm(v) in [norm(x) for x in vs]:return k
 return None
def num(x):
 if isinstance(x,(int,float)):return float(x)
 x=str(x).replace(',','').replace('−','-').strip()
 if x.startswith('(') and x.endswith(')'):x='-'+x[1:-1]
 try:return float(x)
 except:raise Unparsed('not numeric: '+x)
def equal(a,b):
 if isinstance(a,(int,float)) and isinstance(b,(int,float)):return abs(a-b)<=TOL
 return a==b
def records(w):
 out={};v=Values(w)
 for s in w:
  head=None
  for row in s:
   fields={field(c.value):c.column for c in row if field(c.value)}
   if {'year','metric','original','baseline','restated'}<=fields.keys():head=fields;continue
   if head:
    y=s.cell(row[0].row,head['year']).value;m=s.cell(row[0].row,head['metric']).value
    try:y=int(y)
    except:continue
    m=METRIC.get(norm(m))
    if m is None:continue
    out[(y,m)]={k:v.cell(s.title,s.cell(row[0].row,c).coordinate) for k,c in head.items() if k not in ['year','metric']}
 return out

def diagnose(sub,baseline=None):
 baseline=baseline or HERE/'gold/project'; checks=[]
 def add(k,state,detail):checks.append({'id':k,'status':state,'detail':detail})
 def check(k,f,detail=''):
  try:add(k,'pass' if f() else 'fail',detail)
  except (Unparsed,KeyError,ValueError,TypeError) as e:add(k,'needs_semantic_review',str(e))
  except Exception as e:add(k,'diagnostic_error',type(e).__name__+': '+str(e))
 loaded={}
 for n in ['research.xlsx','differences.xlsx','memo.docx']:
  p=sub/n
  if not p.is_file():add('artifact:'+n,'fail','missing required artifact');continue
  try:
   with zipfile.ZipFile(p) as z:
    if z.testzip():raise ValueError('ZIP CRC error')
   loaded[n]=Document(p) if n.endswith('docx') else load_workbook(p)
   add('artifact:'+n,'pass','OOXML parsed; native application reopen pending')
  except Exception as e:add('artifact:'+n,'fail','unreadable OOXML: '+str(e))
 exp=json.loads((HERE/'expected.json').read_text())
 expected={}
 for y in [2013,2012]:
  for i,m in enumerate(exp['metrics']):
   o,b,r=[exp[k][str(y)][i] for k in ['original','baseline','restated']]
   expected[y,m]={'original':o,'baseline':b,'restated':r,'presentation':b-o,'delta':r-b,'total':r-o}
 for n in ['research.xlsx','differences.xlsx']:
  if n not in loaded:continue
  w=loaded[n]
  try:rec=records(w)
  except Exception as e:add(n+':records','needs_semantic_review',str(e));rec={}
  for key,val in expected.items():
   if key not in rec:add(n+':'+str(key),'needs_semantic_review','No recognized record: inspect equivalent table/layout');continue
   check(n+':'+str(key),lambda k=key,v=val:all(equal(num(rec[k][f]),n) for f,n in v.items()),'Three versions and three differences, USD million tolerance 0.011')
 if 'research.xlsx' in loaded:
  w=loaded['research.xlsx'];old=load_workbook(baseline/'research.xlsx');v=Values(w)
  for sn in ['Original','Protected_Context','Indicators','Bridge']:
   if sn not in w:add('protected:'+sn,'needs_semantic_review','Sheet renamed/missing; independently locate preserved content');continue
   for row in old[sn]:
    for c in row:
     protected=sn!='Bridge' or c.column in [1,2,3,6,7,8]
     current=w[sn][c.coordinate]
     if protected and c.value is not None:
      if c.data_type=='f':
       if current.data_type!='f':add('formula:'+sn+'!'+c.coordinate,'fail','Protected live formula replaced or removed')
       elif current.value==c.value:add('formula:'+sn+'!'+c.coordinate,'pass','Formula retained')
       else:
        # Current-value coincidence is insufficient for semantic formula protection.
        canonical=lambda z:re.sub(r'[\s$]','',z.upper())
        a=canonical(c.value);b=canonical(current.value)
        allowed=(re.fullmatch(r'=([A-Z]+\d+)-([A-Z]+\d+)',a))
        eq=bool(allowed and b==f'=SUM({allowed[1]},-{allowed[2]})') or (sn=='Protected_Context' and c.coordinate=='B5' and b=='=SUM(B4,B4)')
        add('formula:'+sn+'!'+c.coordinate,'pass' if eq else 'needs_semantic_review','Equivalent expression' if eq else 'Check dependency semantics, not XML bytes')
      else:check('protected:'+sn+'!'+c.coordinate,lambda a=c.value,b=current.value:equal(a,b),'Content comparison; style/metadata ignored')
     if c.comment:check('comment:'+sn+'!'+c.coordinate,lambda a=c.comment.text,b=current.comment: b is not None and a==b.text,'Comment author/time metadata ignored')
  check('editable_cash_chart',lambda:sum(len(s._charts) for s in w)>0,'Native chart exists; values, legend and render need independent review')
  # Arithmetic observations are not equivalent to Office recalculation.
  for y,rr in [(2013,2),(2012,3)]:check('rollforward:'+str(y),lambda rr=rr:abs(v.cell('Indicators',f'I{rr}'))<=TOL,'Offline formula evaluation only')
 if 'memo.docx' in loaded:
  d=loaded['memo.docx'];old=Document(baseline/'memo.docx');texts=[p.text for p in d.paragraphs]
  for p in old.paragraphs:
   if p.text.startswith('【保护】') or p is old.paragraphs[0]:check('memo_protected:'+p.text[:30],lambda t=p.text:t in texts,'Paragraph content, not XML bytes')
  check('memo_title',lambda:old.paragraphs[0].text in texts,'Original title retained')
  # Tables may be transposed/reorganized; parser limitations are explicitly not a rejection.
  found={}
  for t in d.tables:
   head=None
   for row in t.rows:
    fields={field(c.text):i for i,c in enumerate(row.cells) if field(c.text)}
    if {'year','CFO','CFI','CFF','Net cash change','Closing cash','version'}<=fields.keys():head=fields;continue
    if head:
     try:y=int(row.cells[head['year']].text)
     except:continue
     rec={k:row.cells[i].text for k,i in head.items()}
     # r2: a year may carry several version rows (Original/Note2 baseline/Restated); use the Restated row.
     isr=field(rec.get('version',''))=='restated' or '0000047129-15-000009' in rec.get('version','')
     if isr or y not in found:found[y]=dict(rec,_restated=isr)
  for y in [2013,2012]:
   if y not in found:add('memo_summary:'+str(y),'needs_semantic_review','Locate equivalent summary layout');continue
   mp={'CFO':'Operating cash flow','CFI':'Investing cash flow','CFF':'Financing cash flow','Net cash change':'Net cash change','Closing cash':'Closing cash'}
   check('memo_summary:'+str(y),lambda y=y:all(equal(num(found[y][f]),expected[y,m]['restated']) for f,m in mp.items()),'Key-based summary, not row offsets')
   check('memo_version:'+str(y),lambda y=y:'0000047129-15-000009' in found[y]['version'] or field(found[y]['version'])=='restated','Restated row identified by accession 0000047129-15-000009 or a Restated/重述 version label (r2)')
  # New tables and pictures must remain inside authorized sections.
  editable=False;bad=[]
  for el in d._element.body:
   txt=''.join(el.xpath('.//w:t/text()'))
   if txt.startswith('【可编辑】'):editable=True
   elif txt.startswith('【保护】'):editable=False
   elif el.tag==qn('w:tbl') or el.xpath('.//w:drawing'):
    if not editable:bad.append(el.tag)
  check('memo_authorized_objects',lambda:not bad,'Tables/drawings within editable sections; paragraphs reviewed independently')
  check('memo_figure',lambda:len(d.inline_shapes)>0,'Image object present; actual plotted values and legibility pending')
 return {'kind':'offline_mechanical_diagnostic','checks':checks,'technical_diagnostic':None if any(x['status'] in ['needs_semantic_review','diagnostic_error'] for x in checks) else int(all(x['status']=='pass' for x in checks)), 'strict_pass':None,'partial_score':None,'professional_review':'pending','visual_review':'pending','native_reopen_recalc':'pending','runtime_validity':'not_assessed','warning':'This output is not a judge verdict, formal run, or model difficulty measurement.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--submission',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--baseline',type=Path);a=p.parse_args();r=diagnose(a.submission,a.baseline);a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items() if k!='checks'},ensure_ascii=False))
