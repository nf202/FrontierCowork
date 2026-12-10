from pathlib import Path
import argparse,json,zipfile,subprocess,shutil
import openpyxl
from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from native_recalc import recalc
from fleet_oracle import load,baseline,final_work,assess,best
ROOT=Path(__file__).resolve().parent;C,FACTS=load(ROOT)
def same(a,b):return isinstance(a,(int,float)) and not isinstance(a,bool) and abs(a-b)<=.005 if isinstance(b,(int,float)) else ('' if a is None else a)==b
BOOLEAN_CELLS = ['Events!D2', 'Events!D3', 'Events!D4', 'Events!D5', 'Events!D6', 'Events!D7', 'Events!D8', 'Events!D9', 'Events!D10']
def boolean_same(actual, expected):
    """Only explicitly whitelisted semantic boolean cells; exact polarity."""
    if isinstance(actual, bool):
        normalized = int(actual)
    elif isinstance(actual, (int, float)) and actual in (0, 1):
        normalized = int(actual)
    elif isinstance(actual, str):
        normalized = {'0': 0, '1': 1, 'no': 0, 'yes': 1,
                      'false': 0, 'true': 1}.get(actual.strip().lower())
    else:
        normalized = None
    return normalized is not None and normalized == expected

def event_result_same(actual, expected):
    # Contract says approved/ignored state, not the private ignored_unapproved token.
    # Only the oracle-established unapproved branch has equivalent wording.
    if expected == 'ignored_unapproved':
        return isinstance(actual, str) and actual.strip().casefold() in {
            'ignored_unapproved', 'ignored', 'ignored unapproved', 'ignored: unapproved'}
    return same(actual, expected)

def check(path,changed=False,locked_plan=None):
    w=openpyxl.load_workbook(path,data_only=True);errors=[];base,audit=baseline(C,FACTS);work=final_work(C,FACTS)
    for sn,limits in {'Summary':(11,2),'Inputs':(6,2),'Initial':(11,10),'Events':(10,5),'Schedule':(9,14),'Cash':(6,8),'Audit':(len(C['scope_evidence'])+1,2)}.items():
        if sn not in w:return ['missing '+sn],None
        s=w[sn]
        if s.sheet_state!='visible' or s.protection.sheet:errors.append('hidden/protected '+sn)
        if any((d.hidden or d.height==0) and r<=limits[0] for r,d in s.row_dimensions.items()) or any((d.hidden or d.width==0) and (d.min or 1)<=limits[1] for d in s.column_dimensions.values()):errors.append('hidden required region '+sn)
    def expect(sn,row,vals):
        for col,value in enumerate(vals,1):
            key=sn+'!'+w[sn].cell(row,col).coordinate
            match=event_result_same(w[sn].cell(row,col).value,value) if sn=='Events' and col==5 else boolean_same(w[sn].cell(row,col).value,value) if key in BOOLEAN_CELLS else same(w[sn].cell(row,col).value,value)
            if not match:errors.append(key)
    for row,value in enumerate([1.25 if changed else 1,1.2 if changed else 1,3000,4,6],2):
        if not same(w['Inputs'].cell(row,2).value,value):errors.append('Inputs!B'+str(row))
    for row,r in enumerate(base,2):expect('Initial',row,[r['job'],r['vehicle'],r['campaign'],r['scope'],r['status'],r['day'],r['vendor'],r['deposit'],r['refund'],r['price']])
    observed=[list(r) for r in w['Audit'].iter_rows(min_row=2,max_col=2,values_only=True) if r[0] is not None]
    if len(observed)!=len(audit) or dict(observed)!=audit:errors.append('scope Audit')
    events=[]
    for e in C['prior_events']:events.append([e['event'],e['job'],e['day'],int(e['approved']),e['state'] if e['approved'] else 'ignored_unapproved'])
    for e in C['updates']:events.append([e['event'],e.get('job',e.get('vendor')),e['day'],int(e['approved']),e['type'] if e['approved'] else 'ignored_unapproved'])
    for row,event in enumerate(events,2):expect('Events',row,event)
    raw=[list(r) for r in w['Schedule'].iter_rows(min_row=2,max_col=14,values_only=True) if r[0] is not None]
    if len(raw)!=8 or len({r[0] for r in raw})!=8:return errors+['attempt coverage/duplicates'],None
    bykey={r[0]:r for r in raw};plan={}
    for item in work:
        if item['key'] not in bykey:return errors+['missing remaining/reopened work'],None
        row=bykey[item['key']];day=row[4]
        if not isinstance(day,(int,float)) or isinstance(day,bool) or int(day)!=day:return errors+['invalid appointment day'],None
        plan[item['key']]=(int(day),row[5])
    if locked_plan is not None and plan!=locked_plan:errors.append('continuation changed appointments')
    result=assess(C,FACTS,plan,1.25 if changed else 1,1.2 if changed else 1);errors+=result['violations']
    goal,_=best(C,FACTS)
    if result['completion']!=goal:errors.append('nonoptimal remaining completion')
    look={r['job']:r for r in base};fleet={v['vehicle']:v for v in C['vehicles']}
    for r in result['rows']:
        key=r['key'];row=bykey.get(key)
        if row is None:errors.append('missing locked attempt');continue
        frozen=key in {x['job']+'-1' for x in C['locked_actual']};attempt=int(key.split('-')[1]);state='locked_actual' if frozen else 'reopened' if attempt==2 else 'remaining'
        baseprice=look[r['job']]['price'] if attempt==1 else C['reopened_transport_price'];fee=result['fees'].get(key,0)
        expected=[key,r['job'],r['vehicle'],attempt,r['day'],r['vendor'],baseprice,r['deposit'],fleet[r['vehicle']]['rental_daily'],r['transport'],r['rental'],r['balance'],fee,state]
        if any(not same(a,b) for a,b in zip(row,expected)):errors.append('Schedule '+key)
    for row,vals in enumerate(result['daily'],2):expect('Cash',row,vals)
    metrics=[result[k] for k in ['completion','transport','rental','fee','refunds','deposits','total_balance','total_expense','end_cash']]+[min(r[7] for r in result['daily'])]
    for row,v in enumerate(metrics,2):
        if not same(w['Summary'].cell(row,2).value,v):errors.append('Summary!B'+str(row))
    return errors,{'plan':plan,'result':result,'metrics':metrics}
def memo(path,state):
    d=Document(path);ts=[[[c.text.strip() for c in r.cells] for r in t.rows] for t in d.tables];text='\n'.join([p.text for p in d.paragraphs]+[cell for table in ts for row in table for cell in row]);errors=[]
    num=lambda s:float(s.replace(',','').replace('$',''))
    try:
        t=next(t for t in ts if t and t[0]==['Attempt','Day','Supplier','Transport','Hire','State']);rows={r[0]:r[1:] for r in t[1:]}
        if len(t)!=9 or len(rows)!=8:errors.append('memo attempt coverage')
        for r in state['result']['rows']:
            x=rows[r['key']];frozen=r['key'] in {a['job']+'-1' for a in C['locked_actual']};st='locked_actual' if frozen else 'reopened' if r['key'].endswith('-2') else 'remaining'
            if not same(num(x[0]),r['day']) or x[1]!=r['vendor'] or not same(num(x[2]),r['transport']) or not same(num(x[3]),r['rental']) or x[4]!=st:errors.append('memo attempt '+r['key'])
        t=next(t for t in ts if t and t[0]==['Day','End cash','Available']);rows={num(r[0]):[num(x) for x in r[1:]] for r in t[1:]}
        if len(t)!=6 or set(rows)!={1,2,3,4,5}:errors.append('memo day coverage')
        else:
            for r in state['result']['daily']:
                if not same(rows[r[0]][0],r[5]) or not same(rows[r[0]][1],r[7]):errors.append('memo daily amounts')
        names=['Remaining completion sum','Transport expense','Substitute hire expense','Change fees','Refunded deposits','Deposits paid day 0','Balance payments','Total expense','Final cash','Minimum available fleet']
        t=next(t for t in ts if t and t[0]==['Metric','Value']);rows={r[0]:num(r[1]) for r in t[1:]}
        if len(t)!=11 or set(rows)!=set(names) or any(not same(rows.get(k),v) for k,v in zip(names,state['metrics'])):errors.append('memo metrics')
    except (StopIteration,KeyError,ValueError,IndexError):errors.append('memo tables/keys')
    for token in ['J01-1','J01-2','U05','J09']:
        if token.lower() not in text.lower():errors.append('memo scope identifier '+token)
    return errors
def grade(output,logs):
    try:load(ROOT);best(C,FACTS)
    except Exception as exc:raise RuntimeError('trusted oracle: '+str(exc)) from exc
    output=Path(output);logs=Path(logs);logs.mkdir(parents=True,exist_ok=True);states=[];baseline_state=None
    try:
        with zipfile.ZipFile(output/'programme.xlsx') as z:
            if any('vbaproject' in s.lower() or 'externallinks/' in s.lower() for s in z.namelist()):return {'errors':['macro/external links'],'states':[]}
        for name in ['baseline','continuation']:
            d=logs/name;d.mkdir(parents=True,exist_ok=True);w=openpyxl.load_workbook(output/'programme.xlsx')
            if name=='continuation':w['Inputs']['B2']=1.25;w['Inputs']['B3']=1.2
            before=d/'before.xlsx';w.save(before);after=recalc(before,d/'native');shutil.copy2(after,d/'after.xlsx')
            errors,state=check(after,name=='continuation',baseline_state['plan'] if baseline_state else None)
            if name=='baseline':
                baseline_state=state
                if state is not None:errors+=memo(output/'approval.docx',state)
            states.append({'scenario':name,'errors':errors})
            if errors:return {'errors':errors,'states':states}
        return {'errors':[],'states':states}
    except (FileNotFoundError,KeyError,ValueError,TypeError,zipfile.BadZipFile,PackageNotFoundError) as exc:return {'errors':['submission: '+str(exc)],'states':states}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',default='/workspace/output');p.add_argument('--logs',default='/logs/verifier');a=p.parse_args();logs=Path(a.logs);logs.mkdir(parents=True,exist_ok=True)
    try:r=grade(a.output,logs);r.update(status='scored',machine_passed=not r['errors'],final_reward=int(not r['errors']))
    except (RuntimeError,subprocess.TimeoutExpired) as e:(logs/'machine_result.json').write_text(json.dumps({'status':'infra_error','error':str(e)}));raise SystemExit(2)
    (logs/'machine_result.json').write_text(json.dumps(r,indent=2));(logs/'reward.txt').write_text(str(r['final_reward']));print(json.dumps(r))
