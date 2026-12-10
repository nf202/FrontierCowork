#!/usr/bin/env python3
import pathlib,subprocess,os,time,uuid,json
import uno
from com.sun.star.beans import PropertyValue
work=pathlib.Path(os.environ.get('SF538_WORK_ROOT','/work'))
p=work/'recalc';p.mkdir(exist_ok=True)
print(subprocess.check_output(['libreoffice','--version'],text=True).strip())
pipe='sf538_'+uuid.uuid4().hex
process=subprocess.Popen(['libreoffice','-env:UserInstallation='+(work/'profile').as_uri(),'--headless','--nologo','--nodefault','--nofirststartwizard',f'--accept=pipe,name={pipe};urp;StarOffice.ServiceManager'],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
def prop(name,value):
    x=PropertyValue();x.Name=name;x.Value=value;return x
try:
    local=uno.getComponentContext();resolver=local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',local)
    context=None
    for _ in range(80):
        try:context=resolver.resolve(f'uno:pipe,name={pipe};urp;StarOffice.ComponentContext');break
        except Exception:
            if process.poll() is not None:raise RuntimeError('LibreOffice listener exited')
            time.sleep(.2)
    if context is None:raise RuntimeError('LibreOffice listener unavailable')
    desktop=context.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',context)
    doc=desktop.loadComponentFromURL((work/'load_sheet.ods').as_uri(),'_blank',0,(prop('Hidden',True),prop('ReadOnly',False),prop('MacroExecutionMode',uno.getConstantByName('com.sun.star.document.MacroExecMode.NEVER_EXECUTE'))))
    if doc is None:raise RuntimeError('ODS failed to open')
    doc.enableAutomaticCalculation(True);doc.calculateAll()
    sheet=doc.getSheets().getByName('Loads')
    print(json.dumps({'native_calculateAll':True,'combined_loads':[sheet.getCellRangeByName(c).getValue() for c in ('G2','G3')]}))
    doc.storeAsURL((p/'load_sheet.ods').as_uri(),(prop('FilterName','calc8'),prop('Overwrite',True)))
    doc.close(True);desktop.terminate()
finally:
    try:process.wait(timeout=5)
    except subprocess.TimeoutExpired:process.terminate();process.wait(timeout=5)
if not (p/'load_sheet.ods').is_file():raise RuntimeError('native ODS recalculation missing')
