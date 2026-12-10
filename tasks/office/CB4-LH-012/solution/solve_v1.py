"""Alternate serialization controls; frozen reference business formulae are retained."""
from pathlib import Path
import os,sys,subprocess,json,re
import openpyxl
from docx import Document
P=Path(__file__).parent;out=Path(os.environ.get('CB_OUTPUT','/workspace/output'));mode=os.environ.get('CB_CONTROL','reference')
new={'boolean_valid','boolean_wrong_polarity','boolean_invalid','word_boolean_wrong_polarity'}
if mode not in new:raise SystemExit(subprocess.call([sys.executable,str(P/'frozen-solve.py')]))
env=dict(os.environ,CB_CONTROL='reference');subprocess.run([sys.executable,str(P/'frozen-solve.py')],env=env,check=True)
fields=json.loads((P/'semantic_fields.json').read_text());w=openpyxl.load_workbook(out/'programme.xlsx');values=openpyxl.load_workbook(P/'payload/reference.xlsx',data_only=True)
# SUM(range) ignores native logical cells; explicit numeric coercion preserves totals.
# Numeric comparisons similarly coerce logical operands, retaining their exact truth.
for s in w:
 for row in s:
  for c in row:
   if c.data_type=='f':
    c.value=re.sub(r'\bSUM\(([^(),]+)\)',r'SUMPRODUCT(1*(\1))',c.value)
    c.value=re.sub(r'(?<![A-Za-z0-9_])([A-Z]+[0-9]+)=1\b',r'N(\1)=1',c.value)
for key,pair in fields.items():
 sn,addr=key.split('!');c=w[sn][addr];raw=c.value;expr=str(raw)[1:]if c.data_type=='f'else ('"'+raw+'"'if isinstance(raw,str)else str(raw));expected=values[sn][addr].value
 if type(expected)in(int,float,bool):c.value='=(('+expr+')<>0)'
 else:c.value='=(('+expr+')="'+str(expected if str(expected).lower()==pair[0] else pair[0].upper())+'")'
first=next(iter(fields));sn,addr=first.split('!')
if mode=='boolean_wrong_polarity':w[sn][addr]='=NOT('+w[sn][addr].value[1:]+')'
if mode=='boolean_invalid':w[sn][addr]='="UNKNOWN"'
w.save(out/'programme.xlsx')
if (P/'payload/protocol.json').exists():
 cfg=json.loads((P/'payload/protocol.json').read_text());d=Document(out/'approval.docx');flipped=False
 for spec in cfg['memo_tables']:
  table=next(t for t in d.tables if [c.text for c in t.rows[0].cells]==spec['headers'])
  for row,r in zip(table.rows[1:],range(spec['first'],spec['last']+1)):
   for cell,col in zip(row.cells,spec['columns']):
    key=spec['sheet']+'!'+openpyxl.utils.get_column_letter(col)+str(r)
    if key not in fields:continue
    raw=values[spec['sheet']].cell(r,col).value;truth=bool(raw)if type(raw)in(int,float,bool)else str(raw).lower()==fields[key][0]
    if mode=='word_boolean_wrong_polarity' and not flipped:truth=not truth;flipped=True
    cell.text='TRUE'if truth else'FALSE'
 d.save(out/'approval.docx')
 if mode=='word_boolean_wrong_polarity':assert flipped
