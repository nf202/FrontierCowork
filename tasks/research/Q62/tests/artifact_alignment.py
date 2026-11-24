"""Read declared CSV bindings and resolve evidence files without layout assumptions."""
import csv,json,re
from pathlib import Path

TABLE_FILES={'Q57':{'normalized':'normalized.csv','events':'events.csv','overlap':'overlap.csv','station_summary':'station_summary.csv'},
             'Q59':{'digitized':'digitized.csv','converted':'converted.csv'},
             'Q63':{'site_month':'site_month.csv','estimates':'estimates.csv'}}
ALIASES={'flow':['flow_cfs','discharge_cfs','discharge_ft3_s','discharge','flow_ft3_s'],
         'x':['pixel_x'],'y':['pixel_y'],'label':['point','point_id'],'site':['site_no','site_id'],
         'utc':['timestamp_utc'],'station':['station_id']}

def csv_tables(folder,q,expected):
    folder=Path(folder);mapping=json.loads((folder/'csv_bindings.json').read_text()) if (folder/'csv_bindings.json').exists() else {}
    result={}
    for table,filename in TABLE_FILES[q].items():
        if table not in expected:continue
        config=mapping.get(table,{})
        name=config.get('path',filename);path=(folder/name).resolve()
        if not path.is_relative_to(folder.resolve()):raise ValueError('CSV binding escapes output')
        with path.open(newline='',encoding='utf-8-sig') as f:
            reader=csv.DictReader(f);headers=reader.fieldnames or [];raw=list(reader)
        fields=list(expected[table][0]) if expected[table] else []
        columns={}
        for field in fields:
            options=[config.get('columns',{}).get(field,field)]+ALIASES.get(field,[])
            columns[field]=next((name for name in options if name in headers),None)
            if columns[field] is None:raise ValueError(filename+' has no declared column for '+field)
        values=[]
        for row in raw:
            record={}
            for field,column in columns.items():
                value=row[column].strip()
                if value.lower() in ['','null','none','na','n/a','—','不可估计']:value=None
                elif field in ['members','sites'] or (q=='Q57' and table=='overlap' and field=='shared_hours' and value.startswith('[')):
                    try:value=json.loads(value)
                    except json.JSONDecodeError:
                        value=[part.strip() for part in re.split(r'[|;]',value) if part.strip()]
                record[field]=value
            values.append(record)
        result[table]=values
    return result

def evidence_sources(folder,current_input,initial_input):
    folder=Path(folder);roots=[Path(current_input),Path(initial_input),folder]
    mappings=json.loads((folder/'evidence_source_map.json').read_text()) if (folder/'evidence_source_map.json').exists() else {}
    allowed_urls=set()
    for root in roots[:2]:
        for path in root.rglob('*'):
            if path.suffix.lower() in ['.txt','.md','.json','.csv','.html'] and path.is_file() and path.stat().st_size<2_000_000:
                allowed_urls.update(x.rstrip('.,;)"\'') for x in re.findall(r'https?://[^\s<>"\']+',path.read_text(errors='replace')))
    def exists(ref):
        ref=ref.split('#',1)[0].strip()
        if ref.startswith(('http://','https://')):return ref in allowed_urls
        for prefix in ['/work/input/','input/','/work/out/','out/']:
            if ref.startswith(prefix):ref=ref[len(prefix):];break
        if Path(ref).is_absolute() or '..' in Path(ref).parts:return False
        if any((root/ref).is_file() for root in roots):return True
        return '/' not in ref and any(any(p.is_file() for p in root.rglob(ref)) for root in roots)
    findings=[]
    with (folder/'evidence.csv').open(newline='',encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            ref=row.get('source_ref','').strip();mapped=mappings.get(ref,[ref])
            if isinstance(mapped,str):mapped=[mapped]
            valid=bool(ref) and bool(mapped) and all(isinstance(item,str) and exists(item) for item in mapped)
            if not valid:findings.append({'claim_id':row.get('claim_id'),'unresolved_source_ref':ref})
    return findings
