"""Controlled LibreOffice native I/O; supplied alongside the reference, no macros."""
import argparse,json,math,os,re,subprocess,tempfile,time,uuid
from pathlib import Path
import zipfile
from lxml import etree as E
import uno
from com.sun.star.beans import PropertyValue

class BindingError(ValueError):
 """An explicit mapping addresses an absent sheet/cell or is malformed."""

class UnsupportedRepresentation(ValueError):
 """Requires reviewer normalization; never evidence of solver failure."""

def retained_chart_identity(path):
 """Resolve the preserved embedded object, independent of frame name/order."""
 ns={'t':'urn:oasis:names:tc:opendocument:xmlns:table:1.0',
     'd':'urn:oasis:names:tc:opendocument:xmlns:drawing:1.0',
     'x':'http://www.w3.org/1999/xlink'}
 with zipfile.ZipFile(path) as z:
  root=E.fromstring(z.read('content.xml'))
  candidates=[]
  for sheet in root.findall('.//t:table',ns):
   for obj in sheet.findall('.//d:object',ns):
    href=obj.get('{'+ns['x']+'}href','').removeprefix('./').rstrip('/')
    if href=='ResearchChart':candidates.append({'sheet':sheet.get('{'+ns['t']+'}name'),'object':href})
  if len(candidates)!=1:
   raise UnsupportedRepresentation('retained Calc object identity requires reviewer normalization')
  return candidates[0]

def retained_native_chart(doc,identity):
 """Use the package object relationship in UNO too, never getByIndex(0)."""
 sheet=doc.Sheets.getByName(identity['sheet']);matches=[]
 for name in sheet.Charts.getElementNames():
  item=sheet.Charts.getByName(name)
  if name==identity['object']:matches.append(item)
 if len(matches)!=1:raise UnsupportedRepresentation('native/package chart identity requires reviewer normalization')
 return matches[0].EmbeddedObject

def column_index(value):
 if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z]+',value):
  raise BindingError('column mapping must be a column letter')
 result=0
 for char in value.upper():result=result*26+ord(char)-64
 return result-1

def capture_bound_table(doc,binding):
 try:
  name=binding['workbook_sheet'];header=int(binding['header_row']);columns=binding['columns']
  if header!=binding['header_row'] or header<1 or 'site' not in columns:raise BindingError('invalid header or missing site mapping')
  if not doc.Sheets.hasByName(name):raise BindingError('mapped worksheet absent: '+name)
  sh=doc.Sheets.getByName(name);indices={k:column_index(v) for k,v in columns.items()}
  if header>sh.Rows.Count or max(indices.values())>=sh.Columns.Count:raise BindingError('mapping outside native worksheet bounds')
  cursor=sh.createCursor();cursor.gotoEndOfUsedArea(False);end=cursor.RangeAddress.EndRow
  start=header
  # Optional explicit range scopes the table, not an imposed row/column limit.
  if binding.get('data_range'):
   r=sh.getCellRangeByName(binding['data_range']).RangeAddress
   start,end=r.StartRow,r.EndRow
   if start<header or any(not r.StartColumn<=c<=r.EndColumn for c in indices.values()):raise BindingError('data_range excludes mapped fields or overlaps header')
  vals={k:[row[0] for row in sh.getCellRangeByPosition(c,start,c,end).getDataArray()] if end>=start else [] for k,c in indices.items()}
  rows=[{k:(v[i] if v[i]!='' else None) for k,v in vals.items()} for i in range(max(0,end-start+1)) if vals['site'][i] not in ('',None)]
  return {'table':binding['table'],'sheet':name,'header_row':header,'first_data_row':start+1,'last_data_row':end+1,'columns':columns,'rows':rows}
 except (KeyError,TypeError,ValueError) as ex:
  if isinstance(ex,BindingError):raise
  raise BindingError(str(ex)) from ex

def prop(k,v):
 p=PropertyValue();p.Name=k;p.Value=v;return p

def operate(path,edit=None,pdf=None):
 path=Path(path).resolve();pipe='p18_'+uuid.uuid4().hex
 with tempfile.TemporaryDirectory(prefix='p18-office-') as tmp:
  proc=subprocess.Popen(['libreoffice','-env:UserInstallation='+Path(tmp).as_uri(),'--headless','--nologo','--nodefault','--norestore','--accept=pipe,name='+pipe+';urp;StarOffice.ComponentContext'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  doc=None
  try:
   ctx=uno.getComponentContext();resolver=ctx.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',ctx)
   for _ in range(200):
    try:remote=resolver.resolve('uno:pipe,name='+pipe+';urp;StarOffice.ComponentContext');break
    except Exception:time.sleep(.1)
   else:raise RuntimeError('UNO startup failed')
   desk=remote.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',remote)
   props=(prop('Hidden',True),prop('MacroExecutionMode',uno.getConstantByName('com.sun.star.document.MacroExecMode.NEVER_EXECUTE')),prop('UpdateDocMode',uno.getConstantByName('com.sun.star.document.UpdateDocMode.NO_UPDATE')))
   doc=desk.loadComponentFromURL(path.as_uri(),'_blank',0,props)
   if doc is None:raise RuntimeError('Native open failed')
   def capture():
    if not doc.supportsService('com.sun.star.sheet.SpreadsheetDocument'):return {'native_writer_open':True}
    result={}
    binding_path=path.parent/'bindings.json'
    binding=json.loads(binding_path.read_text()) if binding_path.exists() else None
    if binding:result['bound_table']=capture_bound_table(doc,binding)
    names=['Policy','POC'] if binding else ['Summary','Policy','POC']
    for sn in names:
     if not doc.Sheets.hasByName(sn):continue
     sh=doc.Sheets.getByName(sn);cur=sh.createCursor();cur.gotoEndOfUsedArea(False);r=cur.RangeAddress
     result[sn]=sh.getCellRangeByPosition(0,0,r.EndColumn,r.EndRow).getDataArray()
    identity=retained_chart_identity(path)
    chart=retained_native_chart(doc,identity)
    result['chart_identity']=identity
    result['chart_order']=list(doc.Sheets.getByName(identity['sheet']).Charts.getElementNames())
    result['chart_data']=[[v if not isinstance(v,float) or math.isfinite(v) else None for v in row] for row in chart.Data.getData()]
    result['chart_categories']=chart.Data.getRowDescriptions()
    result['chart_sequences']=[]
    for sequence in chart.getUsedData().getDataSequences():
     values=sequence.getValues()
     result['chart_sequences'].append({'role':values.Role,'range':values.getSourceRangeRepresentation(),'values':[v if not isinstance(v,float) or math.isfinite(v) else None for v in values.getData()]})
    result['chart_series']=[]
    for coordinate in chart.getFirstDiagram().getCoordinateSystems():
     for chart_type in coordinate.getChartTypes():
      for series in chart_type.getDataSeries():
       sequences=[]
       for sequence in series.getDataSequences():
        values=sequence.getValues();label=sequence.getLabel()
        sequences.append({'role':values.Role,'range':values.getSourceRangeRepresentation(),'values':[v if not isinstance(v,float) or math.isfinite(v) else None for v in values.getData()], 'label':list(label.getData()) if label is not None else [], 'label_range':label.getSourceRangeRepresentation() if label is not None else None})
       result['chart_series'].append({'sequences':sequences})
    return result
   if path.suffix=='.ods':doc.calculateAll()
   before=capture()
   if edit:
    doc.enableAutomaticCalculation(False)
    sh=doc.Sheets.getByName(edit['sheet']);cell=sh.getCellRangeByName(edit['cell']);v=edit['value']
    if isinstance(v,(float,int)):cell.Value=v
    elif edit.get('formula'):cell.Formula=v
    else:cell.String=v
    if 'second' in edit:
     e=edit['second'];doc.Sheets.getByName(e['sheet']).getCellRangeByName(e['cell']).String=e['value']
    doc.calculateAll();doc.enableAutomaticCalculation(True)
   after=capture()
   if path.suffix=='.ods':doc.store()
   if pdf:
    doc.storeToURL(Path(pdf).resolve().as_uri(),(prop('FilterName','writer_pdf_Export' if path.suffix=='.docx' else 'calc_pdf_Export'),prop('Overwrite',True)))
   doc.close(True);doc=None
   # A second native load validates the saved artifact, independently of in-memory capture.
   doc=desk.loadComponentFromURL(path.as_uri(),'_blank',0,props);reopened=capture()
   return {'engine':'LibreOffice UNO','macro_policy':'NEVER_EXECUTE','macro_value':0,'external_update_policy':'NO_UPDATE','before':before,'after':after,'reopened':reopened,'edit':edit}
  finally:
   if doc is not None:doc.close(True)
   proc.terminate()
   try:proc.wait(timeout=10)
   except subprocess.TimeoutExpired:proc.kill();proc.wait()

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('path');ap.add_argument('--edit');ap.add_argument('--pdf');ap.add_argument('--log',required=True);a=ap.parse_args()
 Path(a.log).write_text(json.dumps(operate(a.path,json.loads(a.edit) if a.edit else None,a.pdf),ensure_ascii=False,indent=2))
