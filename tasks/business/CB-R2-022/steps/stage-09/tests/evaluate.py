"""Independent Decimal aggregation plus native editability/preservation controls."""
import csv
from collections import Counter, defaultdict
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
from openpyxl import load_workbook

T=Path('/tests');O=Path('/workspace/output');V=Path('/trusted-state');L=Path('/logs/verifier')
stage=json.loads((T/'annual-phase.json').read_text())['stage']
checks=[]
def ck(name,passed,detail=None):checks.append({'name':name,'passed':bool(passed),'detail':detail})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def eq(actual,want):
    if want is None:return actual is None or actual==''
    if isinstance(want,(int,float,Decimal)):
        try:return math.isfinite(float(actual)) and abs(float(actual)-float(want))<=1e-6
        except (ValueError,TypeError):return False
    return actual==want

HEAD={
    'Monthly':['month','observed_rows','positive_gbp','negative_gbp','net_gbp'],
    'ServiceMonths':['service_area','month','positive_gbp','negative_gbp','net_gbp'],
    'WindowBridge':['service_area','prior9_positive','prior9_negative','prior9_net','prior9_monthly_mean','current3_positive','current3_negative','current3_net','current3_monthly_mean','monthly_difference','relative_change','annual_net','comparable'],
    'Decisions':['service_area','included','annual_net','monthly_difference','review_required','authority','review_note']}
PROTECTED='Owner: retain original service labels; similarity alone does not establish organisational continuity.'
HUMAN='Reviewer: annual baseline accepted; retain both full and management scope and the stage08 archive.'

def expected(records,excluded,threshold):
    months=sorted({r['source_month'] for r in records});services=sorted({r['service_area'] for r in records})
    grouped=defaultdict(list);periods=defaultdict(list)
    for row in records:
        amount=Decimal(str(row['amount_gbp']));grouped[row['service_area'],row['source_month']].append(amount);periods[row['source_month']].append(amount)
    def amounts(values):
        p=sum((x for x in values if x>0),Decimal(0));n=sum((x for x in values if x<0),Decimal(0));return p,n,p+n
    result={sh:{} for sh in HEAD}
    for month in months:
        result['Monthly'][month,]=[month,len(periods[month]),*amounts(periods[month])]
    for service in services:
        for month in months:result['ServiceMonths'][service,month]=[service,month,*amounts(grouped[service,month])]
        early=[x for mo in months if mo<'2026-05' for x in grouped[service,mo]]
        late=[x for mo in months if mo>='2026-05' for x in grouped[service,mo]]
        p0,n0,t0=amounts(early);p1,n1,t1=amounts(late);m0=t0/9;m1=t1/3;delta=m1-m0
        full=t0+t1;active=int(service not in excluded)
        common=int(all(any(x>0 for x in grouped[service,mo]) for mo in months))
        result['WindowBridge'][service,]=[service,p0,n0,t0,m0,p1,n1,t1,m1,delta,None if m0==0 else delta/abs(m0),full,common]
        authority='AR-008' if service=='Control Accounts' and stage>=8 else 'AR-009' if service=='Holding Accounts' and stage>=9 else None
        result['Decisions'][service,]=[service,active,full,delta,int(active and abs(delta)>=threshold),authority,None]
    total=sum(Decimal(r['amount_gbp']) for r in records)
    scoped=sum(Decimal(r['amount_gbp']) for r in records if r['service_area'] not in excluded)
    result['Management']={'full_annual_net':total,'included_annual_net':scoped,'excluded_net':total-scoped,
                          'review_required_count':sum(x[4] for x in result['Decisions'].values())}
    return result

def verify(book,reference,label,check_authority=True):
    for sh,head in HEAD.items():
        ck(label+':headers:'+sh,[book[sh].cell(1,i+1).value for i in range(len(head))]==head)
        actual={}
        for row in book[sh].iter_rows(min_row=2,max_col=len(head),values_only=True):
            if not any(v is not None and v!='' for v in row):continue
            # Free-form one-cell notes are accepted; they are not business records.
            if sum(v is not None and v!='' for v in row)==1 and (row[0],) not in reference[sh]:continue
            key=tuple(row[:2]) if sh=='ServiceMonths' else (row[0],)
            ck(label+':unique:'+sh+str(key),key not in actual);actual[key]=row
        ck(label+':keys:'+sh,set(actual)==set(reference[sh]))
        for key,want in reference[sh].items():
            if key not in actual:continue
            for col,value in enumerate(want):
                if sh=='Decisions' and (col==6 or col==5 and not check_authority):continue
                ck(label+':'+sh+str(key)+':'+str(col+1),eq(actual[key][col],value))
    for i,(name,want) in enumerate(reference['Management'].items(),2):
        ck(label+':Management-label:'+str(i),book['Management'].cell(i,1).value==name)
        ck(label+':Management-value:'+str(i),eq(book['Management'].cell(i,2).value,want))

def recalc(src,dst,mutations=None):
    editable=dst.with_name(dst.stem+'-input.xlsx');shutil.copy2(src,editable)
    cmd=['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(editable),'--output',str(dst)]
    if mutations is not None:
        p=dst.with_suffix('.mutations.json');p.write_text(json.dumps(mutations));cmd+=['--mutations',str(p)]
    result=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
    if result.returncode:raise RuntimeError('Native recalculation failed: '+result.stderr[-1400:])
    return load_workbook(dst,data_only=True)

try:
    records=[]
    sources=sorted((T/'annual-sources').glob('spend-*.csv'))
    for p in sources:records.extend(csv.DictReader(p.open()))
    ck('twelve_independent_publication_inputs',len(sources)==12)
    ck('full_year_population',len(records)==4888)
    excluded=set() if stage==7 else {'Control Accounts'} if stage==8 else {'Control Accounts','Holding Accounts'}
    reference=expected(records,excluded,Decimal(10000))
    original=json.loads((V/'stage-6.json').read_text())['output_sha256']
    ck('six_stage_baseline_exists',bool(original))
    for name,digest in original.items():ck('preserve-prior:'+name,(O/name).is_file() and sha(O/name)==digest)
    for s in range(7,stage+1):
        state=json.loads((V/f'stage-{s}.json').read_text())['output_sha256']
        for name in ['annual_review.xlsx','annual_delivery.csv','annual_handoff.md']:
            p=O/f'annual_archive/stage-{s:02}'/name
            ck('archive:'+str(s)+':'+name,p.is_file() and sha(p)==state.get(name))
    path=O/'annual_review.xlsx'
    with tempfile.TemporaryDirectory() as folder:
        folder=Path(folder);book=recalc(path,folder/'base.xlsx')
        verify(book,reference,'base')
        ck('protected-owner-note',book['Review']['B1'].value==PROTECTED)
        owner_comment=book['Review']['B1'].comment
        ck('protected-owner-comment',owner_comment is not None and owner_comment.text=='Preserve source naming and audit lineage.')
        if stage>=9:
            ck('protected-human-note',book['Review']['B2'].value==HUMAN)
            ck('protected-human-scope-note',any(row[0]=='Holding Accounts' and row[3]=='Human: approved exclusion, do not change original rows.' for row in book['Scope'].iter_rows(min_row=2,max_col=4,values_only=True)))
        services={r['service_area'] for r in records}
        ck('scope-headers',[book['Scope'].cell(1,c).value for c in range(1,5)]==['service_area','included','authority','review_note'])
        scope_rows={}
        for row in book['Scope'].iter_rows(min_row=2,max_col=4,values_only=True):
            if all(x in (None,'') for x in row):continue
            if sum(x not in (None,'') for x in row)==1 and row[0] not in services:continue
            ck('scope-unique:'+str(row[0]),row[0] not in scope_rows);scope_rows[row[0]]=row
        ck('scope-service-population',set(scope_rows)==services)
        for service in sorted(services):
            row=scope_rows.get(service)
            authority='AR-008' if stage>=8 and service=='Control Accounts' else 'AR-009' if stage>=9 and service=='Holding Accounts' else None
            ck('scope-included:'+service,row is not None and eq(row[1],int(service not in excluded)))
            ck('scope-authority:'+service,row is not None and eq(row[2],authority))
        fields=list(records[0]);source=book['Source']
        ck('source_headers',[source.cell(1,i+1).value for i in range(len(fields))]==fields)
        expected_rows={(r['source_id'],str(r['source_record'])):r for r in records};observed={};positions={}
        for cells in source.iter_rows(min_row=2,max_col=len(fields)):
            vals=[c.value for c in cells]
            if vals[0] is None:continue
            key=(vals[0],str(vals[1]));ck('source-unique:'+str(key),key not in observed)
            observed[key]=vals;positions[key]=cells[0].row
        ck('source-identities',set(observed)==set(expected_rows))
        for key,r in expected_rows.items():
            if key in observed:
                ck('source-primitives:'+str(key),all(eq(observed[key][j],Decimal(r[f])) if f=='amount_gbp' else (observed[key][j] in (None,'') if r[f]=='' else str(observed[key][j])==str(r[f])) for j,f in enumerate(fields)))
        # Every publication must participate in an editable dependency, not just
        # one representative month. Distinct signed changes affect both windows.
        replacements={};mutations=[]
        for number,month in enumerate(sorted({r['source_month'] for r in records})):
            selected=next(r for r in records if r['source_month']==month and r['service_area']=='Community' and Decimal(r['amount_gbp'])>0)
            key=(selected['source_id'],str(selected['source_record']))
            amount=Decimal(-12345-number*137)-Decimal('0.67')
            replacements[key]=str(amount)
            mutations.append({'sheet':'Source','cell':f'K{positions[key]}','value':float(amount)})
        altered=[dict(r) for r in records]
        for r in altered:
            key=(r['source_id'],str(r['source_record']))
            if key in replacements:r['amount_gbp']=replacements[key]
        ck('all_twelve_publications_have_native_dependency_probes',len(replacements)==12)
        changed=recalc(path,folder/'source-change.xlsx',mutations)
        verify(changed,expected(altered,excluded,Decimal(10000)),'edit-all-publications')
        threshold=recalc(path,folder/'threshold.xlsx',[{'sheet':'Policy','cell':'B2','value':1}])
        verify(threshold,expected(records,excluded,Decimal(1)),'edit-threshold')
        scope_row=next(r[0].row for r in book['Scope'].iter_rows(min_row=2) if r[0].value=='Community')
        scope=recalc(path,folder/'scope.xlsx',[{'sheet':'Scope','cell':f'B{scope_row}','value':0}])
        verify(scope,expected(records,excluded|{'Community'},Decimal(10000)),'edit-scope',False)
        # Excluded services must remain live dependencies when the scope changes.
        second_service='Holding Accounts' if stage>=9 else 'Control Accounts'
        second_row=next(r[0].row for r in book['Scope'].iter_rows(min_row=2) if r[0].value==second_service)
        include=int(second_service in excluded)
        second_excluded=excluded-{second_service} if include else excluded|{second_service}
        second_scope=recalc(path,folder/'second-scope.xlsx',[{'sheet':'Scope','cell':f'B{second_row}','value':include}])
        verify(second_scope,expected(records,second_excluded,Decimal(10000)),'edit-other-scope',False)
        actual_csv={}
        for r in csv.DictReader((O/'annual_delivery.csv').open()):
            if r['sheet']=='Management':key=r['key']
            else:key=tuple(json.loads(r['key']))
            slot=(r['sheet'],key,int(r['column']));ck('csv-unique:'+str(slot),slot not in actual_csv);actual_csv[slot]=r['value']
        required={}
        notes={r[0]:r[6] for r in book['Decisions'].iter_rows(min_row=2,max_col=7,values_only=True) if (r[0],) in reference['Decisions']}
        for sh in HEAD:
            for key,row in reference[sh].items():
                for i,value in enumerate(row,1):
                    if sh=='Decisions' and i==7:value=notes.get(key[0])
                    required[sh,key,i]=value
        for key,value in reference['Management'].items():required['Management',key,2]=value
        ck('csv-required-population',set(required)<=set(actual_csv))
        allowed=set(required)|{('Decisions',k,7) for k in reference['Decisions']}
        ck('csv-no-unrequested-records',set(actual_csv)<=allowed)
        for slot,want in required.items():ck('csv-value:'+str(slot),slot in actual_csv and eq(actual_csv[slot],want))
    # Semantic completeness is reviewed independently; length is not correctness.
    ck('handoff-present',(O/'annual_handoff.md').is_file() and bool((O/'annual_handoff.md').read_text().strip()))
except Exception as error:
    ck('evaluation-exception',False,{'type':type(error).__name__,'message':str(error)[:1200]})
L.mkdir(parents=True,exist_ok=True)
result={'stage':stage,'reward':int(bool(checks) and all(c['passed'] for c in checks)),
        'passed':sum(c['passed'] for c in checks),'total':len(checks),'checks':checks}
(L/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
(L/'evaluation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
(L/'reward.txt').write_text(str(result['reward'])+'\n')
print(json.dumps({k:result[k] for k in ['stage','reward','passed','total']}))
