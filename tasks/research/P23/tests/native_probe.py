"""Actual Writer native open, content edit, export, close and independent reopen.
Never mutates a submitted original; profiles and all evidence live under --dest.
"""
import argparse,json,subprocess,time,uuid,hashlib,shutil
from pathlib import Path
import uno
from com.sun.star.beans import PropertyValue

def prop(k,v):p=PropertyValue();p.Name=k;p.Value=v;return p
ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--dest',type=Path,required=True);a=ap.parse_args();dest=a.dest.resolve();dest.mkdir(parents=True,exist_ok=False)
pipe='p23_'+uuid.uuid4().hex;profile=dest/'profile';
import os
os.environ['XDG_CACHE_HOME']=str(dest/'cache')
proc=subprocess.Popen(['libreoffice','-env:UserInstallation='+profile.as_uri(),'--headless','--nologo','--nodefault','--norestore','--accept=pipe,name='+pipe+';urp;StarOffice.ComponentContext'],stdout=(dest/'office_stdout.txt').open('w'),stderr=(dest/'office_stderr.txt').open('w'))
ctx0=uno.getComponentContext();resolver=ctx0.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',ctx0)
for _ in range(150):
 try:ctx=resolver.resolve('uno:pipe,name='+pipe+';urp;StarOffice.ComponentContext');break
 except Exception:time.sleep(.1)
else:raise RuntimeError('UNO startup failed')
desktop=ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',ctx)
props=(prop('Hidden',True),prop('MacroExecutionMode',0),prop('UpdateDocMode',0))
def annotations(d):
 fields=d.TextFields.createEnumeration();out=[]
 while fields.hasMoreElements():
  x=fields.nextElement()
  if x.supportsService('com.sun.star.text.TextField.Annotation'):out.append({'author':x.Author,'content':x.Content})
 return sorted(out,key=lambda x:(x['author'],x['content']))
def render(d,name):d.storeToURL((dest/name).as_uri(),(prop('FilterName','writer_pdf_Export'),prop('Overwrite',False)))
d=None
try:
 shutil.copy2(a.input, dest/'working.docx')
 d=desktop.loadComponentFromURL((dest/'working.docx').as_uri(),'_blank',0,props)
 if d is None:raise RuntimeError('Writer did not open input')
 before={'redlines':d.Redlines.Count,'comments':annotations(d),'text':d.Text.String,'tables':d.TextTables.Count}
 render(d,'submitted_markup.pdf')
 # A real native edit to a fresh appended paragraph; no automatic formula is relevant to this task.
 cursor=d.Text.createTextCursor();cursor.gotoStart(False);token='Native editability probe P23: review note inserted on a calibration copy.';d.Text.insertString(cursor,token+'\n',False)
 d.storeAsURL((dest/'edited.docx').as_uri(),(prop('FilterName','Office Open XML Text'),prop('Overwrite',False)));d.close(True);d=None
 d=desktop.loadComponentFromURL((dest/'edited.docx').as_uri(),'_blank',0,props);after={'redlines':d.Redlines.Count,'comments':annotations(d),'text':d.Text.String,'tables':d.TextTables.Count};render(d,'edited.pdf');d.close(True);d=None
 # Writer's PDF export may show revisions despite the view toggle. Render an
 # explicitly derived current-view copy; original revisions remain untouched.
 from check import current_view
 (dest/'current_view.docx').write_bytes(current_view(a.input).getvalue())
 d=desktop.loadComponentFromURL((dest/'current_view.docx').as_uri(),'_blank',0,props)
 render(d,'submitted.pdf');d.close(True);d=None
 import fitz
 pdf=fitz.open(dest/'submitted.pdf');pages=[]
 for i,p in enumerate(pdf):
  p.get_pixmap(matrix=fitz.Matrix(1.0,1.0)).save(dest/f'page-{i+1:02}.png');pages.append(p.get_text())
 (dest/'submitted_text.txt').write_text('\n'.join(pages))
 result={'render_view':'current recommendation; insertions included, deletions excluded; submitted_markup.pdf retains original markup','opened':True,'saved':(dest/'edited.docx').exists(),'edit_persisted':token in after['text'],'pdf_pages_positive':len(pdf)>0,'page_count':len(pdf),'comments_retained_after_reopen':before['comments']==after['comments'],'before':before,'after':after,'macro_mode':0,'macro_mode_meaning':'NEVER_EXECUTE','input_sha256':hashlib.sha256(a.input.read_bytes()).hexdigest(),'formula_edit':'not_applicable: DOCX policy and CSV records; no computational workbook'}
 (dest/'observation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
finally:
 if d is not None:
  try:d.close(True)
  except Exception:pass
 desktop.terminate()
 try:proc.wait(timeout=10)
 except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=10)
