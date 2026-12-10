"""Trusted native Calc/Writer readback and include_estimated edit."""
from pathlib import Path
import argparse,json,subprocess,time,uuid,os
import uno
from com.sun.star.beans import PropertyValue
def prop(k,v):p=PropertyValue();p.Name=k;p.Value=v;return p
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--result',type=Path,required=True);ap.add_argument('--include',type=int);a=ap.parse_args();out=a.out.resolve();binding=json.loads((out/'bindings.json').read_text())
    name='p40probe_'+uuid.uuid4().hex;proc=subprocess.Popen(['libreoffice','-env:UserInstallation='+Path(os.environ.get('TMPDIR','/tmp'),name).as_uri(),'--headless','--nologo','--nodefault','--norestore','--accept=pipe,name='+name+';urp;StarOffice.ComponentContext'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    ctx=uno.getComponentContext();resolver=ctx.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',ctx)
    for _ in range(150):
        try:remote=resolver.resolve('uno:pipe,name='+name+';urp;StarOffice.ComponentContext');break
        except Exception:time.sleep(.1)
    else:raise RuntimeError('office startup failed')
    desktop=remote.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',remote);doc=None;writer=None
    try:
        doc=desktop.loadComponentFromURL((out/'analysis.ods').as_uri(),'_blank',0,(prop('Hidden',True),prop('MacroExecutionMode',0),prop('UpdateDocMode',0)));p=binding['parameters']['include_estimated'];cell=doc.Sheets.getByName(p['sheet']).getCellRangeByName(p['cell'])
        if a.include is not None:cell.Value=a.include;doc.store()
        record={'calc_service':doc.supportsService('com.sun.star.sheet.SpreadsheetDocument'),'include_estimated':cell.Value,'tables':{},'charts':[],'report_headers':binding.get('report_headers',{})}
        for table in ['monthly','annual']:
            b=binding[table];s=doc.Sheets.getByName(b['sheet']);rng=s.getCellRangeByName(b['range']);record['tables'][table]={'values':rng.getDataArray(),'formulas':rng.getFormulaArray(),'sheet_index':rng.RangeAddress.Sheet,'pivot_count':s.DataPilotTables.Count}
        for s in doc.Sheets:
            for name in s.Charts.ElementNames:
                chart=s.Charts.getByName(name);record['charts'].append({'name':name,'sheet':s.Name,'ranges':[{'sheet':r.Sheet,'start_row':r.StartRow,'end_row':r.EndRow,'start_column':r.StartColumn,'end_column':r.EndColumn} for r in chart.Ranges]})
        doc.calculateAll()
        for table in ['monthly','annual']:
            b=binding[table];record['tables'][table]['recalculated']=doc.Sheets.getByName(b['sheet']).getCellRangeByName(b['range']).getDataArray()
        doc.close(True);doc=None
        writer=desktop.loadComponentFromURL((out/'report.docx').as_uri(),'_blank',0,(prop('Hidden',True),prop('MacroExecutionMode',0),prop('UpdateDocMode',0)));record['writer_service']=writer.supportsService('com.sun.star.text.TextDocument');record['writer_text']=writer.Text.String;record['writer_tables']=[writer.TextTables.getByName(n).getDataArray() for n in writer.TextTables.ElementNames];writer.storeToURL((out/'native_reopened.pdf').as_uri(),(prop('FilterName','writer_pdf_Export'),prop('Overwrite',True)));writer.close(True);writer=None
        import fitz
        pdf=fitz.open(out/'report.pdf');record['pdf_pages']=len(pdf);record['pdf_text']='\n'.join(p.get_text() for p in pdf);record['pdf_words']=[p.get_text('words') for p in pdf];
        render=out/'render';render.mkdir(exist_ok=True)
        for i,page in enumerate(pdf):page.get_pixmap(matrix=fitz.Matrix(1.3,1.3)).save(str(render/f'report-{i+1}.png'))
        pdf.close()
        reopened=fitz.open(out/'native_reopened.pdf');record['reopened_pdf_text']='\n'.join(p.get_text() for p in reopened)
        for i,page in enumerate(reopened):page.get_pixmap(matrix=fitz.Matrix(1.3,1.3)).save(str(render/f'reopened-{i+1}.png'))
        reopened.close()
        try:
            svg=fitz.open(out/'seasonality.svg');svg[0].get_pixmap().save(str(render/'seasonality.png'));svg.close()
        except Exception as ex:
            record['svg_render_pending']='UnsupportedRepresentation: SVG render requires native semantic review: '+str(ex)
        record['macro_execution_mode']=0
        a.result.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    finally:
        for d in [doc,writer]:
            if d is not None:d.close(True)
        desktop.terminate()
        try:proc.wait(timeout=10)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
if __name__=='__main__':main()
