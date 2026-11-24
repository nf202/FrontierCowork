"""Read-only Writer PDF helper; source document is never saved or modified."""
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
 with tempfile.TemporaryDirectory(prefix='native-writer-') as tmp:
  tmp=Path(tmp);staged=tmp/source.name;shutil.copyfile(source,staged);pipe='writer_'+uuid.uuid4().hex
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
    assert doc is not None and doc.supportsService('com.sun.star.text.TextDocument')
    result['office_version']=subprocess.check_output(['soffice','--version'],text=True).strip()
    fields=doc.getTextFields();fields.refresh()
    indexes=doc.getDocumentIndexes()
    for i in range(indexes.getCount()):indexes.getByIndex(i).update()
    fields.refresh()
    result['field_update']='in_memory_textfields_refresh_and_document_indexes_update'
    result['index_count']=indexes.getCount()
    (out/'document-text.txt').write_text(doc.getText().getString(),encoding='utf-8')
    field_records=[];en=fields.createEnumeration()
    while en.hasMoreElements():
     field=en.nextElement();record={'services':list(field.getSupportedServiceNames()),'text':field.getAnchor().getString()}
     for key in ('SourceName','ReferenceFieldPart','SequenceNumber','Content','NumberingType'):
      try:
       value=field.getPropertyValue(key)
       if isinstance(value,(str,int,float,bool)) or value is None:record[key]=value
      except Exception:pass
     field_records.append(record)
    (out/'native-fields.json').write_text(json.dumps(field_records,indent=2),encoding='utf-8')
    paragraph_records=[]
    def scan_text(text_object,context):
     iterator=text_object.createEnumeration()
     while iterator.hasMoreElements():
      item=iterator.nextElement()
      if item.supportsService('com.sun.star.text.TextTable'):
       for name in item.getCellNames():scan_text(item.getCellByName(name),context+'/'+item.getName()+'/'+name)
      elif item.supportsService('com.sun.star.text.Paragraph'):
       rec={'context':context,'text':item.getString(),'literal':''}
       try:rec['label']=item.getPropertyValue('ListLabelString')
       except Exception:rec['label']=''
       portions=item.createEnumeration()
       while portions.hasMoreElements():
        portion=portions.nextElement()
        try:is_field=portion.getPropertyValue('TextPortionType')=='TextField'
        except Exception:is_field=False
        if not is_field:rec['literal']+=portion.getString()
       paragraph_records.append(rec)
    scan_text(doc.getText(),'body')
    (out/'native-paragraphs.json').write_text(json.dumps(paragraph_records,indent=2),encoding='utf-8')
    pdf=out/'render.pdf';assert not pdf.exists()
    doc.storeToURL(pdf.as_uri(),(prop('FilterName','writer_pdf_Export'),prop('Overwrite',False)))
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
 p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--out',required=True);p.add_argument('--mode',choices=['pdf_only'],required=True);a=p.parse_args()
 result=run(a.source,a.out,a.mode);Path(a.out,'native-result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
