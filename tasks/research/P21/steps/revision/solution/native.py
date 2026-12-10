"""Use the pinned LibreOffice engine with macros and external updates disabled."""
from pathlib import Path
import subprocess,time,uuid,json
import uno
from com.sun.star.beans import PropertyValue

def prop(k,v):
 p=PropertyValue();p.Name=k;p.Value=v;return p

def enforce_thread_policy(ctx):
 provider=ctx.ServiceManager.createInstanceWithContext('com.sun.star.configuration.ConfigurationProvider',ctx)
 args=(prop('nodepath','/org.openoffice.Office.Calc/Formula/Calculation'),)
 cfg=provider.createInstanceWithArguments('com.sun.star.configuration.ConfigurationUpdateAccess',args)
 key='UseThreadedCalculationForFormulaGroups'
 if not cfg.getPropertySetInfo().hasPropertyByName(key):
  raise RuntimeError('Required threaded formula calculation policy is unavailable')
 cfg.setPropertyValue(key,False)
 cfg.commitChanges()
 readback=provider.createInstanceWithArguments('com.sun.star.configuration.ConfigurationAccess',args)
 if readback.getPropertyValue(key) is not False:
  raise RuntimeError('Threaded formula calculation policy readback is not False')
 return False

def operate(source,target=None,pdf=None,edits=(),probes=(),log=None):
 source=Path(source).resolve();base=Path(log).parent if log else (Path(target).parent if target else source.parent)
 base.mkdir(parents=True,exist_ok=True);pipe='p21_'+uuid.uuid4().hex
 profile=base/('profile_'+pipe)
 process=subprocess.Popen(['libreoffice','-env:UserInstallation='+profile.resolve().as_uri(),'--headless','--nologo','--nodefault','--norestore','--accept=pipe,name='+pipe+';urp;StarOffice.ServiceManager'],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 doc=None;threaded_policy=None
 try:
  local=uno.getComponentContext();resolver=local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',local)
  deadline=time.monotonic()+30
  while True:
   try:ctx=resolver.resolve('uno:pipe,name='+pipe+';urp;StarOffice.ComponentContext');break
   except Exception:
    if process.poll() is not None:raise RuntimeError('Office exited before UNO connection')
    if time.monotonic()>deadline:raise RuntimeError('UNO connection timeout')
    time.sleep(.2)
  desktop=ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',ctx)
  macro=uno.getConstantByName('com.sun.star.document.MacroExecMode.NEVER_EXECUTE');update=uno.getConstantByName('com.sun.star.document.UpdateDocMode.NO_UPDATE')
  threaded_policy=enforce_thread_policy(ctx)
  doc=desktop.loadComponentFromURL(source.as_uri(),'_blank',0,(prop('Hidden',True),prop('ReadOnly',False),prop('MacroExecutionMode',macro),prop('UpdateDocMode',update)))
  if doc is None:raise RuntimeError('Office cannot open source')
  calc=doc.supportsService('com.sun.star.sheet.SpreadsheetDocument')
  def snap():
   out=[]
   for sheet,addr in probes:
    c=doc.Sheets.getByName(sheet).getCellRangeByName(addr);out.append({'sheet':sheet,'cell':addr,'formula':c.Formula,'value':c.Value,'text':c.String,'error':c.getError()})
   return out
  before=snap() if calc else []
  if calc:doc.enableAutomaticCalculation(False)
  for sheet,addr,value in edits:
   c=doc.Sheets.getByName(sheet).getCellRangeByName(addr)
   if value is None:c.setString('')
   elif isinstance(value,str):c.setFormula(value) if value.startswith('=') else c.setString(value)
   else:c.setValue(value)
  pre=snap() if calc else []
  if calc:doc.calculateAll();doc.enableAutomaticCalculation(True)
  after=snap() if calc else []
  if target:
   target=Path(target).resolve();target.parent.mkdir(parents=True,exist_ok=True)
   doc.storeAsURL(target.as_uri(),(prop('FilterName','Calc MS Excel 2007 XML' if calc else 'Office Open XML Text'),prop('Overwrite',True)))
  if pdf:
   pdf=Path(pdf).resolve();pdf.parent.mkdir(parents=True,exist_ok=True)
   doc.storeToURL(pdf.as_uri(),(prop('FilterName','calc_pdf_Export' if calc else 'writer_pdf_Export'),prop('Overwrite',True)))
  result={'engine':'LibreOffice UNO','threaded_formula_calculation':threaded_policy,'macros':macro,'external_updates':update,'opened':str(source),'before':before,'after_edit_before_calculate':pre,'after_calculate':after,'edits':list(edits),'calc':calc}
  if log:Path(log).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
  return result
 except Exception as exc:
  if log:Path(log).write_text(json.dumps({'status':'failed','loaded':doc is not None,'threaded_formula_calculation':threaded_policy,'error_type':type(exc).__name__,'error':str(exc)},ensure_ascii=False,indent=2)+'\n')
  raise
 finally:
  if doc:
   try:doc.close(True)
   except Exception:pass
  process.terminate()
  try:stdout,stderr=process.communicate(timeout=10)
  except subprocess.TimeoutExpired:process.kill();stdout,stderr=process.communicate()
  if log:Path(str(log)+'.office.log').write_bytes(stdout+stderr)
  import shutil
  shutil.rmtree(profile,ignore_errors=True)
