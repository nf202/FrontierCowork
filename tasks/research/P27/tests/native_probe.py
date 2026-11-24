"""Independent UNO observation of a submitted chart before and after a cell edit."""
import json, subprocess, time, uuid, argparse, math
from pathlib import Path
from probe_selection import selected_regions
from native_rows import rows, source_spec
from gold import derive
from semantic_keys import canonical_field
from native_check import chart_pairs
from representation import UnsupportedRepresentation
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
reopened=None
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
 # Test the public input dependency, not a particular intermediate topology.
 chart_pairs(baseline)  # Unsupported layouts are undecided before any edit.
 spec=source_spec(bindings);source=rows(doc,spec)
 included=selected_regions([r['values'] for r in rows(doc,bindings['extension_tables']['selection'])])
 truth=derive([r['values'] for r in source],included)
 valid={(r['region'],r['year']) for r in truth['rates'] if r['region'] in included and r['fee_per_kl'] is not None}
 candidates=[r for r in source if (canonical_field('region',r['values']['region']),canonical_field('year',r['values']['year'])) in valid]
 if not candidates:raise UnsupportedRepresentation('no finite selected Source rate for a live dependency probe')
 row=sorted(candidates,key=lambda r:(canonical_field('region',r['values']['region']),canonical_field('year',r['values']['year'])))[0]
 cell=doc.Sheets.getByName(spec['sheet']).getCellRangeByName(spec['columns']['expenditure_m']+str(row['row']))
 original=float(row['values']['expenditure_m']);cell.Value=original+10.;edited=capture()
 edit={'region':canonical_field('region',row['values']['region']),'year':canonical_field('year',row['values']['year']),'field':'expenditure_m','old':original,'new':cell.Value,'delta':10.,'cell':cell.AbsoluteName}
 saved=Path(a.result).resolve().with_name(Path(a.result).stem+'_edited.ods')
 doc.storeAsURL(saved.as_uri(),(prop('FilterName','calc8'),prop('Overwrite',True)));doc.close(True);doc=None
 doc=desktop.loadComponentFromURL(saved.as_uri(),'_blank',0,(prop('Hidden',True),))
 chart=doc.Sheets.getByName('Presentation').Charts.getByName(chart_name).EmbeddedObject
 reopened=capture()
 result={'baseline':baseline,'edited':edited,'reopened':reopened,'edit':edit,'source_before':[r['values'] for r in source],'included':sorted(included),'saved_workbook':saved.name,'chart_name':chart_name,'protected_sheet':doc.Sheets.getByName('Protected').isProtected()}
 Path(a.result).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');doc.close(True)
except UnsupportedRepresentation as ex:
 Path(a.result).write_text(json.dumps({'status':'UnsupportedRepresentation','detail':str(ex),'semantic_review':'pending'}))
finally:
 if doc is not None:
  try:doc.close(True)
  except Exception:pass
 desktop.terminate()
 try:proc.wait(timeout=10)
 except subprocess.TimeoutExpired:proc.kill();proc.wait()
