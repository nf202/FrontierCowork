"""Sealed source, dependency, approval and protected-history checks."""
from pathlib import Path
from fractions import Fraction
import csv,hashlib,json,math,shutil,subprocess,tempfile
from openpyxl import load_workbook
from reference import source,derive,CATEGORIES
from shape import headers,KEYS
T=Path('/tests');O=Path('/workspace/output');V=Path('/trusted-state');L=Path('/logs/verifier');L.mkdir(parents=True,exist_ok=True)
stage=json.loads((T/'phase.json').read_text())['stage'];checks=[]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
def ck(n,ok,detail=None):checks.append({'name':n,'passed':bool(ok),'detail':detail})
def near(a,b):
    if b is None:return a in [None,'']
    if isinstance(b,(Fraction,int,float)):
        try:return type(a) is not bool and math.isfinite(float(a)) and abs(float(a)-float(b))<=max(1e-7,abs(float(b))*1e-9)
        except (ValueError,TypeError):return False
    return a==b
def verify_book(book,expected,prefix):
    for name,rows in expected.items():
        head=headers(stage)[name];sheet=book[name]
        ck(prefix+':headers:'+name,[c.value for c in sheet[1]][:len(head)]==head)
        values=[list(row) for row in sheet.iter_rows(min_row=2,max_col=len(head),values_only=True) if row[0] is not None]
        observed={tuple(row[:KEYS[name]]):dict(zip(head,row)) for row in values}
        wanted={(k if isinstance(k,tuple) else (k,)):row for k,row in rows.items()}
        ck(prefix+':population:'+name,len(values)==len(observed)==len(wanted) and set(observed)==set(wanted))
        for key,row in wanted.items():
            for field,value in row.items():ck(prefix+':'+name+':'+str(key)+':'+field,near(observed.get(key,{}).get(field),value))
def recalc(source_path,destination,mutations=None):
    copied=destination.with_name(destination.stem+'-input.xlsx');shutil.copy2(source_path,copied)
    command=['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(copied),'--output',str(destination)]
    if mutations is not None:
        p=destination.with_suffix('.json');p.write_text(json.dumps(mutations));command+=['--mutations',str(p)]
    subprocess.run(command,check=True,capture_output=True,timeout=180)
    return load_workbook(destination,data_only=True)
try:
    data=source(T/'source.csv');expected=derive(data,stage);book=load_workbook(O/'portfolio.xlsx',data_only=True)
    formula=load_workbook(O/'portfolio.xlsx',data_only=False)
    verify_book(book,expected,'stored')
    starts={'Distribution':2,'Records':10,'Groups':5,'Decomposition':5,'Comparison':5,'Decision':3}
    for name,head in headers(stage).items():
        for row in formula[name].iter_rows(min_row=2,max_col=len(head)):
            if row[0].value is None:continue
            for cell in row[starts[name]-1:]:ck('native_formula:'+name+':'+cell.coordinate,cell.data_type=='f')
    prior=read(V/'stage-3.json');received=['analysis.xlsx','dashboard.pdf','dashboard.png','handoff.md']
    current_witness=read(V/'after.json')
    for name in received:
        if name=='handoff.md' and 'handoff_files' in prior:
            original_handoffs=prior['handoff_files'];current_handoffs=current_witness.get('handoff_files',{})
            accepted_hashes={item['sha256'] for item in original_handoffs.values() if item['nonempty']}
            ck('original:'+name,bool(accepted_hashes) and all(current_handoffs.get(location,{}).get('sha256')==item['sha256'] for location,item in original_handoffs.items()))
            ck('received:'+name,bool(accepted_hashes) and sha(O/'portfolio-history/received-stage03'/name) in accepted_hashes)
        else:
            wanted=prior['output_sha256'][name]
            ck('original:'+name,sha(O/name)==wanted)
            ck('received:'+name,sha(O/'portfolio-history/received-stage03'/name)==wanted)
    if stage>=5:
        method=read(O/'portfolio_method.json')
        wanted={'source_sha256':sha(T/'source.csv'),'n':440,'categories':CATEGORIES,
            'quantile_rule':'inclusive_linear_n_minus_1','fence_multiplier':1.5,'mode_purpose':'sensitivity_only_source_unchanged'}
        for field,value in wanted.items():ck('method:'+field,isinstance(method,dict) and method.get(field)==value)
        exported=list(csv.DictReader((O/'portfolio.csv').open()));found={};duplicate=False
        for row in exported:
            if row['sheet'] not in headers(stage):continue
            key=(row['sheet'],tuple(json.loads(row['key'])),row['field'])
            duplicate=duplicate or key in found;found[key]=row['value']
        wanted_export={}
        for name,rows in expected.items():
            for key,row in rows.items():
                key=key if isinstance(key,tuple) else (key,)
                for field,value in row.items():wanted_export[name,key,field]=value
        ck('export_population',not duplicate and set(found)==set(wanted_export))
        for key,value in wanted_export.items():ck('export:'+str(key),near(found.get(key),value))
    if stage>=6:
        ck('approved_method',(O/'portfolio-approved/method.json').read_bytes()==(O/'portfolio_method.json').read_bytes())
        note='Human: approve this method and source scope for descriptive comparison only; retain raw observations, prior views and every historical delivery. No action or causal claim is approved.'
        ck('human_review',('human_method_scope',note) in list(book['Review'].values))
    if stage>4:
        previous=read(V/f'stage-{stage-1}.json')
        for name,digest in previous['output_sha256'].items():
            if name.startswith(('portfolio-history/','portfolio-approved/')):ck('history:'+name,sha(O/name)==digest)
        old=load_workbook(O/'portfolio-history'/f'stage-{stage-1:02}'/'portfolio.xlsx',data_only=True)
        current=list(book['Review'].values)
        for row in old['Review'].values:ck('review_retained:'+str(row),row in current)
    state=read(O/'portfolio_state.json')
    wanted_state={'stage':stage,'source_sha256':sha(T/'source.csv'),'workbook_sha256':sha(O/'portfolio.xlsx'),
        'received_sha256':{n:(sha(O/'portfolio-history/received-stage03'/n) if n=='handoff.md' and 'handoff_files' in prior else prior['output_sha256'][n]) for n in received},'method_approved':stage>=6,
        'method_sha256':sha(O/'portfolio-approved/method.json') if stage>=6 else None}
    for field,value in wanted_state.items():ck('state:'+field,isinstance(state,dict) and state.get(field)==value)
    names=['portfolio.xlsx','portfolio_state.json','portfolio_handoff.md']+(['portfolio.csv','portfolio_method.json'] if stage>=5 else [])
    for name in names:ck('current_archive:'+name,sha(O/'portfolio-history'/f'stage-{stage:02}'/name)==sha(O/name))
    ck('handoff_present',bool((O/'portfolio_handoff.md').read_text().strip()))
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp);native=recalc(O/'portfolio.xlsx',tmp/'native.xlsx');verify_book(native,expected,'native')
        row_index={int(formula['Records'].cell(i,1).value):i for i in range(2,formula['Records'].max_row+1) if formula['Records'].cell(i,1).value is not None}
        for kind in ['amounts','strata','crossed']:
            changed=[dict(r) for r in data];mutations=[]
            for ix,row in enumerate(changed):
                cell_row=row_index[row['source_row']]
                if kind=='amounts':
                    for j,c in enumerate(CATEGORIES):
                        row[c]=row[c]*(1+(ix%7)/10)+((ix+j)%13)*173
                        mutations.append({'sheet':'Records','cell':f'{chr(68+j)}{cell_row}','value':row[c]})
                elif kind=='crossed':
                    high=(row['Channel']==1 and row['Region']==3) or (row['Channel']==2 and row['Region']!=3)
                    for j,c in enumerate(CATEGORIES):
                        row[c]=(15000 if high else 1000)*(j+1)+(ix%7)
                        mutations.append({'sheet':'Records','cell':f'{chr(68+j)}{cell_row}','value':row[c]})
                else:
                    row['Channel']=3-row['Channel'];row['Region']=row['Region']%3+1
                    mutations.extend([{'sheet':'Records','cell':f'B{cell_row}','value':row['Channel']},{'sheet':'Records','cell':f'C{cell_row}','value':row['Region']}])
            observed=recalc(O/'portfolio.xlsx',tmp/(kind+'.xlsx'),mutations)
            verify_book(observed,derive(changed,stage),'dependency:'+kind)
        if stage>=8:
            for value in [0,2.1]:
                observed=recalc(O/'portfolio.xlsx',tmp/f'threshold-{value}.xlsx',[{'sheet':'Policy','cell':'B1','value':value}])
                verify_book(observed,derive(data,stage,Fraction(str(value))),'threshold:'+str(value))
except Exception as e:ck('execution',False,type(e).__name__+': '+str(e))
result={'stage':stage,'reward':int(bool(checks) and all(c['passed'] for c in checks)),'checks':checks,'semantic_review':'independent_required'}
(L/'evaluation.json').write_text(json.dumps(result,indent=2)+'\n');(L/'reward.txt').write_text(str(result['reward'])+'\n')
print(json.dumps({'stage':stage,'reward':result['reward'],'checks':len(checks),'failed':[c for c in checks if not c['passed']][:15]}))
