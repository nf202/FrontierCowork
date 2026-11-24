"""Publicly documented equivalent delivery formats; no author imports."""
import json,re
from pathlib import Path

STATUS_ALIASES={
 'trace_status':{'linked_internal':'linked_internal','unresolved':'unresolved','completed':'linked_internal','open':'unresolved'},
 'quantity_status':{'balanced':'balanced','needs_review':'needs_review','completed':'balanced','open':'needs_review'}}
EXCEPTION_PREFIXES={'trace_link','return_unmapped','adjustment_unsigned','count_variance','contact_missing','dispatch_conflict','dispatch_missing_selected_revision'}
def status(field,value):
 return STATUS_ALIASES[field].get(str(value).strip().lower())
def exception_codes(value):
 if not isinstance(value,list):raise ValueError('exceptions must be an array')
 result=set()
 for entry in value:
  if isinstance(entry,dict):
   code=entry.get('code')
   if isinstance(code,str) and ':' not in code:code=code+':'+str(entry.get('entity_id',''))
  else:code=entry
  if not isinstance(code,str) or ':' not in code:raise ValueError('Exception requires code and entity ID')
  prefix,entity=code.strip().split(':',1)
  if prefix not in EXCEPTION_PREFIXES or not entity.strip():raise ValueError('Unknown or incomplete exception code')
  result.add(prefix+':'+entity.strip())
 return result
def customer_ids(value):
 if isinstance(value,str):
  text=value.strip()
  value=json.loads(text) if text.startswith('[') else re.split('[;,\n]+',text)
 if not isinstance(value,list) or not value or any(not isinstance(v,str) or not v.strip() for v in value):raise ValueError('business_customers requires IDs, not a count')
 return {v.strip() for v in value}
def source_path(value):
 if not isinstance(value,str):raise ValueError('source_file must be text')
 value=value.strip()
 for prefix in ['/workspace/input/trace/','input/trace/']:
  if value.startswith(prefix):value=value[len(prefix):];break
 path=Path(value)
 if path.is_absolute() or '..' in path.parts or not value:raise ValueError('source_file must identify a trace input')
 return path.as_posix()
def _entry(source,number,record):
 source=source_path(source)
 if isinstance(number,bool) or int(number)!=float(number) or int(number)<1:raise ValueError('Invalid source row_number')
 if isinstance(record,str):record=json.loads(record)
 if not isinstance(record,(dict,list)):raise ValueError('Raw source record must retain the original object/array')
 return source,int(number),json.dumps(record,sort_keys=True)
def _array(entries):
 if not isinstance(entries,list):raise ValueError('input_rows must be an array')
 result=[]
 for item in entries:
  if not isinstance(item,dict):raise ValueError('Each input row must be an object')
  result.append(_entry(item['source_file'],item['row_number'],item['raw_record'] if 'raw_record' in item else item['raw_record_json']))
 return result
def _source_records(mapping):
 if not isinstance(mapping,dict):raise ValueError('source_records must be keyed by input path')
 rows=[]
 for name,value in mapping.items():
  path=source_path(name)
  if path.endswith('.csv'):
   if not isinstance(value,list):raise ValueError('CSV source_records value must be an array in source row order')
   rows.extend(_entry(path,n,item) for n,item in enumerate(value,2))
  elif path.endswith('.json'):rows.append(_entry(path,1,value))
  else:raise ValueError('Only CSV/JSON source records are specified')
 return rows
def _payload(value):
 if isinstance(value,list):return _array(value)
 if not isinstance(value,dict):raise ValueError('Detail register must be an object or input-row array')
 rows=[]
 if 'input_rows' in value:rows.extend(_array(value['input_rows']))
 if 'source_records' in value:rows.extend(_source_records(value['source_records']))
 return rows
def detailed_rows(workbook,register,output):
 """Collect complete details across arbitrary named sheets and JSON registers.

 Repeated equal records may be represented in both places. Contradictions
 under one source path/row are not silently resolved by choosing a location.
 """
 rows=[]
 for ws in workbook:
  headers=[cell.value for cell in ws[1]]
  raw='raw_record_json' if 'raw_record_json' in headers else 'raw_record' if 'raw_record' in headers else None
  if raw and 'source_file' in headers and 'row_number' in headers:
   for row in ws.iter_rows(min_row=2,values_only=True):
    values={name:row[i] for i,name in enumerate(headers) if name is not None}
    if values.get('source_file') in (None,''):continue
    rows.append(_entry(values['source_file'],values['row_number'],values[raw]))
 rows.extend(_payload(register))
 if 'detail_register' in register:
  rel=Path(register['detail_register']);root=Path(output).resolve()
  if rel.is_absolute() or '..' in rel.parts:raise ValueError('detail_register must be inside output')
  path=root/rel
  if path.is_symlink() or not path.resolve().is_relative_to(root) or path.suffix.lower()!='.json':raise ValueError('detail_register must be an ordinary output JSON file')
  rows.extend(_payload(json.loads(path.read_text())))
 keyed={}
 for source,number,record in rows:
  key=(source,number)
  if key in keyed and keyed[key]!=record:raise ValueError('Contradictory source details: '+source+':'+str(number))
  keyed[key]=record
 return [(source,number,record) for (source,number),record in keyed.items()]
