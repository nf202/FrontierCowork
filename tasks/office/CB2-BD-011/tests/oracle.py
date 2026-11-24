from pathlib import Path
from datetime import date
from openpyxl.utils.datetime import from_excel
from openpyxl.utils import get_column_letter
import json
from receipts_engine import evaluate as calculate
M=json.loads((Path(__file__).parent/'receipts-mapping.json').read_text())
NUMERIC={'net_receipts','eligible','required','base_receipts','division_removed','division_added','receipts','weeks_ok','included','numerator','denominator','factor','average','contribution','aggregate','review_threshold','issue_count'}
def evaluate(book):
 settings={row[0]:row[1]for row in book['Settings']};settings['certification_date']=from_excel(settings['certification_date']).date().isoformat();x={'settings':settings}
 for group,sh in M['tables'].items():
  x[group]=[]
  for row in book[sh]:
   rec=dict(zip(M['fields'][group],row))
   for k,v in rec.items():
    if k in M['dates']:rec[k]=from_excel(v).date().isoformat()if isinstance(v,(int,float))else v.isoformat()if isinstance(v,date)else v or ''
    elif k in M['numbers']:rec[k]=str(v)
   x[group].append(rec)
 result=calculate(x);out={}
 for group,records in result.items():
  sh='Close'if group=='group'else M['tables'][group];records=[records]if group=='group'else records
  for rr,rec in enumerate(records,2):
   for field,v in rec.items():
    if field not in M['headers'][sh]:continue
    if field in NUMERIC:v=float(v)
    out[sh+'!'+get_column_letter(M['headers'][sh].index(field)+1)+str(rr)]=v
 return out
