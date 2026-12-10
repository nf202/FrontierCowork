"""Local no-network LibreOffice open/recalculate/save/reopen/export with macros disabled.
All calibration artifacts and profiles are scoped under the requested evidence directory.
"""
from pathlib import Path
import argparse,json,subprocess,time,os,hashlib,traceback
import uno
from com.sun.star.beans import PropertyValue

def prop(n,v):p=PropertyValue();p.Name=n;p.Value=v;return p
def url(p):return uno.systemPathToFileUrl(str(Path(p).resolve()))
def run(src,dst,probe=False):
 dst.mkdir(parents=True,exist_ok=True);profile=dst/'profile';pipe='p41_'+str(os.getpid())
 log=open(dst/'libreoffice.log','w');env=dict(os.environ);env['TMPDIR']=str(dst.resolve());env['HOME']=str(dst.resolve())
 proc=None;events=[];doc=None
 result={'status':'infrastructure_invalid','reopen_ok':False,'loads':events,'reopen_scope':'same_worker_same_profile; not independent process lifecycle','strict_pass':None}
 try:
  proc=subprocess.Popen(['libreoffice','-env:UserInstallation='+url(profile),'--headless','--norestore','--nodefault','--nofirststartwizard',f'--accept=pipe,name={pipe};urp;StarOffice.ComponentContext'],stdout=log,stderr=log,env=env)
  result.update(process_pid=proc.pid,profile=str(profile),argv=proc.args)
  local=uno.getComponentContext();resolver=local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',local)
  for _ in range(100):
   try:ctx=resolver.resolve(f'uno:pipe,name={pipe};urp;StarOffice.ComponentContext');break
   except Exception:time.sleep(.2)
  else:raise RuntimeError('UNO connection unavailable')
  desk=ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',ctx)
  never=uno.getConstantByName('com.sun.star.document.MacroExecMode.NEVER_EXECUTE');assert never==0
  update=uno.getConstantByName('com.sun.star.document.UpdateDocMode.NO_UPDATE')
  if never!=0 or update!=0:raise RuntimeError('native_security_constant_mismatch')
  provider=ctx.ServiceManager.createInstanceWithContext('com.sun.star.configuration.ConfigurationProvider',ctx)
  def record():
   (dst/'native.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
  def op(p):
   event={'sequence':len(events)+1,'source':str(p),'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
          'macro_execution':never,'update_doc_mode':update,'policy_verified':False,'load_attempted':False,'loaded':False}
   events.append(event);record()
   cfg=provider.createInstanceWithArguments('com.sun.star.configuration.ConfigurationUpdateAccess',(prop('nodepath','/org.openoffice.Office.Calc/Formula/Calculation'),))
   cfg.setPropertyValue('UseThreadedCalculationForFormulaGroups',False);cfg.commitChanges()
   # Read through a separate access object before EVERY initial/reopen/edit load.
   readback=provider.createInstanceWithArguments('com.sun.star.configuration.ConfigurationAccess',(prop('nodepath','/org.openoffice.Office.Calc/Formula/Calculation'),))
   value=readback.getPropertyValue('UseThreadedCalculationForFormulaGroups')
   event['threaded_formula_calculation']=value
   if value is not False:
    record();raise RuntimeError('native_threaded_calculation_policy_rejected')
   event['policy_verified']=True;record()
   event['load_attempted']=True;record()
   d=desk.loadComponentFromURL(url(p),'_blank',0,(prop('Hidden',True),prop('MacroExecutionMode',never),prop('UpdateDocMode',update)))
   if not d:raise RuntimeError('document failed to open')
   event['loaded']=True;record()
   return d
  def close(d):d.close(True)
  def facts(d):
   ans={}
   for name in d.Sheets.ElementNames:
    sh=d.Sheets.getByName(name);cur=sh.createCursor();cur.gotoEndOfUsedArea(False);addr=cur.RangeAddress
    forms=[]
    for row in range(addr.EndRow+1):
     for col in range(addr.EndColumn+1):
      c=sh.getCellByPosition(col,row)
      if c.Formula.startswith('='):forms.append({'row':row+1,'column':col+1,'formula':c.Formula,'value':c.Value,'error':c.Error})
    ans[name]={'rows':addr.EndRow+1,'columns':addr.EndColumn+1,'formulas':forms}
   return ans
  doc=op(src);doc.calculateAll();before=facts(doc)
  reopened=dst/'reopened.xlsx';doc.storeAsURL(url(reopened),(prop('FilterName','Calc MS Excel 2007 XML'),prop('Overwrite',True)))
  close(doc);doc=op(reopened);doc.calculateAll();after=facts(doc)
  doc.storeToURL(url(dst/'render.pdf'),(prop('FilterName','calc_pdf_Export'),prop('Overwrite',True)))
  probe_result=None
  if probe:
   sh=doc.Sheets.getByName('Summary');cell=sh.getCellByPosition(1,1);f=cell.Formula;v=cell.Value
   assert f.startswith('=');cell.Formula=f+'+1';doc.calculateAll();new=cell.Value;assert new==v+1
   edit=dst/'formula_edited.xlsx';doc.storeAsURL(url(edit),(prop('FilterName','Calc MS Excel 2007 XML'),prop('Overwrite',True)));close(doc);doc=op(edit);doc.calculateAll()
   seen=doc.Sheets.getByName('Summary').getCellByPosition(1,1).Value;assert seen==new
   probe_result={'cell':'Summary!B2','before_formula':f,'after_formula':f+'+1','before_value':v,'after_value':new,'same_worker_reopen_value':seen,'passed':True,'artifact':'formula_edited.xlsx','scope':'calibration copy only; intentionally changes total and is not submission'}
  close(doc)
  result.update({'status':'complete','application':'LibreOffice Calc','version':subprocess.check_output(['libreoffice','--version'],text=True).strip(),'macro_execution':never,'update_doc_mode':0,'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'before':before,'after_reopen':after,'formula_edit_probe':probe_result,'reopen_ok':True,'pdf':'render.pdf'})
  (dst/'native.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));return result
 except BaseException as exc:
  result.update(status='infrastructure_invalid',reopen_ok=False,error_type=type(exc).__name__,error=str(exc))
  raise
 finally:
  if proc is not None:
   proc.terminate()
   try:proc.wait(timeout=10)
   except subprocess.TimeoutExpired:proc.kill();proc.wait()
   result['office_exit_code']=proc.returncode
  log.close()
  (dst/'native.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('destination',type=Path);p.add_argument('--probe',action='store_true');a=p.parse_args();run(a.source,a.destination,a.probe)
