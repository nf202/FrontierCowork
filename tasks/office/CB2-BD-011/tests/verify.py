"""Behavioral native-workbook verifier. Never imports a reference formula."""
from pathlib import Path
import argparse,json,math,shutil,tempfile,os,subprocess,hashlib,zipfile,datetime
import openpyxl
from oracle import evaluate
from native_recalc import recalc
HERE=Path(__file__).resolve().parent
CONTRACT=json.loads((HERE/'contract.json').read_text())
def native(p,d):
 if not os.environ.get('CB_NATIVE_LOCAL'):return recalc(p,d)
 d.mkdir(parents=True,exist_ok=True)
 proc=subprocess.run([os.environ['CB_LO_BINARY'],'-env:UserInstallation='+(d/'profile').resolve().as_uri(),'--headless','--convert-to','xlsx','--outdir',str(d),str(p)],capture_output=True,text=True,timeout=100)
 out=d/p.name
 if proc.returncode or not out.is_file():raise RuntimeError('Local native conversion failed:'+proc.stdout[-1000:]+proc.stderr[-1000:])
 (d/'native-evidence.json').write_text(json.dumps({'method':'local LibreOffice CLI conversion','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'output_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'returncode':proc.returncode}))
 return out
def normalized(v):
 return openpyxl.utils.datetime.to_excel(v) if isinstance(v,(datetime.datetime,datetime.date)) else v
def inputs(w):return {name:[[normalized(w[name].cell(r,c).value) for c in range(1,len(v['headers'])+1)]for r in range(2,v['capacity']+2)]for name,v in CONTRACT['inputs'].items()}
def equal(a,b):
 a,b=normalized(a),normalized(b)
 if b in(None,''):return a in(None,'')
 if isinstance(b,bool):return isinstance(a,bool)and a==b
 if isinstance(b,bool):return isinstance(a,bool)and a==b
 if isinstance(b,(float,int)):return isinstance(a,(float,int))and not isinstance(a,bool)and math.isfinite(a)and abs(a-b)<=1e-7
 return a==b
def selected_version_equal(actual, expected, sh, address, inp):
 if sh!='Periods' or CONTRACT['outputs']['Periods']['headers'][openpyxl.utils.cell.coordinate_from_string(address)[0] and openpyxl.utils.column_index_from_string(openpyxl.utils.cell.coordinate_from_string(address)[0])-CONTRACT['outputs']['Periods']['start_column']]!='selected_version':
  return equal(actual, expected)
 # The public contract calls this a version selection without requiring a return_id.
 # Compare against the independent selected row for this same period, never a guessed suffix.
 row=openpyxl.utils.cell.coordinate_from_string(address)[1];period_id=inp['Periods'][row-2][0]
 selected=[r for r in inp['Returns'] if r[0]==expected and r[1]==period_id]
 if len(selected)==1:
  if equal(actual,expected):return True
  version=selected[0][2]
  unique=sum(1 for r in inp['Returns'] if r[1]==period_id and r[2]==version)==1
  return unique and isinstance(actual,(int,float))and not isinstance(actual,bool)and actual==version
 books=[r for r in inp['Books']if r[0]==expected and r[1]==period_id]
 if books:return equal(actual,expected)or actual in(None,'')
 return equal(actual,expected)
def preserved(w):
 err=[]
 for name,cells in CONTRACT['readonly'].items():
  for c,v in cells.items():
   if not equal(w[name][c].value,v):err.append('preservation:'+name+'!'+c)
 for name,v in CONTRACT['inputs'].items():
  if [w[name].cell(1,c).value for c in range(1,len(v['headers'])+1)]!=v['headers']:err.append('input_headers:'+name)
 for name,v in CONTRACT['outputs'].items():
  if [w[name].cell(1,c).value for c in range(v['start_column'],v['start_column']+len(v['headers']))]!=v['headers']:err.append('output_headers:'+name)
 for name in set(CONTRACT['inputs'])|set(CONTRACT['outputs'])|set(CONTRACT['readonly']):
  sh=w[name]
  if sh.sheet_state!='visible'or sh.protection.sheet:err.append('hidden_or_protected_sheet:'+name)
  bound=max(len(CONTRACT['inputs'].get(name,{}).get('headers',[])),CONTRACT['outputs'].get(name,{}).get('start_column',1)+len(CONTRACT['outputs'].get(name,{}).get('headers',[]))-1)
  last=max(CONTRACT['inputs'].get(name,{}).get('capacity',0),CONTRACT['outputs'].get(name,{}).get('capacity',0))+1
  if any(sh.row_dimensions[r].hidden for r in range(1,last+1)):err.append('hidden_rows:'+name)
  from openpyxl.utils import column_index_from_string
  for key,d in sh.column_dimensions.items():
   if(d.hidden or d.width==0)and(d.min or column_index_from_string(key))<=bound:err.append('hidden_columns:'+name)
 return err
def grade(output,logs):
 p=Path(output)/CONTRACT['output_file'];logs=Path(logs);logs.mkdir(parents=True,exist_ok=True);states=[]
 try:
  with zipfile.ZipFile(p)as z:
   if any('vbaproject'in n.lower()or'externallinks/'in n.lower()for n in z.namelist()):raise ValueError('macros or external links not supported')
  base=openpyxl.load_workbook(p);errors=preserved(base);raw=inputs(base)
  for name,v in CONTRACT['inputs'].items():
   exp=v['rows']+[[None]*len(v['headers'])]*(v['capacity']-len(v['rows']))
   if any(not all(equal(a,b)for a,b in zip(x,y))for x,y in zip(raw[name],exp)):errors.append('changed_supplied_inputs:'+name)
  if errors:return result(errors,states)
 except (OSError,ValueError,TypeError,KeyError,zipfile.BadZipFile)as e:return result(['submission:'+str(e)],states)
 with tempfile.TemporaryDirectory()as tmp:
  tmp=Path(tmp)
  for state in CONTRACT['states']:
   name=state['name'];w=openpyxl.load_workbook(p)
   for sh,c,v in state.get('patches',[]):w[sh][c]=v
   for sh,v in state.get('rows',{}).items():
    for r,vals in enumerate(v['values'],v['start']):
     for c,val in enumerate(vals,1):w[sh].cell(r,c).value=val
   for sh in state.get('reverse_inputs',[]):
    vals=inputs(w)[sh];used=[r for r in vals if any(x not in(None,'')for x in r)];new=list(reversed(used))+[[None]*len(vals[0])]*(len(vals)-len(used))
    for r,vals in enumerate(new,2):
     for c,v in enumerate(vals,1):w[sh].cell(r,c).value=v
   inp=inputs(w);expected=evaluate(inp);before=tmp/(name+'.xlsx');w.save(before)
   dst=logs/'native-states'/name;dst.mkdir(parents=True,exist_ok=True);shutil.copy2(before,dst/'before.xlsx')
   after=native(before,tmp/name);shutil.copy2(after,dst/'after.xlsx')
   if(after.parent/'native-evidence.json').exists():shutil.copy2(after.parent/'native-evidence.json',dst/'native-evidence.json')
   if(after.parent/'native-logs').exists():shutil.copytree(after.parent/'native-logs',dst/'native-logs',dirs_exist_ok=True)
   got=openpyxl.load_workbook(after,data_only=True);fail=preserved(got)
   for address,value in expected.items():
    sh,cell=address.split('!');actual=got[sh][cell].value
    if not selected_version_equal(actual,value,sh,cell,inp):fail.append({'cell':address,'expected':value,'actual':actual})
   states.append({'name':name,'passed':not fail,'errors':fail[:25],'checked_outputs':len(expected)})
   if fail:return result([name+':native_outputs'],states)
 return result([],states)
def result(errors,states):return {'status':'scored','machine_passed':not errors,'final_reward':0 if errors else 1,'errors':errors,'states':states,'scope':'Published numerical, preservation and native continuation contract; not full legal compliance or visual aesthetics.'}
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--output',required=True);a.add_argument('--logs',required=True);q=a.parse_args();logs=Path(q.logs);logs.mkdir(parents=True,exist_ok=True)
 try:r=grade(q.output,logs)
 except (RuntimeError,subprocess.TimeoutExpired)as e:
  (logs/'machine_result.json').write_text(json.dumps({'status':'infra_error','machine_passed':None,'final_reward':None,'error':str(e)},indent=2));raise SystemExit(2)
 (logs/'machine_result.json').write_text(json.dumps(r,indent=2,default=str));(logs/'reward.txt').write_text(str(r['final_reward']));print(json.dumps(r,default=str))
