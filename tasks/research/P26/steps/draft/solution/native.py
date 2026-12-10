"""Actual Calc load/calculateAll/store/reopen/PDF; never executes document macros."""
from pathlib import Path
import argparse,json,subprocess,time,os,hashlib,math
import uno
from com.sun.star.beans import PropertyValue
from com.sun.star.document.MacroExecMode import NEVER_EXECUTE
p=argparse.ArgumentParser();p.add_argument('workbook');p.add_argument('--pdf');p.add_argument('--record',required=True);p.add_argument('--edit');p.add_argument('--value');a=p.parse_args()
path=Path(a.workbook).resolve();profile=Path(a.record).resolve().parent/'lo_profile';profile.mkdir(exist_ok=True,parents=True)
def prop(n,v):x=PropertyValue();x.Name=n;x.Value=v;return x
pipe='p26_'+str(os.getpid());proc=subprocess.Popen(['soffice','-env:UserInstallation='+profile.as_uri(),'--headless','--norestore','--nodefault','--nofirststartwizard','--accept=pipe,name='+pipe+';urp;StarOffice.ComponentContext'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
 ctx=uno.getComponentContext();resolver=ctx.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',ctx)
 for i in range(100):
  try:remote=resolver.resolve('uno:pipe,name='+pipe+';urp;StarOffice.ComponentContext');break
  except Exception:time.sleep(.1)
 else:raise RuntimeError('UNO startup failed')
 desktop=remote.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',remote)
 args=(prop('Hidden',True),prop('ReadOnly',False),prop('MacroExecutionMode',NEVER_EXECUTE),prop('UpdateDocMode',0))
 doc=desktop.loadComponentFromURL(path.as_uri(),'_blank',0,args);assert doc
 def capture():
  found={}
  for s in doc.Sheets:
   cursor=s.createCursor();cursor.gotoEndOfUsedArea(False);end=cursor.RangeAddress
   for r in range(end.EndRow+1):
    for c in range(end.EndColumn+1):
     cell=s.getCellByPosition(c,r)
     if cell.Formula.startswith('='):found[s.Name+'!'+cell.AbsoluteName.split('.')[-1]]={'formula':cell.Formula,'value':cell.Value,'text':cell.String,'error':cell.Error}
  return found
 before=capture();edit=None
 if a.edit:
  sheet,coord=a.edit.split('!');cell=doc.Sheets.getByName(sheet).getCellRangeByName(coord);edit={'target':a.edit,'before_value':cell.Value,'before_formula':cell.Formula,'requested':a.value}
  if a.value.startswith('='):cell.Formula=a.value
  else:cell.Value=float(a.value)
 doc.calculateAll();after=capture();doc.store()
 if a.pdf:doc.storeToURL(Path(a.pdf).resolve().as_uri(),(prop('FilterName','calc_pdf_Export'),prop('Overwrite',True)))
 doc.close(True);doc=desktop.loadComponentFromURL(path.as_uri(),'_blank',0,args);reopened=capture();doc.close(True)
 rec={'engine':'LibreOffice Calc UNO','macro_execution_mode':NEVER_EXECUTE,'explicit_calculateAll':True,'edit':edit,'before':before,'after':after,'reopened':reopened,'reopen_equal':after.keys()==reopened.keys() and all(v['formula']==reopened[k]['formula'] and v['error']==reopened[k]['error'] and v['text']==reopened[k]['text'] and math.isclose(v['value'],reopened[k]['value'],rel_tol=1e-12,abs_tol=1e-9) for k,v in after.items()),'workbook_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
 Path(a.record).write_text(json.dumps(rec,indent=2));assert rec['reopen_equal'];assert all(x['error']==0 for x in reopened.values());print(json.dumps({'native_reopened':True,'formula_cells':len(after),'edit':edit}))
finally:
 proc.terminate()
 try:proc.wait(timeout=10)
 except subprocess.TimeoutExpired:proc.kill()
