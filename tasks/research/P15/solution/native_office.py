"""Native save/reopen and optional input/formula edit; no claimed scientific grade."""
from pathlib import Path
import argparse,json,time,subprocess,hashlib,uuid
import uno
from com.sun.star.beans import PropertyValue
ap=argparse.ArgumentParser();ap.add_argument('--input',required=True);ap.add_argument('--output',required=True);ap.add_argument('--evidence',required=True);ap.add_argument('--plan');a=ap.parse_args()
src=Path(a.input).resolve();dst=Path(a.output).resolve();ev=Path(a.evidence).resolve();dst.parent.mkdir(parents=True,exist_ok=True);ev.parent.mkdir(parents=True,exist_ok=True)
plan=json.loads(Path(a.plan).read_text()) if a.plan else {};probes=plan.get('probes',[]);edits=plan.get('edits',[])
def p(n,v):x=PropertyValue();x.Name=n;x.Value=v;return x
macro=uno.getConstantByName('com.sun.star.document.MacroExecMode.NEVER_EXECUTE');update=uno.getConstantByName('com.sun.star.document.UpdateDocMode.NO_UPDATE');pipe='p15_'+uuid.uuid4().hex
proc=subprocess.Popen(['libreoffice','-env:UserInstallation='+(ev.parent/'lo-profile').as_uri(),'--headless','--norestore','--nodefault','--accept=pipe,name='+pipe+';urp;StarOffice.ServiceManager'],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
doc=None;res={'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'macro_policy':{'name':'NEVER_EXECUTE','value':macro},'external_update':{'name':'NO_UPDATE','value':update},'strict_pass':None}
try:
 local=uno.getComponentContext();resolver=local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',local)
 for i in range(150):
  try:ctx=resolver.resolve('uno:pipe,name='+pipe+';urp;StarOffice.ComponentContext');break
  except Exception:time.sleep(.2)
 else:raise RuntimeError('UNO unavailable')
 desktop=ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',ctx)
 def load(path):return desktop.loadComponentFromURL(path.as_uri(),'_blank',0,(p('Hidden',True),p('ReadOnly',False),p('MacroExecutionMode',macro),p('UpdateDocMode',update)))
 def snap():
  rr=[]
  for pr in probes:
   c=doc.Sheets.getByName(pr['sheet']).getCellRangeByName(pr['cell']);rr.append(dict(**pr,value=c.Value,text=c.String,formula=c.Formula,error=c.getError()))
  return rr
 doc=load(src)
 if doc is None:raise RuntimeError('Native open failed')
 if src.suffix=='.xlsx':
  doc.enableAutomaticCalculation(False);res['before']=snap();res['edits']=[]
  for e in edits:
   c=doc.Sheets.getByName(e['sheet']).getCellRangeByName(e['cell']);old={'formula':c.Formula,'value':c.Value,'text':c.String}
   if e.get('kind')=='formula':c.Formula=e['value']
   elif e.get('value') is None:c.clearContents(1023)
   else:c.Value=float(e['value'])
   res['edits'].append(dict(**e,before=old))
  res['after_edit_before_calculate']=snap();doc.calculateAll();res['after_calculate']=snap();doc.enableAutomaticCalculation(True)
  flt='Calc MS Excel 2007 XML'
 else:
  res['text_before']=doc.Text.String
  res['object_edits']=[]
  for e in plan.get('text_edits',[]):
   search=doc.createReplaceDescriptor();search.SearchString=e['old'];search.ReplaceString=e['new'];count=doc.replaceAll(search)
   res['object_edits'].append(dict(**e,replacements=count))
  flt='Office Open XML Text'
 doc.storeAsURL(dst.as_uri(),(p('FilterName',flt),p('Overwrite',True)))
 doc.close(True);doc=None
 doc=load(dst)
 if src.suffix=='.xlsx':res['after_reopen']=snap();res['formula_count']=sum(1 for s in doc.Sheets for row in []) if False else None
 else:res['reopened_text_length']=len(doc.Text.String);res['text_after_reopen']=doc.Text.String
 pdf=dst.with_suffix('.pdf');doc.storeToURL(pdf.as_uri(),(p('FilterName','calc_pdf_Export' if src.suffix=='.xlsx' else 'writer_pdf_Export'),))
 res['pdf_sha256']=hashlib.sha256(pdf.read_bytes()).hexdigest()
 res.update(native_saved=True,native_reopened=True,rendered_pdf=str(pdf),output_sha256=hashlib.sha256(dst.read_bytes()).hexdigest())
finally:
 if doc:
  try:doc.close(True)
  except Exception:pass
 proc.terminate()
 try:stdout,stderr=proc.communicate(timeout=15)
 except subprocess.TimeoutExpired:proc.kill();stdout,stderr=proc.communicate()
 (ev.parent/'office.log').write_bytes(stdout+stderr)
 ev.write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'native_reopened':res.get('native_reopened',False),'macro_value':macro,'probes':len(probes)}))
