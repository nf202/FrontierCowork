"""Presentation-only repair. No public input, facts, formulas or rubric edits."""
from copy import copy
import math, unicodedata
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.pagebreak import Break, RowBreak, ColBreak
from openpyxl.worksheet.page import PageMargins
from openpyxl.utils import get_column_letter


def height(text, width, size=11):
    if text is None:return 24
    lines=0
    for para in str(text).split('\n'):
        units=sum(2.2 if unicodedata.east_asian_width(c) in 'WF' else 1.08 for c in para)
        lines+=max(1,math.ceil(units/max(5,width-3)))
    return max(28,lines*max(16,size*1.45)+10)


def page(ws, widths, landscape=True, a3=True, header=1):
    # Replace stale dimensions, including old alternative column widths.
    ws.column_dimensions.clear()
    for col,width in enumerate(widths,1):ws.column_dimensions[get_column_letter(col)].width=width
    ws.sheet_properties.pageSetUpPr.fitToPage=True
    ws.page_setup.orientation='landscape' if landscape else 'portrait'
    ws.page_setup.paperSize=ws.PAPERSIZE_A3 if a3 else ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth=1;ws.page_setup.fitToHeight=0
    ws.page_setup.scale=None
    ws.page_margins=PageMargins(left=.3,right=.3,top=.4,bottom=.4,header=.15,footer=.15)
    ws.print_options.horizontalCentered=True
    ws.print_area=f'A1:{get_column_letter(len(widths))}{ws.max_row}'
    ws.print_title_rows=f'{header}:{header}'
    ws.row_breaks=RowBreak();ws.col_breaks=ColBreak()
    ws.sheet_view.showGridLines=False
    ws.oddFooter.center.text=ws.title+' | &P / &N'
    for row in ws:
        required=28
        for cell in row:
            cell.alignment=Alignment(vertical='top',wrap_text=True,shrink_to_fit=False)
            required=max(required,height(cell.value,widths[cell.column-1],cell.font.sz or 11))
        ws.row_dimensions[row[0].row].height=required
    for cell in ws[header]:
        cell.font=Font(name=cell.font.name or 'Calibri',size=11,bold=True,color='FFFFFF')
        cell.fill=PatternFill('solid',fgColor='244562')


def claim_cards(ws):
    # Preserve every source field verbatim, including negative-case contradictions.
    rows=list(ws.values)
    if rows[0][0]=='Field':
        starts=[i for i,row in enumerate(rows,1) if row[0]=='Claim']
    else:
        headers=rows[0]
        ws.delete_rows(1,ws.max_row)
        ws.row_dimensions.clear()
        ws.append(['Field','Content'])
        starts=[]
        for record in rows[1:]:
            starts.append(ws.max_row+1)
            for label,value in zip(headers,record):ws.append([label,value])
    ws.auto_filter.ref=None;ws.freeze_panes='B2'
    page(ws,[23,56],landscape=False,a3=False)
    # One claim block per sheet page is a layout choice, never an acceptance gate.
    for start in starts:
        for cell in ws[start]:
            cell.font=Font(name='Calibri',size=12,bold=True,color='FFFFFF')
            cell.fill=PatternFill('solid',fgColor='244562')
        if start>2:ws.row_breaks.append(Break(id=start-1))


def apply(wb):
    for ws in wb:
        if ws.title in ['Claim_review','Claim_handoff']:
            claim_cards(ws);continue
        if ws.title=='Cash_chart':
            page(ws,[33,35,35,35])
            for r in [4,5,6]:
                if not any(str(x)==f'A{r}:D{r}' for x in ws.merged_cells.ranges):ws.merge_cells(f'A{r}:D{r}')
                ws.row_dimensions[r].height=32
            for ch in ws._charts:
                ch.anchor='A8';ch.width=25;ch.height=13
            ws.print_area='A1:D34';ws.page_setup.fitToHeight=1
            continue
        presets={
            'Original':[12,30,20,65], 'Bridge':[10,28,15,16,15,17,17,17,65],
            'Indicators':[12,18,18,18,12,22,18,18,26],
            'Protected_Context':[32,95], 'Guide':[28,110], 'Checks':[10,36,15,15,15,10,17,20,17,17,17,17],
            'Presentation_bridge':[10,28,15,18,18,24,22,75],
            'Adjustment_detail':[10,48,14,18,14,27,55,22],
            'Research_notes':[28,110], 'Evidence':[12,62,55,50],
            'Stock_flow_evidence':[30,12,34,14,16,14,24,60], 'Readme':[28,100]
        }
        if ws.title=='Differences':
            header=2 if ws['A1'].value.startswith('合法替代') else 1
            m={'Year':10,'Metric':28,'Original':15,'Note2 baseline':16,'Restated':15,'Presentation gap':17,'Restatement delta':17,'Total delta':17,'Evidence':65}
            widths=[m[c.value] for c in ws[header]]
            # Alternative title must span the whole reordered table.
            if header==2:ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=9)
            page(ws,widths,header=header)
            ws.row_dimensions[1].height=32
            if header==2:
                for row in ws.iter_rows(min_row=2):
                    for cell in row:
                        cell.alignment=Alignment(vertical='top',wrap_text=True,shrink_to_fit=False,horizontal='right' if isinstance(cell.value,(int,float)) else 'left',indent=1)
                        label=ws.cell(2,cell.column).value
                        if cell.row>2 and isinstance(cell.value,(int,float)):
                            cell.number_format='0' if label=='Year' else '#,##0.0;[Red](#,##0.0)'
                ws.row_dimensions[2].height=46
        else:page(ws,presets.get(ws.title,[24]*ws.max_column))
    return wb
