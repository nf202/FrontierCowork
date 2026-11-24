from pathlib import Path
import os,runpy,json,openpyxl
from docx import Document
HERE=Path(__file__).resolve().parent
mode=os.environ.get('CB_CONTROL','reference')
extra=['boolean_text','boolean_native','boolean_wrong','boolean_invalid','percent_equivalent','percent_wrongscale']
if mode not in extra:
    runpy.run_path(str(HERE/'solve_original.py'),run_name='__main__')
else:
    os.environ['CB_CONTROL']='reference'
    runpy.run_path(str(HERE/'solve_original.py'),run_name='__main__')
    out=Path(os.environ.get('CB_OUTPUT','/workspace/output'))
    w=openpyxl.load_workbook(out/'programme.xlsx')
    scope=json.loads((HERE/'boolean_scope.json').read_text())
    for key in scope:
        sn,cell=key.split('!');old=w[sn][cell].value
        expression=old[1:] if isinstance(old,str) and old.startswith('=') else str(int(old))
        w[sn][cell]=('=('+expression+')=1') if mode=='boolean_native' else '=IF(('+expression+')=1," Yes "," No ")'
    # Preserve business calculations when displayed decision flags use text/bool.
    native = mode == 'boolean_native'
    for row in range(2,w['Waitlist'].max_row+1):
        old=openpyxl.load_workbook(HERE/'payload/reference.xlsx')['Waitlist'][f'F{row}'].value
        expression=old[1:].replace(f'E{row}=1', f'E{row}=TRUE' if native else f'E{row}=" Yes "')
        w['Waitlist'][f'F{row}']='=('+expression+')=1' if native else '=IF(('+expression+')=1," Yes "," No ")'
        w['Waitlist'][f'G{row}']=f'=D{row}*IF(F{row}=TRUE,1,0)' if native else f'=D{row}*IF(F{row}=" Yes ",1,0)'
    if mode in ['boolean_wrong','boolean_invalid']:
        sn,cell=scope[0].split('!');v=openpyxl.load_workbook(HERE/'payload/reference.xlsx',data_only=True)[sn][cell].value
        w[sn][cell]=('No'if v else 'Yes') if mode=='boolean_wrong' else 2
    w.save(out/'programme.xlsx')
    doc=Document(out/'approval.docx');cfg=json.loads((HERE/'payload/protocol.json').read_text()) if (HERE/'payload/protocol.json').exists() else {'memo_tables':[]}
    for spec in cfg['memo_tables']:
        table=next(t for t in doc.tables if [c.text for c in t.rows[0].cells]==spec['headers'])
        for r in range(spec['first'],spec['last']+1):
            for j,col in enumerate(spec['columns']):
                key=spec['sheet']+'!'+openpyxl.utils.get_column_letter(col)+str(r)
                if key in scope:
                    original=openpyxl.load_workbook(HERE/'payload/reference.xlsx',data_only=True)[spec['sheet']].cell(r,col).value
                    table.rows[r-spec['first']+1].cells[j].text='TRUE'if original else 'FALSE'
    if mode in ['percent_equivalent','percent_wrongscale']:
        values=openpyxl.load_workbook(HERE/'payload/reference.xlsx',data_only=True)
        for table in doc.tables:
            if [c.text for c in table.rows[0].cells]==['District code','Recent two year non-survival','Five year survival']:
                for i,row in enumerate(table.rows[1:],2):
                    for j,col in [(1,7),(2,8)]:
                        value=values['Facts'].cell(i,col).value
                        row.cells[j].text=f'{value*(100 if mode=="percent_equivalent" else 1):.10f}%'
    doc.save(out/'approval.docx')
