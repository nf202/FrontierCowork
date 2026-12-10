"""Generate equivalence/negative controls from frozen reference artifacts only."""
from pathlib import Path
import shutil,sys,subprocess
import openpyxl
from docx import Document
P=Path(__file__).parent
mode=sys.argv[1];out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
new_modes={'absolute_valid','mixed_convention','wrong_delta_magnitude','wrong_award','word_wrong_sign'}
if mode not in new_modes:
    raise SystemExit(subprocess.call([sys.executable,str(P/'frozen-control.py'),mode,str(out)]))
shutil.copyfile(P/'review.xlsx',out/'review.xlsx');shutil.copyfile(P/'decision-note.docx',out/'decision-note.docx')
w=openpyxl.load_workbook(out/'review.xlsx');cached=openpyxl.load_workbook(P/'review.xlsx',data_only=True)
rows={cached['Decisions'].cell(r,1).value:r for r in range(2,cached['Decisions'].max_row+1)}
negative=[r for r in rows.values() if cached['Decisions'].cell(r,7).value<0]
assert len(negative)>1
first=negative[0];awardrow=next(r for r in rows.values() if cached['Decisions'].cell(r,9).value>0)
def expression(cell):
    return str(cell.value)[1:] if cell.data_type=='f' else str(cell.value)
for r in rows.values():
    cell=w['Decisions'].cell(r,7)
    if mode in {'absolute_valid','wrong_delta_magnitude','wrong_award','word_wrong_sign'} or (mode=='mixed_convention' and r==first):
        cell.value='=ABS('+expression(cell)+')'
if mode=='wrong_delta_magnitude':
    cell=w['Decisions'].cell(first,7);cell.value='=('+expression(cell)+')+0.01'
if mode=='wrong_award':
    cell=w['Decisions'].cell(awardrow,9);cell.value='=('+expression(cell)+')+1'
w.save(out/'review.xlsx')
doc=Document(out/'decision-note.docx')
for table in doc.tables:
    if [c.text for c in table.rows[0].cells] != [c.value for c in cached['Decisions'][1]]:continue
    for row in table.rows[1:]:
        r=rows[row.cells[0].text];delta=cached['Decisions'].cell(r,7).value
        if mode!='mixed_convention' or r==first:delta=abs(delta)
        if mode=='wrong_delta_magnitude'and r==first:delta+=.01
        if mode=='word_wrong_sign'and r==first:delta=-delta
        row.cells[6].text=format(delta,'.10g')
        if mode=='wrong_award'and r==awardrow:row.cells[8].text=str(cached['Decisions'].cell(r,9).value+1)
doc.save(out/'decision-note.docx')
