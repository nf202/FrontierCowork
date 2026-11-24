"""Native Office lifecycle. No acceptance assumptions about titles, sheets or chart series."""
from pathlib import Path
import subprocess,time,uuid,json,os
import uno
from com.sun.star.beans import PropertyValue
def prop(k,v):
 p=PropertyValue();p.Name=k;p.Value=v;return p
def native(path,log=None,edit=None,pdf=None):
 path=Path(path).resolve();scratch=path.parent/'native';scratch.mkdir(exist_ok=True)
 token=uuid.uuid4().hex;profile=scratch/token
 proc=subprocess.Popen(['libreoffice','-env:UserInstallation='+profile.as_uri(),'--headless','--norestore','--nologo','--accept=pipe,name=p43v3_'+token+';urp;StarOffice.ServiceManager'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 ctx=uno.getComponentContext();resolver=ctx.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',ctx);doc=None;desk=None
 try:
  for _ in range(200):
   try:c=resolver.resolve('uno:pipe,name=p43v3_'+token+';urp;StarOffice.ComponentContext');break
   except Exception:time.sleep(.1)
  else:raise RuntimeError('native startup failed')
  desk=c.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',c)
  opts=(prop('Hidden',True),prop('MacroExecutionMode',0),prop('UpdateDocMode',0))
  doc=desk.loadComponentFromURL(path.as_uri(),'_blank',0,opts);assert doc
  calc=doc.supportsService('com.sun.star.sheet.SpreadsheetDocument')
  def snap():
   if not calc:return {'paragraph_text':doc.Text.String,'tables':doc.TextTables.Count}
   r={'sheet_count':doc.Sheets.Count,'chart_count':sum(doc.Sheets.getByIndex(i).Charts.Count for i in range(doc.Sheets.Count))}
   if edit:
    x=doc.Sheets.getByName(edit['sheet']).getCellRangeByName(edit['cell']);r['edited_cell']={'value':x.Value,'text':x.String,'formula':x.Formula,'error':x.getError()}
   return r
  result={'file':path.name,'uid':os.getuid(),'opened':True,'before':snap(),'edit':edit}
  if edit:
   if calc:
    x=doc.Sheets.getByName(edit['sheet']).getCellRangeByName(edit['cell'])
    if 'formula' in edit:x.Formula=edit['formula']
    elif 'value' in edit:x.Value=edit['value']
    else:x.String=edit['text']
   else:
    cur=doc.Text.createTextCursor();cur.gotoEnd(False);doc.Text.insertString(cur,edit['append_text'],False)
  if calc:doc.calculateAll()
  result['after']=snap();doc.store();doc.close(True)
  doc=desk.loadComponentFromURL(path.as_uri(),'_blank',0,opts);assert doc;result['reopened']=snap()
  if pdf:doc.storeToURL(Path(pdf).resolve().as_uri(),(prop('FilterName','calc_pdf_Export' if calc else 'writer_pdf_Export'),prop('Overwrite',True)))
  doc.close(True);doc=None;desk.terminate();result['closed']=True
  if log:Path(log).write_text(json.dumps(result,indent=2))
  return result
 finally:
  if doc:
   try:doc.close(True)
   except:pass
  proc.terminate()
  try:proc.wait(timeout=10)
  except subprocess.TimeoutExpired:proc.kill();proc.wait()
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('file');p.add_argument('--log');p.add_argument('--pdf');p.add_argument('--edit');a=p.parse_args();print(json.dumps(native(a.file,a.log,json.loads(a.edit) if a.edit else None,a.pdf)))
