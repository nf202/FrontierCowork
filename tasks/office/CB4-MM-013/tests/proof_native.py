"""Native Word excerpt creation/inspection, using actual document text and run properties."""
import re
from docx import Document
from docx.shared import Pt,Inches
from docx.oxml import OxmlElement
def make(c,dest,applied):
    d=Document();s=d.sections[0];s.left_margin=s.right_margin=Inches(.7);d.styles['Normal'].font.name='Times New Roman';d.styles['Normal'].font.size=Pt(12)
    d.add_heading('1928 archival proof — scoped transcription excerpts',0)
    d.add_paragraph('Author-created transcription template keyed to selected source marks. This is not a facsimile; line-wrap hyphens are joined and each selected excerpt is isolated. Preserve unrelated wording. The original historical marked page and legend accompany this file.')
    table=d.add_table(rows=1,cols=2);table.style='Table Grid';table.rows[0].cells[0].text='Correction ID';table.rows[0].cells[1].text='Native excerpt'
    for key,anchor,code,before,after in c['marks']:
        row=table.add_row();row.cells[0].text=key;cell=row.cells[1];p=cell.paragraphs[0];yes=key in applied;text=after if yes else before
        if key=='P02':
            first=p.add_run('It does');first.font.small_caps=yes;rest=p.add_run(text[7:]);rest.font.small_caps=False
        elif key=='P12':
            a,tail=text.split('superiority');p.add_run(a);word=p.add_run('superiority');word.italic=not yes;p.add_run(tail)
        else:
            run=p.add_run(text)
            if key=='P01':run.font.size=Pt(6 if yes else 12);run.italic=yes
        row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
    d.save(dest)
def norm(text):return re.sub(r'\s+',' ',text.replace('’',"'")).strip()
def effective(run,paragraph,doc,attr):
    value=getattr(run.font,attr)
    if value is not None:return value
    for style in [run.style,paragraph.style,doc.styles['Normal']]:
        visited=set()
        while style is not None and style.style_id not in visited:
            visited.add(style.style_id);value=getattr(style.font,attr)
            if value is not None:return value
            style=style.base_style
    return False if attr!='size'else None
def observations(c,path):
    d=Document(path);cells={}
    for t in d.tables:
        for row in t.rows[1:]:
            if len(row.cells)>=2:cells[row.cells[0].text.strip()]=row.cells[1]
    results={}
    for key,anchor,code,before,after in c['marks']:
        if key not in cells:results[key]=False;continue
        cell=cells[key];text=' '.join(p.text for p in cell.paragraphs);done=norm(text)==norm(after)
        if key=='P01':
            visible=[(r,p)for p in cell.paragraphs for r in p.runs if r.text.strip()]
            done=done and bool(visible)and all(effective(r,p,d,'italic')is True and effective(r,p,d,'size')is not None and abs(effective(r,p,d,'size').pt-6)<.05 for r,p in visible)
        if key=='P02':
            offset=0;small=[];rest=[]
            for p in cell.paragraphs:
                for r in p.runs:
                    for char in r.text:
                        if not char.isspace():
                            if offset<7:small.append(effective(r,p,d,'small_caps')is True)
                            else:rest.append(not bool(effective(r,p,d,'small_caps')))
                        offset+=1
            done=done and bool(small)and all(small)and bool(rest)and all(rest)
        if key=='P12':
            complete=''.join(p.text for p in cell.paragraphs);start=complete.find('superiority');end=start+len('superiority');offset=0;roman=[]
            for p in cell.paragraphs:
                for r in p.runs:
                    if max(offset,start)<min(offset+len(r.text),end):roman.append(not bool(effective(r,p,d,'italic')))
                    offset+=len(r.text)
            done=done and bool(roman)and all(roman)
        results[key]=bool(done)
    return results,cells
def validate_release(c,path,work):
    observed,cells=observations(c,path);expected_applied={r[0]for r in work if r[9]==1};errors=[]
    for key,anchor,code,before,after in c['marks']:
        required=key in expected_applied or code in['STET','QUERY']
        if key not in cells:errors.append(key+' missing');continue
        text=' '.join(p.text for p in cells[key].paragraphs)
        if required:
            if not observed[key]:errors.append(key+' applied mark not represented natively')
        elif norm(text)!=norm(before):errors.append(key+' unauthorized content changed')
        elif key in['P01','P02','P12']and observed[key]:errors.append(key+' unauthorized formatting changed')
    return errors
