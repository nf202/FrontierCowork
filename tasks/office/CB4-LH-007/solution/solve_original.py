from pathlib import Path
import os,shutil,json
import openpyxl
from docx import Document
from docx.shared import Inches,Pt
P=Path(__file__).resolve().parent/'payload';out=Path(os.environ.get('CB_OUTPUT','/workspace/output'));out.mkdir(parents=True,exist_ok=True);control=os.environ.get('CB_CONTROL','reference');cfg=json.loads((P/'protocol.json').read_text())
if control=='unchanged':shutil.copy2(P/'starter.xlsx',out/'programme.xlsx');Document().save(out/'approval.docx');raise SystemExit
base='equivalent_valid' if control=='equivalent_valid' else 'reference';shutil.copy2(P/(base+'.xlsx'),out/'programme.xlsx');w=openpyxl.load_workbook(out/'programme.xlsx');values=openpyxl.load_workbook(out/'programme.xlsx',data_only=True)
if control not in ['reference','equivalent_valid']:
    for key,value in cfg['negative_controls'][control].items():sn,cell=key.split('!');w[sn][cell]=value
    w.save(out/'programme.xlsx')
elif control=='equivalent_valid':w[cfg['memo_tables'][0]['sheet']].row_dimensions[300].hidden=True;w.save(out/'programme.xlsx')
d=Document();sec=d.sections[0];sec.top_margin=sec.bottom_margin=Inches(.55);d.styles['Normal'].font.name='Arial';d.styles['Normal'].font.size=Pt(9)
d.add_paragraph(cfg['title'],style='Title')
for paragraph in cfg['reference_memo']:d.add_paragraph(paragraph)
for spec in cfg['memo_tables']:
    d.add_paragraph(spec['sheet'],style='Heading 2');t=d.add_table(rows=1,cols=len(spec['headers']));t.style='Light Shading Accent 1'
    for cell,text in zip(t.rows[0].cells,spec['headers']):cell.text=text
    rows=list(range(spec['first'],spec['last']+1))
    if control=='equivalent_valid':rows.reverse()
    for r in rows:
        for cell,col in zip(t.add_row().cells,spec['columns']):
            value=values[spec['sheet']].cell(r,col).value
            key=spec['sheet']+'!'+openpyxl.utils.get_column_letter(col)+str(r)
            digits=6 if cfg.get('cell_tolerances',{}).get(key,.005)<.001 else 0 if key in cfg.get('exact_cells',[]) else 2
            cell.text=f'{value:,.{digits}f}' if isinstance(value,(int,float)) else '' if value is None else str(value)
d.save(out/'approval.docx')
