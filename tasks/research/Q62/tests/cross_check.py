"""Read native ODS and DOCX content; ignore cosmetic layout and serialized XML order."""
import zipfile,json,re,math
from pathlib import Path
from xml.etree import ElementTree as ET
from semantic_keys import canonical_field
NS={'table':'urn:oasis:names:tc:opendocument:xmlns:table:1.0','office':'urn:oasis:names:tc:opendocument:xmlns:office:1.0','text':'urn:oasis:names:tc:opendocument:xmlns:text:1.0','w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
def cellval(e):
 date=e.get('{'+NS['office']+'}date-value')
 if date is not None:return date[:10]
 boolean=e.get('{'+NS['office']+'}boolean-value')
 if boolean is not None:return boolean.lower()=='true'
 val=e.get('{'+NS['office']+'}value')
 if val is not None:return float(val)
 return '\n'.join(''.join(p.itertext()) for p in e.findall('.//text:p',NS))
def colidx(c):
 n=0
 for char in c.upper():n=n*26+ord(char)-64
 return n-1
def canonical_table(binding,expected,q):
 declared=binding['table']
 primary={'Q57':'station_summary','Q58':'scenario_summary' if 'scenario_summary' in expected else 'site_month','Q59':'converted','Q60':'summary','Q62':'quarterly','Q63':'estimates','Q64':'rates'}[q]
 # The contract also names the physical SQLite table "summary". Resolve
 # that unambiguous binding spelling; all actual entities and values remain checked.
 if declared not in [primary,'summary'] or primary not in expected:
  raise ValueError('bindings.table does not identify the declared main table: '+str(declared))
 return primary

def decode_collection_cells(rows):
 for row in rows:
  for field in ['sites','members']:
   if isinstance(row.get(field),str):
    try:row[field]=json.loads(row[field])
    except json.JSONDecodeError:pass
 return rows

def native_tables(folder,expected,q):
 folder=Path(folder);b=json.loads((folder/'bindings.json').read_text());table=canonical_table(b,expected,q);headers=b['columns'];hr=int(b['header_row'])-1
 with zipfile.ZipFile(folder/'analysis.ods') as z:root=ET.fromstring(z.read('content.xml'))
 sheet=next(e for e in root.findall('.//table:table',NS) if e.get('{'+NS['table']+'}name')==b['workbook_sheet']);grid=[]
 for row in sheet.findall('table:table-row',NS):
  vals=[]
  for e in row:
   if e.tag.rsplit('}',1)[-1] not in ['table-cell','covered-table-cell']:continue
   repeated=min(int(e.get('{'+NS['table']+'}number-columns-repeated','1')),256);vals.extend([cellval(e)]*repeated)
  count=min(int(row.get('{'+NS['table']+'}number-rows-repeated','1')),len(expected[table])+5);grid.extend([vals]*count)
  if len(grid)>len(expected[table])+hr+10:break
 width=max(colidx(c) for c in headers.values());rs=[]
 for vals in grid[hr+1:]:
  vals=vals+['']*(width+1-len(vals));r={k:vals[colidx(c)] for k,c in headers.items()}
  if all(v=='' for v in r.values()):continue
  # Numeric absence legitimately represented by empty cached cell.
  for k in ['mean','rank','peak_m','plotted_mean','fee_per_kl','expenditure_per_household','start','end','delta_pp','relative_pct','mean_mag','median_depth']:
   if k in r and r[k]=='':r[k]=None
  for k in ['sites','members']:
   if k in r and isinstance(r[k],str):
    try:r[k]=json.loads(r[k])
    except json.JSONDecodeError:pass
  rs.append(r)
 with zipfile.ZipFile(folder/'report.docx') as z:doc=ET.fromstring(z.read('word/document.xml'))
 tabs=doc.findall('.//w:tbl',NS);tab=tabs[int(b.get('docx_table_index',0))];matrix=[]
 for row in tab.findall('w:tr',NS):matrix.append([''.join(t.text or '' for t in c.findall('.//w:t',NS)) for c in row.findall('w:tc',NS)])
 return table,rs,matrix

def verify_docx_numbers(matrix,expected,q):
 keys,values={
  'Q57':(['station'],['event_count','event_hours','peak_m']),
  'Q58':(['site','month'],['mean','coverage']),
  'Q59':(['site','label'],['flow','flow_m3s']),
  'Q60':(['geo'],['start','end','delta_pp','relative_pct','rank']),
  'Q62':(['quarter'],['count','mean_mag','median_depth']),
  'Q63':(['policy','panel','month'],['n','mean']),
  'Q64':(['region','year'],['fee_per_kl','expenditure_per_household'])}[q]
 def entity(k,v):
  if k in ['policy','label']:return str(float(v))
  if k=='quarter' and q=='Q62':
   from semantic_keys import canonical_quarter_2023
   return canonical_quarter_2023(v)
  return canonical_field(k,v)
 hdr=matrix[0];problems=[]
 composite=None
 if not all(k in hdr for k in keys):
  # The supplied editable template itself uses one "entity" column. A
  # complete, unambiguous region/year (or other task key) is equivalent to
  # separate key columns; never reject it merely for the column layout.
  from native_check import entity_key
  wanted={tuple(entity(k,r[k]) for k in keys) for r in expected}
  for col in range(len(hdr)):
   try:found={entity_key(row[col],q) for row in matrix[1:] if len(row)==len(hdr)}
   except (ValueError,IndexError):continue
   if found==wanted:composite=col;break
 for field in (keys if composite is None else [])+values:
  if field not in hdr:problems.append('missing_column:'+field)
 if problems:return problems
 lookup={(entity_key(row[composite],q) if composite is not None else tuple(entity(k,row[hdr.index(k)]) for k in keys)):row for row in matrix[1:] if len(row)==len(hdr)}
 for er in expected:
  key=tuple(entity(k,er[k]) for k in keys);r=lookup.get(key)
  if r is None:problems.append('missing_entity:'+str(key));continue
  for field in values:
   x=r[hdr.index(field)].strip();v=er[field]
   if v is None:
    if x.lower() not in ['', 'na','n/a','null','missing','—','-','不可估计']:problems.append(str(key)+':'+field+':not_null')
   else:
    try:
     from decimal import Decimal
     numeric=x.replace(',','').replace('%','');a=float(numeric);a=a/100 if '%' in x else a
     # Respect the displayed precision and percentage notation, rather than a format-specific hard gate.
     tolerance=.500001*10**Decimal(numeric).as_tuple().exponent/(100 if '%' in x else 1)
     if not math.isfinite(a) or abs(a-float(v))>max(1e-6,tolerance):problems.append(str(key)+':'+field)
    except ValueError:problems.append(str(key)+':'+field+':not_numeric')
 return problems
