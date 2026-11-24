from semantic_keys import canonical_field
from gold import R,Y,num
from probe_selection import selected_regions
from native_rows import rows as read_rows, source_spec
"""Real Calc edit/capture probe for v6 research dependencies; executed as solver UID."""
import argparse,json,math,subprocess,time,uuid
from pathlib import Path
import uno
from com.sun.star.beans import PropertyValue

p=argparse.ArgumentParser();p.add_argument('--folder',required=True);p.add_argument('--result',required=True)
p.add_argument('--mode',choices=['capture','edit-mean','edit-coverage','edit-expenditure','edit-selection','edit-missing'],default='capture')
a=p.parse_args();folder=Path(a.folder).resolve();b=json.loads((folder/'bindings.json').read_text())
def prop(n,v):p=PropertyValue();p.Name=n;p.Value=v;return p
def col(s):
    v=0
    for c in s.upper():v=v*26+ord(c)-64
    return v-1
def clean(v):
    if v=='' or isinstance(v,str) and v.startswith(('#N/A','#VALUE!','#DIV/0!')):return None
    return None if isinstance(v,float) and not math.isfinite(v) else v
key='v6_probe_'+uuid.uuid4().hex
proc=subprocess.Popen(['libreoffice','-env:UserInstallation=file:///tmp/'+key,'--headless','--norestore','--nodefault','--accept=pipe,name='+key+';urp;StarOffice.ComponentContext'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
ctx=uno.getComponentContext();resolver=ctx.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',ctx)
for _ in range(120):
    try:remote=resolver.resolve('uno:pipe,name='+key+';urp;StarOffice.ComponentContext');break
    except Exception:time.sleep(.1)
else:raise RuntimeError('Calc startup failed')
desktop=remote.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',remote);doc=None
try:
    doc=desktop.loadComponentFromURL((folder/'analysis.ods').as_uri(),'_blank',0,(prop('Hidden',True),))
    def rows(spec):return read_rows(doc,spec)
    source=source_spec(b)
    def capture():
        doc.calculateAll()
        notes=[]
        if doc.Sheets.hasByName('Notes'):
            sh=doc.Sheets.getByName('Notes');cu=sh.createCursor();cu.gotoEndOfUsedArea(False)
            notes=[str(v) for line in sh.getCellRangeByPosition(0,0,min(20,cu.RangeAddress.EndColumn),min(1000,cu.RangeAddress.EndRow)).getDataArray() for v in line if str(v)]
        specs=dict(b['extension_tables']);specs['rates']={'sheet':b['workbook_sheet'],'header_row':b['header_row'],'columns':b['columns']};specs['aggregate']=b['aggregate']
        formulas={name:{k:doc.Sheets.getByName(spec['sheet']).getCellRangeByName(c+str(int(spec.get('header_row',1))+1)).Formula for k,c in spec['columns'].items()} for name,spec in specs.items()}
        return {'source':rows(source),'tables':{name:rows(spec) for name,spec in specs.items()},'notes':notes,'formulas':formulas}
    before=capture();selected_regions([r['values'] for r in before['tables']['selection']]);edit=None
    if a.mode!='capture':
        if a.mode=='edit-selection':
            spec=b['extension_tables']['selection'];candidates=[r for r in before['tables']['selection'] if float(r['values']['included'])==1]
            if len(candidates)<2:raise ValueError('selection probe requires two included regions')
            row=sorted(candidates,key=lambda r:str(r['values']['region']))[0];field='included';new=0
        else:
            spec=source;field={'edit-mean':'mean','edit-coverage':'coverage','edit-expenditure':'expenditure_m','edit-missing':'volume_ml'}[a.mode]
            candidates=[r for r in before['source'] if num(r['values'].get(field)) is not None and (a.mode!='edit-coverage' or float(r['values'][field])>=.75)]
            if a.mode=='edit-expenditure':
                # Auxiliary country rows are allowed; edit a required region,
                # including regions currently excluded from the selected total.
                regions={canonical_field('region',r['values']['region']) for r in before['tables']['selection']}
                candidates=[r for r in candidates if canonical_field('region',r['values'].get('region')) in regions and canonical_field('region',r['values'].get('region')) in R and canonical_field('year',r['values'].get('year')) in Y]
            if a.mode=='edit-missing':
                included={canonical_field('region',r['values']['region']) for r in before['tables']['selection'] if float(r['values']['included'])==1}
                candidates=[r for r in candidates if canonical_field('region',r['values']['region']) in included and canonical_field('year',r['values'].get('year')) in Y]
            if a.mode in ['edit-mean','edit-coverage']:
                influential=[r for r in candidates if r['values'].get('month')=='2023-06' and isinstance(r['values'].get('coverage'),(int,float)) and r['values']['coverage']>=.90 and isinstance(r['values'].get('mean'),(int,float))]
                if influential:candidates=influential
            row=sorted(candidates,key=lambda r:json.dumps(r['values'],sort_keys=True))[0]
            new=.74 if a.mode=='edit-coverage' else float(row['values'][field])+(.25 if a.mode=='edit-mean' else 10.)
        address=spec['columns'][field]+str(row['row']);doc.Sheets.getByName(spec['sheet']).getCellRangeByName(address).Value=new
        if a.mode=='edit-missing':doc.Sheets.getByName(spec['sheet']).getCellRangeByName(address).String='np';new=None
        edit={'sheet':spec['sheet'],'cell':address,'field':field,'before':row['values'],'new':new}
        if not doc.Sheets.hasByName('Notes'):doc.Sheets.insertNewByName('Notes',doc.Sheets.getCount())
        notes=doc.Sheets.getByName('Notes');cu=notes.createCursor();cu.gotoEndOfUsedArea(False)
        text='Constructed reviewer note '+a.mode+': preserve this text after both edits.'
        notes.getCellByPosition(0,cu.RangeAddress.EndRow+1).String=text;edit['note']=text
    after=capture()
    if a.mode!='capture':doc.store()
    Path(a.result).write_text(json.dumps({'before':before,'after':after,'edit':edit},ensure_ascii=False,indent=2)+'\n')
finally:
    if doc is not None:doc.close(True)
    desktop.terminate()
    try:proc.wait(timeout=10)
    except subprocess.TimeoutExpired:proc.kill();proc.wait()
