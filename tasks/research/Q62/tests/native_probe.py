"""Independent UNO observation of a submitted chart before and after a cell edit."""
import json, subprocess, time, uuid, argparse, math
from pathlib import Path
import uno
from com.sun.star.beans import PropertyValue
P=argparse.ArgumentParser();P.add_argument('--folder',required=True);P.add_argument('--result',required=True);a=P.parse_args();folder=Path(a.folder).resolve()
def prop(k,v):p=PropertyValue();p.Name=k;p.Value=v;return p
pipe='probe_'+uuid.uuid4().hex
proc=subprocess.Popen(['libreoffice','-env:UserInstallation=file:///tmp/'+pipe,'--headless','--nologo','--nodefault','--norestore','--accept=pipe,name='+pipe+';urp;StarOffice.ComponentContext'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
ctx0=uno.getComponentContext();resolver=ctx0.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',ctx0)
for _ in range(120):
 try:ctx=resolver.resolve('uno:pipe,name='+pipe+';urp;StarOffice.ComponentContext');break
 except Exception:time.sleep(.1)
else:raise RuntimeError('UNO startup failed')
desktop=ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',ctx)
doc=None
def clean(v):
 if isinstance(v,(list,tuple)):return [clean(x) for x in v]
 if isinstance(v,float) and not math.isfinite(v):return None
 return v
try:
 doc=desktop.loadComponentFromURL((folder/'analysis.ods').as_uri(),'_blank',0,(prop('Hidden',True),))
 bindings=json.loads((folder/'bindings.json').read_text());sheet=doc.Sheets.getByName('Presentation')
 names=list(sheet.Charts.ElementNames)
 requested=bindings.get('chart_name','ResearchChart')
 if requested in names:chart_name=requested
 elif len(names)==1:chart_name=names[0]
 else:raise ValueError('Cannot unambiguously identify the retained research chart')
 chart=sheet.Charts.getByName(chart_name).EmbeddedObject
 def capture():
  doc.calculateAll()
  try:chart.refresh()
  except Exception:pass
  time.sleep(.3)
  sequences=[]
  for sequence in chart.getUsedData().getDataSequences():
   values=sequence.getValues()
   sequences.append({'role':values.Role,'range':values.getSourceRangeRepresentation(),'values':clean(values.getData())})
  return {'complex_rows':clean(chart.Data.getComplexRowDescriptions()),'data':clean(chart.Data.getData()),'rows':list(chart.Data.getRowDescriptions()),'columns':list(chart.Data.getColumnDescriptions()),'chart_type':chart.Diagram.getDiagramType(),'sequences':sequences}
 baseline=capture()
 if bindings['table']=='summary':
  metric=next(k for k in ['delta_pp','count','plotted_mean','event_hours','flow_m3s','fee_per_kl','mean'] if k in bindings['columns'])
 else:metric={'quarterly':'count','site_month':'mean','scenario_summary':'plotted_mean','rates':'fee_per_kl','station_summary':'event_hours','converted':'flow_m3s','estimates':'mean'}[bindings['table']]
 summary=doc.Sheets.getByName(bindings['workbook_sheet'])
 candidates=[summary.getCellRangeByName(bindings['columns'][metric]+str(row)) for row in range(int(bindings['header_row'])+1,int(bindings['header_row'])+100)]
 cell=next(c for c in candidates if c.String.strip() and c.getError()==0 and math.isfinite(c.Value))
 original=cell.Value;cell.Value=original+3.14159;edited=capture()
 result={'baseline':baseline,'edited':edited,'edit_delta':3.14159,'original_cell_value':original,'chart_name':chart_name,'protected_sheet':doc.Sheets.getByName('Protected').isProtected()}
 Path(a.result).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');doc.close(True)
finally:
 if doc is not None:
  try:doc.close(True)
  except Exception:pass
 desktop.terminate()
 try:proc.wait(timeout=10)
 except subprocess.TimeoutExpired:proc.kill()
