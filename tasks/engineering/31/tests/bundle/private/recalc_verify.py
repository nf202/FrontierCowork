import subprocess,time,uuid,json
from pathlib import Path
import uno
from com.sun.star.beans import PropertyValue
Path('/work/recalc').mkdir(exist_ok=True)
print(subprocess.check_output(['libreoffice','--version'],text=True).strip())
key='verify538_'+uuid.uuid4().hex
process=subprocess.Popen(['libreoffice','-env:UserInstallation=file:///tmp/verifier-clean','--headless','--nologo','--nodefault','--nofirststartwizard',f'--accept=pipe,name={key};urp;StarOffice.ServiceManager'],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
def setting(name,value):
    result=PropertyValue();result.Name=name;result.Value=value;return result
try:
    bootstrap=uno.getComponentContext()
    bridge=bootstrap.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',bootstrap)
    connection=None
    for attempt in range(100):
        try:connection=bridge.resolve(f'uno:pipe,name={key};urp;StarOffice.ComponentContext');break
        except Exception:
            if process.poll() is not None:raise RuntimeError('Calc listener terminated')
            time.sleep(.2)
    if connection is None:raise RuntimeError('Calc connection failed')
    desktop=connection.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',connection)
    document=desktop.loadComponentFromURL('file:///work/load_sheet.ods','_blank',0,(setting('Hidden',True),setting('MacroExecutionMode',uno.getConstantByName('com.sun.star.document.MacroExecMode.NEVER_EXECUTE'))))
    if document is None:raise RuntimeError('Workbook load failed')
    document.enableAutomaticCalculation(True)
    document.calculateAll()
    tab=document.getSheets().getByName('Loads')
    print(json.dumps({'native_calculateAll':True,'service_combined':tab.getCellRangeByName('G2').getValue(),'strength_combined':tab.getCellRangeByName('G3').getValue()}))
    document.storeAsURL('file:///work/recalc/load_sheet.ods',(setting('FilterName','calc8'),setting('Overwrite',True)))
    document.close(True)
    desktop.terminate()
finally:
    try:process.wait(timeout=5)
    except subprocess.TimeoutExpired:process.terminate();process.wait(timeout=5)
assert Path('/work/recalc/load_sheet.ods').is_file()
