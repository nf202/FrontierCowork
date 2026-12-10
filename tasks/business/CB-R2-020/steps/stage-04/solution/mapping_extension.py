"""Preserve exact published labels and link period observations to authorized drafts."""
import collections,csv,json,subprocess,shutil
from pathlib import Path
from openpyxl import load_workbook
from mapping_logic import select,authority_audit,key,VERSION_HEADERS
p=Path('/workspace');i=p/'input';o=p/'output';rows,coverage=select(i)
decision=json.loads((o/'scope_decision.json').read_text());by={r['key']:r for r in decision['decisions']}
w=load_workbook(o/'control.xlsx');sheet=w['ObservedVersions'] if 'ObservedVersions' in w else w.create_sheet('ObservedVersions')
if sheet.max_row==1 and sheet['A1'].value is None:
    for column,value in enumerate(VERSION_HEADERS,1):sheet.cell(1,column,value)
locations={row[0].value:row[0].row for row in sheet.iter_rows(min_row=2)}
mapping={r[0]:r for r in w['Mappings'].values if r[0] and r[0]!='relation_key'}
groups=collections.defaultdict(list)
for row in rows:groups[key(row['source_id'],row['cost_centre'],row['service_area'])].append(row)
last=w['Lines'].max_row
for k,rr in sorted(groups.items()):
    r=rr[0];group=key(r['cost_centre'],r['service_area']);row=locations.get(k,sheet.max_row+1)
    values=[k,r['source_id'],r['source_month'],r['cost_centre'],r['service_area'],len(rr),
        f'=SUMIFS(Lines!H$2:H${last},Lines!A$2:A${last},B{row}&":*",Lines!D$2:D${last},D{row},Lines!C$2:C${last},E{row})',
        'confirmed' if by[group]['action']=='analysis_draft' else 'unresolved',
        f'=IF(H{row}="confirmed",G{row},0)',f'=IF(H{row}="unresolved",G{row},0)',mapping[group][8]]
    for c,value in enumerate(values,1):sheet.cell(row,c,value)
    if k not in locations:sheet.cell(row,12,'')
w.save(o/'control.xlsx')
subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(o/'control.xlsx'),'--output',str(o/'version-recalc.xlsx')],check=True)
shutil.move(o/'version-recalc.xlsx',o/'control.xlsx');v=load_workbook(o/'control.xlsx',data_only=True)
with (o/'delivery.csv').open('w',newline='') as stream:
    wr=csv.writer(stream);wr.writerow(['sheet','key','column','value'])
    for name in ['Lines','Mappings','Disposition','ScopeDecisions','ObservedVersions']:
        for row in v[name].iter_rows(min_row=2,values_only=True):
            if row[0] is not None:
                for c,value in enumerate(row[1:-1],2):wr.writerow([name,row[0],c,'' if value is None else value])
(o/'source_coverage.json').write_text(json.dumps({'publications':coverage},indent=2)+'\n')
(o/'decision_audit.json').write_text(json.dumps({'request_id':decision['request_id'],'as_of':decision['as_of'],'records':authority_audit(i)},indent=2)+'\n')
if (i/'label_proposal.json').exists() and not (o/'clarification.json').exists():
    needs=[item['key'] for item in decision['decisions'] if ' ' in json.loads(item['key'])[0] and item['action']=='retain_unresolved']
    (o/'clarification.json').write_text(json.dumps({'proposal_id':'NORMALIZE-05','normalization_authorized':False,
        'unresolved_exact_relations':needs,'requested_authority':'controller',
        'request':'Please confirm the exact observed label/service relations under a currently valid delegation; a leading-token match does not authorize stripping suffixes.'},indent=2)+'\n')
