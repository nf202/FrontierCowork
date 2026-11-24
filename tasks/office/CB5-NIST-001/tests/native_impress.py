"""Separate engineering helper; leaves reviewed Calc/Writer helper unchanged."""
import argparse,hashlib,json,shutil,subprocess,tempfile,time,uuid
from pathlib import Path

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def run(source,out,mode):
 import uno
 from com.sun.star.beans import PropertyValue
 def prop(k,v):
  p=PropertyValue();p.Name=k;p.Value=v;return p
 source=Path(source).resolve();out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
 original=sha(source);result={'source_sha256':original,'mode':mode,'macros':'NEVER_EXECUTE','external_updates':'NO_UPDATE','connection':'private_local_UNO_pipe'}
 with tempfile.TemporaryDirectory(prefix='native-impress-') as tmp:
  tmp=Path(tmp);staged=tmp/source.name;shutil.copyfile(source,staged);pipe='impress_'+uuid.uuid4().hex
  with (out/'soffice.log').open('w') as log:
   process=subprocess.Popen(['soffice','-env:UserInstallation='+(tmp/'profile').as_uri(),'--headless','--norestore','--nodefault','--nofirststartwizard','--accept=pipe,name='+pipe+';urp;StarOffice.ServiceManager'],stdout=log,stderr=log)
   doc=desktop=None
   try:
    local=uno.getComponentContext();resolver=local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',local);until=time.monotonic()+30
    while True:
     try:ctx=resolver.resolve('uno:pipe,name='+pipe+';urp;StarOffice.ComponentContext');break
     except Exception:
      if process.poll() is not None or time.monotonic()>until:raise RuntimeError('UNO pipe unavailable')
      time.sleep(.1)
    desktop=ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',ctx)
    doc=desktop.loadComponentFromURL(staged.as_uri(),'_blank',0,(prop('Hidden',True),prop('ReadOnly',mode=='pdf_only'),prop('MacroExecutionMode',uno.getConstantByName('com.sun.star.document.MacroExecMode.NEVER_EXECUTE')),prop('UpdateDocMode',uno.getConstantByName('com.sun.star.document.UpdateDocMode.NO_UPDATE'))))
    assert doc is not None and doc.supportsService('com.sun.star.presentation.PresentationDocument')
    pages=doc.getDrawPages();result['native_slide_count']=pages.getCount()
    result['office_version']=subprocess.check_output(['soffice','--version'],text=True).strip()
    if mode=='save_edit':
     # A disclosed edit on a scratch copy; existing characters are not replaced.
     page=pages.getByIndex(0);edited=False
     for i in range(page.getCount()):
      shape=page.getByIndex(i)
      if hasattr(shape,'getText') and shape.getText().getString().strip():
       text=shape.getText();cursor=text.createTextCursor();cursor.gotoEnd(False);text.insertString(cursor,' [ENGINEERING PROBE]',False);edited=True;break
     assert edited
     dest=out/'roundtrip.pptx';assert not dest.exists()
     doc.storeAsURL(dest.as_uri(),(prop('FilterName','Impress MS PowerPoint 2007 XML'),prop('Overwrite',False)))
     result['output_sha256']=sha(dest);result['edit']='Append [ENGINEERING PROBE] to first nonempty text shape on slide 1.'
    pdf=out/'render.pdf';assert not pdf.exists()
    doc.storeToURL(pdf.as_uri(),(prop('FilterName','impress_pdf_Export'),prop('Overwrite',False)))
    result['pdf_sha256']=sha(pdf);assert sha(source)==original
   finally:
    if doc is not None:
     try:doc.close(True)
     except Exception:pass
    if desktop is not None:
     try:desktop.terminate()
     except Exception:pass
    if process.poll() is None:process.terminate()
    try:process.wait(timeout=5)
    except subprocess.TimeoutExpired:process.kill();process.wait()
 return result

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--out',required=True);p.add_argument('--mode',choices=['pdf_only','save_edit'],required=True);a=p.parse_args()
 result=run(a.source,a.out,a.mode);Path(a.out,'native-result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
