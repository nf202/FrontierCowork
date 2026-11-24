"""Independent, real Calc capture/edit of a copied submitted workbook."""
import argparse,json,math,subprocess,time,uuid
from pathlib import Path
import uno
from com.sun.star.beans import PropertyValue

p=argparse.ArgumentParser();p.add_argument('--folder',required=True);p.add_argument('--mode',choices=['capture','edit-source','edit-policy','move-event','edit-flow'],default='capture');p.add_argument('--result',required=True)
a=p.parse_args();folder=Path(a.folder).resolve();binding=json.loads((folder/'bindings.json').read_text())
if isinstance(binding.get('source_columns'),list):
    def letters(index):
        value=''
        while index:index,remainder=divmod(index-1,26);value=chr(65+remainder)+value
        return value
    binding['source_columns']={name:letters(i) for i,name in enumerate(binding['source_columns'],1)}
def prop(key,value):v=PropertyValue();v.Name=key;v.Value=value;return v
pipe='workbook_probe_'+uuid.uuid4().hex
proc=subprocess.Popen(['libreoffice','-env:UserInstallation=file:///tmp/'+pipe,'--headless','--nologo','--nodefault','--norestore','--accept=pipe,name='+pipe+';urp;StarOffice.ComponentContext'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
context=uno.getComponentContext();resolver=context.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',context)
for _ in range(120):
    try:remote=resolver.resolve('uno:pipe,name='+pipe+';urp;StarOffice.ComponentContext');break
    except Exception:time.sleep(.1)
else:raise RuntimeError('Calc startup failed')
desktop=remote.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',remote);doc=None
def column(value):
    result=0
    for char in value.upper():result=result*26+ord(char)-64
    return result-1
def clean(value):
    if value=='' or value in ['#N/A','#VALUE!','#DIV/0!']:return None
    if isinstance(value,float) and not math.isfinite(value):return None
    return value
def rows(sheet_name,columns,header_row):
    sheet=doc.Sheets.getByName(sheet_name);cursor=sheet.createCursor();cursor.gotoEndOfUsedArea(False)
    last=min(cursor.RangeAddress.EndRow,10000);width=max(column(c) for c in columns.values())
    if last<int(header_row):return []
    data=sheet.getCellRangeByPosition(0,int(header_row),width,last).getDataArray()
    result=[]
    for index,row in enumerate(data,start=int(header_row)+1):
        obj={key:clean(row[column(col)]) for key,col in columns.items()}
        if any(v is not None for v in obj.values()):result.append({'row':index,'values':obj})
    return result
def capture():
    doc.calculateAll()
    result={'summary':rows(binding['workbook_sheet'],binding['columns'],binding['header_row'])}
    if binding.get('source_columns'):result['source']=rows(binding.get('source_sheet','Source'),binding['source_columns'],binding.get('source_header_row',1))
    return result
try:
    doc=desktop.loadComponentFromURL((folder/'analysis.ods').as_uri(),'_blank',0,(prop('Hidden',True),))
    before=capture();edit=None
    if a.mode=='edit-policy':
        policy=doc.Sheets.getByName('Policy');policy.getCellRangeByName('B2').Value=.75;policy.getCellRangeByName('B3').String=''
        edit={'policy':{'coverage_threshold':.75,'excluded_site':''}}
    elif a.mode=='edit-source':
        candidates=[r for r in before['source'] if isinstance(r['values'].get('mean'),(int,float)) and float(r['values'].get('coverage',0))>=.9]
        target=sorted(candidates,key=lambda r:(str(r['values'].get('site')),str(r['values'].get('month'))))[0]
        address=binding['source_columns']['mean']+str(target['row']);cell=doc.Sheets.getByName(binding.get('source_sheet','Source')).getCellRangeByName(address)
        old=cell.Value;cell.Value=old+2.0;edit={'source_cell':address,'site':target['values']['site'],'month':target['values']['month'],'old_mean':old,'new_mean':old+2.0}
    elif a.mode=='edit-flow':
        target=next(r for r in before['source'] if isinstance(r['values'].get('flow'),(int,float)) and r['values']['flow']>0)
        address=binding['source_columns']['flow']+str(target['row']);cell=doc.Sheets.getByName(binding.get('source_sheet','Source')).getCellRangeByName(address)
        old=cell.Value;cell.Value=old*1.25;edit={'source_cell':address,'site':target['values']['site'],'label':target['values']['label'],'old_flow':old,'new_flow':cell.Value}
    elif a.mode=='move-event':
        def members(row):
            value=row['values'].get('members') or '[]'
            try:return set(json.loads(value)) if isinstance(value,str) else set(value)
            except json.JSONDecodeError:return set(value.split('|'))
        target=None;destination=None
        stations=sorted(str(r['values']['station']) for r in before['summary'])
        for candidate in before['source']:
            for station in stations:
                occupied=set().union(*(members(r) for r in before['source'] if str(r['values']['station'])==station))
                if station!=str(candidate['values']['station']) and not members(candidate)&occupied:
                    target=candidate;destination=station;break
            if target:break
        if target is None:raise ValueError('No non-overlapping station reassignment available for formula probe')
        address=binding['source_columns']['station']+str(target['row']);cell=doc.Sheets.getByName(binding.get('source_sheet','Source')).getCellRangeByName(address)
        old=target['values']['station'];cell.String=destination
        edit={'source_cell':address,'old_station':old,'new_station':destination,'event_hours':target['values']['hours']}
    after=capture()
    if a.mode!='capture':doc.store()
    Path(a.result).write_text(json.dumps({'before':before,'after':after,'edit':edit},ensure_ascii=False,indent=2)+'\n')
finally:
    if doc is not None:doc.close(True)
    desktop.terminate()
    try:proc.wait(timeout=10)
    except subprocess.TimeoutExpired:proc.kill()
