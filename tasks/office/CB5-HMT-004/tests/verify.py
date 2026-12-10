"""Private Decimal event oracle; public cell/representation contract only."""
from pathlib import Path
import json,math,argparse,zipfile,traceback
import openpyxl
from docx import Document
from oracle import evaluate
from native_recalc import recalculate
R=Path(__file__).parent;C=json.loads((R/'case.json').read_text())
def text(a):return ' '.join(str(a if a is not None else'').split())
def number(a,b,tol=.005):return isinstance(a,(int,float))and not isinstance(a,bool)and math.isfinite(a)and abs(float(a)-float(b))<=tol
SKEYS=['closed_quantity','closed_cost','authorized_quantity','prospective_unit','remaining_quantity','excess_quantity','start','end','duration','dependency_completion','future_cost_in_horizon','future_cost_after_horizon','total_committed_cost']
def grade(out,logs):
 out=Path(out);logs=Path(logs);logs.mkdir(parents=True,exist_ok=True);checks=[]
 def record(cid,sc,errors):checks.append({'criterion_id':cid,'scenario_id':sc,'passed':not errors,'detail':errors[:35]})
 try:
  truths=[evaluate(C,p)for p in[None,*C['probes']]];source=openpyxl.load_workbook(R/'starter.xlsx',data_only=False)
 except Exception as exc:raise RuntimeError('trusted fixture/oracle preflight')from exc
 errs=[]
 if set(x.name for x in out.iterdir()if x.is_file())!={'financial-annex.xlsx','close-note.docx'}:errs.append('exact two output files')
 for name in ['financial-annex.xlsx','close-note.docx']:
  try:
   with zipfile.ZipFile(out/name)as z:
    if any('vbaproject'in n.lower()or'externallinks/'in n.lower()for n in z.namelist()):errs.append('macro/external link')
  except(FileNotFoundError,zipfile.BadZipFile):errs.append('invalid native '+name)
 record('output_files','baseline',errs)
 if errs:return checks
 required=['Instructions','Option_1','Option_2','Option_3','Packages','Postings','Changes','Inputs','ClosedRecurring','AlternativeBudget','Schedule','Summary']
 present=openpyxl.load_workbook(out/'financial-annex.xlsx',read_only=True).sheetnames
 if any(sn not in present for sn in required):record('native_structure','baseline',['required native sheets']);return checks
 for p,truth in zip([None,*C['probes']],truths):
  sc=p['id']if p else'baseline';d=logs/sc;d.mkdir(exist_ok=True);w=openpyxl.load_workbook(out/'financial-annex.xlsx')
  if p:w[p['sheet']][p['cell']]=p['value']
  before=d/'before.xlsx';after=d/'after.xlsx';w.save(before);recalculate(before,after,d/'native');v=openpyxl.load_workbook(after,data_only=True);f=openpyxl.load_workbook(after,data_only=False);case=truth['source_case']
  errs=[]
  for sn,key,headers in [('Packages','packages',case['package_headers']),('Postings','postings',case['posting_headers']),('Changes','changes',case['change_headers'])]:
   if[text(v[sn].cell(1,j).value)for j in range(1,len(headers)+1)]!=headers:errs.append(sn+' headers')
   for i,row in enumerate(case[key],2):
    for j,b in enumerate(row,1):
     if isinstance(b,list):b=','.join(b)
     a=v[sn].cell(i,j).value;tol=1e-8 if(sn=='Packages'and j==5)or(sn=='Postings'and j==7)or(sn=='Changes'and j==7)else 0
     if not(text(a)==text(b)if isinstance(b,str)else number(a,b,tol)):errs.append(f'{sn}!{i}/{j}')
  extras={'Inputs':[['Close month',12],['Horizon months',60],['Support monthly GBP',2500],['Revenue monthly GBP',6200],['Revenue ramp months',3],['Cost envelope GBP',500000]],'ClosedRecurring':[[*r,1]for r in case['closed_recurring']],'AlternativeBudget':[[oid,*r]for oid,rows in case['baseline_other_options'].items()for r in rows]}
  for sn,rows in extras.items():
   headers={'Inputs':['Parameter','Value'],'ClosedRecurring':['Category row','Amount GBP','Year'],'AlternativeBudget':['Option ID','Category row','Year1','Year2','Year3','Year4','Year5']}[sn]
   observed_headers=[text(v[sn].cell(1,j).value)for j in range(1,len(headers)+1)]
   money_year1=(sn=='ClosedRecurring'and observed_headers==['Category row','Amount GBP','Year1 GBP'])
   accepted_headers=[headers]
   if sn=='Inputs':accepted_headers.append(['Input','Value'])
   if sn=='ClosedRecurring':accepted_headers.extend([['Category row','Amount GBP','Year1 GBP'],['Category row','Amount GBP','Year1']])
   if observed_headers not in accepted_headers:errs.append(sn+' headers')
   if money_year1:rows=[[category,amount,amount]for category,amount in case['closed_recurring']]
   for i,row in enumerate(rows,2):
    for j,b in enumerate(row,1):
     a=v[sn].cell(i,j).value
     exact=(sn=='Inputs'and i in[2,3,6])or(sn=='ClosedRecurring'and (j==1 or(j==3 and not money_year1)))or(sn=='AlternativeBudget'and j==2)
     if not(text(a)==text(b)if isinstance(b,str)else number(a,b,0 if exact else 1e-8)):errs.append(f'{sn}!{i}/{j}')
  record('raw_inputs',sc,errs)
  for sn,key in [('Postings','posting_audit'),('Changes','change_audit')]:
   errs=[]
   if text(v[sn]['H1'].value)!='Disposition':errs.append('public disposition header')
   for r,(_,b)in enumerate(truth[key].items(),2):
    if text(v[sn].cell(r,8).value).lower()!=b:errs.append(f'{sn}!H{r}')
   record(key,sc,errs)
  if[text(v['Schedule'].cell(1,j).value)for j in range(1,20)]!=C['schedule_headers']:record('package_balance',sc,['schedule public headers'])
  groups={'package_balance':[],'schedule':[],'work_allocation':[]}
  for r,pkg in enumerate(case['packages'],2):
   pid=pkg[0];data=truth['packages'][pid]
   if text(v['Schedule'].cell(r,1).value)!=pid:groups['package_balance'].append('package ID')
   for j,key in enumerate(SKEYS,2):
    cid='package_balance'if j<=7 else'schedule'if j<=11 else'work_allocation';tol=0 if j in[2,4,6,7,8,9,10,11]else .005;cell=v['Schedule'].cell(r,j);fc=f['Schedule'].cell(r,j)
    if not number(cell.value,data[key],tol)or fc.data_type!='f':groups[cid].append(cell.coordinate)
   for y in range(1,6):
    b=sum((cost for month,qty,cost in truth['monthly'][pid]if(y-1)*12<month<=y*12),0);cell=v['Schedule'].cell(r,14+y)
    if not number(cell.value,b)or f['Schedule'].cell(r,14+y).data_type!='f':groups['work_allocation'].append(cell.coordinate)
  for cid,errs in groups.items():record(cid,sc,errs)
  errs=[]
  for oid,rows in truth['annex'].items():
   sn='Option_'+oid[-1]
   for row,amounts in rows.items():
    for col,b in enumerate([sum(amounts),*amounts],3):
     if not number(v[sn].cell(row,col).value,b)or f[sn].cell(row,col).data_type!='f':errs.append(f'{sn}!{row}/{col}')
  record('annex',sc,errs);errs=[]
  if[text(v['Summary'].cell(1,j).value)for j in[1,2]]!=['Metric','Value']:errs.append('summary header')
  for r,key in enumerate(C['summary_keys'],2):
   if text(v['Summary'].cell(r,1).value)!=key or not number(v['Summary'].cell(r,2).value,truth['summary'][key],0 if key=='Service launch month'else .005)or f['Summary'].cell(r,2).data_type!='f':errs.append('Summary row'+str(r))
  record('summary',sc,errs);errs=[]
  for sn in source.sheetnames:
   for row in source[sn]:
    for cell in row:
     if cell.value is None or cell.data_type=='f'or(sn.startswith('Option_')and cell.coordinate=='A1'):continue
     a=f[sn][cell.coordinate].value
     if not(text(a)==text(cell.value)if isinstance(cell.value,str)else number(a,cell.value,0)):errs.append(sn+'!'+cell.coordinate)
  record('native_structure',sc,errs)
 doc=Document(out/'close-note.docx');tables=[[[text(c.text)for c in r.cells]for r in t.rows]for t in doc.tables];matches=[t for t in tables if t and t[0]==['Metric','Value']];errs=[]
 if len(matches)!=1:errs.append('one native Metric|Value table')
 else:
  rows=matches[0][1:];values={r[0]:r[1]for r in rows if len(r)==2}
  if len(rows)!=len(C['summary_keys'])or set(values)!=set(C['summary_keys']):errs.append('complete keyed summary rows')
  for key,b in truths[0]['summary'].items():
   try:a=float(values[key].replace(',','').replace('GBP','').replace('£','').replace('(','-').replace(')','').strip());ok=number(a,b,0 if key=='Service launch month'else .005)
   except(ValueError,KeyError):ok=False
   if not ok:errs.append('Word '+key)
 words=sum(len(p.text.split())for p in doc.paragraphs)+sum(len(c.text.split())for t in doc.tables if[text(c.text)for c in t.rows[0].cells]!=['Metric','Value']for row in t.rows for c in row.cells)
 if words<70:errs.append('explanation under70words')
 record('word_summary','baseline',errs);return checks
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--output',default='/workspace/output');a.add_argument('--logs',default='/logs/verifier');args=a.parse_args();logs=Path(args.logs);logs.mkdir(parents=True,exist_ok=True)
 try:checks=grade(args.output,logs);result={'status':'scored','reward':int(all(x['passed']for x in checks)),'checks':checks}
 except(FileNotFoundError,ValueError,KeyError,zipfile.BadZipFile)as e:result={'status':'scored','reward':0,'checks':[{'criterion_id':'output_files','scenario_id':'baseline','passed':False,'detail':str(e)}]}
 except Exception as e:result={'status':'infrastructure_error','reward':None,'error':str(e)};(logs/'exception.log').write_text(traceback.format_exc())
 (logs/'machine_result.json').write_text(json.dumps(result,indent=2))
 if result['reward']is None:(logs/'reward.txt').unlink(missing_ok=True);raise SystemExit(2)
 (logs/'reward.txt').write_text(str(result['reward']));print(json.dumps(result))
