"""Shared UNO table reader: declared columns and actual used rows, no layout cap."""
import math

def column_index(s):
    value=0
    for c in s.upper():
        if not 'A' <= c <= 'Z':raise ValueError('invalid column binding')
        value=value*26+ord(c)-64
    return value-1

def clean(value):
    if value=='' or isinstance(value,str) and value.startswith(('#N/A','#VALUE!','#DIV/0!')):return None
    return None if isinstance(value,float) and not math.isfinite(value) else value

def rows(doc,spec):
    sheet=doc.Sheets.getByName(spec['sheet']);columns=spec['columns'];header=int(spec.get('header_row',1))
    cursor=sheet.createCursor();cursor.gotoEndOfUsedArea(False);last=cursor.RangeAddress.EndRow
    if last<header:return []
    raw=sheet.getCellRangeByPosition(0,header,max(column_index(c) for c in columns.values()),last).getDataArray()
    result=[]
    for index,line in enumerate(raw,start=header+1):
        row={k:clean(line[column_index(c)]) for k,c in columns.items()}
        if any(v is not None for v in row.values()):result.append({'row':index,'values':row})
    return result

def source_spec(bindings):
    return {'sheet':bindings.get('source_sheet','Source'),'header_row':bindings.get('source_header_row',1),'columns':bindings['source_columns']}
