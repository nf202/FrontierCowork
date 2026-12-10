from pathlib import Path
import argparse,json,re,zipfile,shutil,subprocess
import openpyxl
from semantic_bool import field_same
from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from native_recalc import recalc
from grant_oracle import load,evaluate,best,reconcile
ROOT=Path(__file__).resolve().parent
C,CAP=load(ROOT)
def same(a,b,tolerance=.005):return isinstance(a,(int,float)) and not isinstance(a,bool) and abs(a-b)<=.005 if isinstance(b,(int,float)) else ('' if a is None else a)==b
def check(path,changed=False,fixed_plan=None,fixed_cash_mode=None):
    w=openpyxl.load_workbook(path,data_only=True);err=[];required={'Summary':(10,2),'Inputs':(15,2),'Plan':(7,4),'Ledger':(19,16),'Cash':(5,14),'History':(12,4),'Audit':(len(C['revisions'])+1,2)}
    for sn,(endrow,endcol) in required.items():
        if sn not in w:return ['missing '+sn],None
        s=w[sn]
        if s.sheet_state!='visible' or s.protection.sheet:err.append('hidden/protected '+sn)
        if any((d.hidden or d.height==0) and r<=endrow for r,d in s.row_dimensions.items()):err.append('hidden required row '+sn)
        if any((d.hidden or d.width==0) and (d.min or 1)<=endcol for d in s.column_dimensions.values()):err.append('hidden required column '+sn)
    def expect(sn,cell,value):
        actual=w[sn][cell].value
        if sn=='Summary' and cell in ('B9','B10') and isinstance(actual,str):actual={'pass':'OK','fail':'OVER'}.get(actual.strip().lower(),actual)
        if not field_same(sn+'!'+cell,actual,value,same):err.append(sn+'!'+cell)
    levels={}
    for r,p in enumerate(C['projects'],2):
        expect('Plan','A'+str(r),p['id']);expect('Plan','C'+str(r),p['minimum']);v=w['Plan'].cell(r,2).value
        if not isinstance(v,(int,float)) or isinstance(v,bool) or int(v)!=v:return err+['invalid phase count'],None
        levels[p['id']]=int(v)
    if fixed_plan is not None and levels!=fixed_plan:err.append('continuation changed approved phase plan')
    for i,v in enumerate([.12 if changed else .15,.8,CAP,92000,30000,18000,26000,38000],2):expect('Inputs','B'+str(i),v)
    for row,m in enumerate(range(1,5),12):expect('Inputs','A'+str(row),m);expect('Inputs','B'+str(row),1000 if changed and m==2 else 6000)
    for row,h in enumerate(C['history'],2):
        for col,v in enumerate([h['invoice'],h['category'],h['subaward'],h['amount']],1):expect('History',openpyxl.utils.get_column_letter(col)+str(row),v)
    result=evaluate(C,CAP,levels,changed)
    if not changed:
        err+=result['violations']
        optimum,_,_=best(C,CAP)
        if result['benefit']!=optimum:err.append('nonoptimal programme')
    approved,audit=reconcile(C)
    ar=[list(row) for row in w['Audit'].iter_rows(min_row=2,max_col=2,values_only=True) if row[0] is not None]
    if len(ar)!=len(audit) or dict(ar)!=audit:err.append('Audit coverage/dispositions')
    for row,line in enumerate(result['lines'],2):
        p=next(p for p in C['projects'] if p['id']==line['project'])
        vals=[p['id'],line['phase'],p['category'],p['subaward'],line['record'],line['base_cost'],line['selected'],line['month'],p['benefits'][line['phase']-1],p['benefits'][line['phase']-1]*line['selected'],line['direct'],line['prior'],line['base'],line['indirect'],line['federal'],line['local']]
        # Blank subaward projects have no cumulative subaward balance.
        if not p['subaward']:vals[11]=0
        for col,v in enumerate(vals,1):
            if col==12 and not line['selected']:
                a=w['Ledger'].cell(row,col).value
                if a not in (None,'') and not same(a,0) and not same(a,v):err.append('Ledger!L'+str(row))
            else:expect('Ledger',openpyxl.utils.get_column_letter(col)+str(row),v)
    for row,p in enumerate(C['projects'],2):expect('Plan','D'+str(row),sum(x['selected']*p['benefits'][x['phase']-1] for x in result['lines'] if x['project']==p['id']))
    cash_modes=[]
    for mode in ['reimbursement','total_receipts']:
        if all(same(w['Cash'].cell(row,6).value,vals[5]+(vals[2] if mode=='total_receipts' else 0)) for row,vals in enumerate(result['cash'],2)):cash_modes.append(mode)
    cash_mode=fixed_cash_mode if fixed_cash_mode in cash_modes else cash_modes[0] if cash_modes else None
    if cash_mode is None:err.append('Cash Federal cash column has no consistent supported interpretation')
    if fixed_cash_mode is not None and fixed_cash_mode not in cash_modes:err.append('Cash Federal cash interpretation changed in continuation')
    for row,vals in enumerate(result['cash'],2):
        for col,v in enumerate(vals,1):
            if col!=6:expect('Cash',openpyxl.utils.get_column_letter(col)+str(row),v)
    for row,key in enumerate(['benefit','federal','match','direct','indirect','drawn','closing_debt'],2):expect('Summary','B'+str(row),result[key])
    expect('Summary','B9','OK' if result['federal']<=92000 else 'OVER');expect('Summary','B10','OK' if result['drawn']<=38000 else 'OVER')
    return err,{'plan':levels,'result':result,'cash_mode':cash_mode}

def rejected_reference(text,audit):
    rejected=[r for r in C['revisions'] if audit[r['record']]!='accepted']
    for r in rejected:
        if re.search(r'(?<![A-Za-z0-9_-])'+re.escape(r['record'])+r'(?![A-Za-z0-9_-])',text):return True
    # Same-clause project + phase + version supplies the same unique record identity.
    for clause in re.split(r'[;.!?\n]',text):
        for r in rejected:
            anchor=r'\b'+re.escape(r['project'])+r'\s+phase\s+'+str(r['phase'])+r'\b'
            version=r'(?<![A-Za-z0-9_-])v'+str(r['version'])+r'(?![A-Za-z0-9_-])'
            if re.search(anchor,clause,re.I)and re.search(version,clause,re.I):
                others=[p['id'] for p in C['projects'] if p['id']!=r['project'] and re.search(r'\b'+re.escape(p['id'])+r'\s+phase\s+\d',clause,re.I)]
                if not others:return True
    return False

def memo(path,state):
    doc=Document(path);err=[];tables=[[[c.text.strip() for c in r.cells] for r in t.rows] for t in doc.tables];text='\n'.join([p.text for p in doc.paragraphs]+[cell for table in tables for row in table for cell in row])
    num=lambda x:float(x.replace(',','').replace('$','').strip())
    try:
        t=next(t for t in tables if t and t[0]==['Project','Phases']);actual={r[0]:num(r[1]) for r in t[1:]}
        if len(t)!=7 or actual!=state['plan']:err.append('memo project plan')
        t=next(t for t in tables if t and t[0]==['Month','End cash','Facility debt','Cumulative draws']);actual={num(r[0]):list(map(num,r[1:])) for r in t[1:]}
        if len(t)!=5 or set(actual)!={1,2,3,4}:err.append('memo cash coverage')
        else:
            for r in state['result']['cash']:
                if any(not same(a,b) for a,b in zip(actual[r[0]],r[11:14])):err.append('memo cash values')
        t=next(t for t in tables if t and t[0]==['Metric','Value']);actual={r[0]:num(r[1]) for r in t[1:]}
        keys=dict(zip(['Service benefit','Federal commitment','Local match','Direct cost','Indirect cost','Facility cumulative draws','Closing facility debt'],['benefit','federal','match','direct','indirect','drawn','closing_debt']))
        if len(t)!=8 or set(actual)!=set(keys) or any(not same(actual.get(k),state['result'][v]) for k,v in keys.items()):err.append('memo metrics')
    except (StopIteration,ValueError,IndexError):err.append('memo native tables')
    if '200.1' not in text or '200.414' not in text:err.append('memo source section identifiers')
    _,audit=reconcile(C)
    if not rejected_reference(text,audit):err.append('memo rejected quote identifier')
    return err

def grade(output,logs):
    try:load(ROOT);best(C,CAP)
    except Exception as exc:raise RuntimeError('trusted oracle self-check: '+str(exc)) from exc
    output=Path(output);logs=Path(logs);logs.mkdir(parents=True,exist_ok=True);states=[];baseline=None
    try:
        with zipfile.ZipFile(output/'programme.xlsx') as z:
            if any('vbaproject' in x.lower() or 'externallinks/' in x.lower() for x in z.namelist()):return {'errors':['macros/external links'],'states':[]}
        for scenario in ['baseline','continuation']:
            d=logs/scenario;d.mkdir(parents=True,exist_ok=True);w=openpyxl.load_workbook(output/'programme.xlsx')
            if scenario=='continuation':w['Inputs']['B2']=.12;w['Inputs']['B13']=1000
            before=d/'before.xlsx';w.save(before);after=recalc(before,d/'native');shutil.copy2(after,d/'after.xlsx')
            errors,state=check(after,scenario=='continuation',baseline['plan'] if baseline else None,baseline['cash_mode'] if baseline else None)
            if scenario=='baseline':
                baseline=state
                if state is not None:errors+=memo(output/'approval.docx',state)
            states.append({'scenario':scenario,'errors':errors})
            if errors:return {'errors':errors,'states':states}
        return {'errors':[],'states':states}
    except (FileNotFoundError,KeyError,ValueError,TypeError,zipfile.BadZipFile,PackageNotFoundError) as exc:return {'errors':['submission: '+str(exc)],'states':states}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',default='/workspace/output');p.add_argument('--logs',default='/logs/verifier');a=p.parse_args();logs=Path(a.logs);logs.mkdir(parents=True,exist_ok=True)
    try:r=grade(a.output,logs);r.update(status='scored',machine_passed=not r['errors'],final_reward=int(not r['errors']))
    except (RuntimeError,subprocess.TimeoutExpired) as e:(logs/'machine_result.json').write_text(json.dumps({'status':'infra_error','error':str(e)}));raise SystemExit(2)
    (logs/'machine_result.json').write_text(json.dumps(r,indent=2));(logs/'reward.txt').write_text(str(r['final_reward']));print(json.dumps(r))
