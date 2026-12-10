"""Declared archive projection and internal triage, without notice-body inference."""
import collections
import csv
import hashlib
import json
from pathlib import Path

FIELDS = ['DescriptionOfIncident','ActionTaken','RiskToConsumers','LinkToNotice','IssuedDate']
RECORD_HEADERS = ['source_key','source_file','source_row'] + FIELDS + ['publisher_row_number','notice_id','notice_family','encoding_warning','unknown_group','marker_present','encoding_unresolved','review_note']
QUARTER_HEADERS = ['source_file','rows','unknown_groups','encoding_unresolved','marker_rows','review_hours','native_task','status','review_note']
CROSS_HEADERS = ['notice_id','archive_state','source_file','source_row','native_issue','native_project','current_internal_basis']
NOTE = 'Archive lead: preserve this original quarter and its literal unknown identifiers; a quality acknowledgement cannot establish affected stock.'
COMMENT = 'Keep the source observation unchanged. Archive triage is not a public recall disposition.'
PREFIX = 'B38 archive '
BASE_NOTE = 'Archive quality work does not establish local impact, event identity or official closure.'

def read_rows(folder):
    rows=[];files={}
    for p in sorted(Path(folder).glob('*.csv')):
        part=list(csv.DictReader(p.open(newline='')))
        assert all(r['source_file']==p.name for r in part)
        for r in part:
            r['source_key']=r['source_file']+'/'+r['source_row']
            rows.append(r)
        files[p.name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'rows':len(part)}
    assert len({r['source_key'] for r in rows})==len(rows)
    return rows,files

def accepted_acknowledgements(value, rows):
    by={r['source_key']:r for r in rows};accepted={}
    for a in value.get('records',[]):
        if a.get('approved') is True and a.get('role')=='archive_lead' and a.get('scope')=='retained_encoding_damage' and a.get('source_key') in by and by[a['source_key']]['source_encoding_warning']:
            accepted[a['source_key']]=a
    return accepted

def summarize(rows, policy, acknowledgements):
    acks=accepted_acknowledgements(acknowledgements,rows);out={}
    for r in rows:
        f=r['source_file'];item=out.setdefault(f,dict(rows=0,unknown_groups=0,encoding_unresolved=0,marker_rows=0))
        item['rows']+=1;item['unknown_groups']+=int(not r['notice_family'])
        item['encoding_unresolved']+=int(bool(r['source_encoding_warning']) and r['source_key'] not in acks)
        item['marker_rows']+=int('*' in r['DescriptionOfIncident'])
    for f,item in out.items():
        item['review_hours']=policy['base_hours']+sum(item[k]*policy[k+'_hours'] for k in ['unknown_groups','encoding_unresolved','marker_rows'])
        item['status']='Pending Review' if sum(item[k] for k in ['unknown_groups','encoding_unresolved','marker_rows']) else 'Open'
    return out,acks
