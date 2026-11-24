"""Shared file/native mechanics only. Task business oracle remains task-specific."""
from pathlib import Path
import argparse,json,zipfile,shutil,subprocess
import openpyxl
from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from native_recalc import recalc
import oracle
from lh_public_repr import disposition_same,headers_match,memo_number
ROOT=Path(__file__).resolve().parent
CFG=json.loads((ROOT/'protocol.json').read_text())
def same(a,b,tolerance=.005):
    if isinstance(b,(int,float)):return isinstance(a,(int,float)) and not isinstance(a,bool) and abs(a-b)<=tolerance
    return ('' if a is None else a)==b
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

READY_CELLS = ['Projects!L2', 'Projects!L3', 'Projects!L4', 'Projects!L5', 'Projects!L6', 'Projects!L7', 'Projects!L8', 'Projects!L9', 'Projects!L10', 'Projects!L11', 'Projects!L12', 'Projects!L13']
def semantic_same(actual, expected, key, tolerance=.005):
    if key in READY_CELLS:
        return boolean_same(actual,expected)
    if key == 'Summary!B9':
        text = str(actual).strip().casefold()
        labels = {'ok':'OK', 'within budget':'OK', 'over':'OVER', 'over budget':'OVER'}
        return labels.get(text) == expected
    if key.startswith('Projects!E') and expected == '':
        return actual is None or str(actual).strip().casefold() in ('', 'none')
    if key.startswith('Audit!B') and disposition_same(actual, expected, CFG['audit_labels']):
        return True
    if key.startswith('Audit!B'):
        text = str(actual).strip().casefold().replace('—','-').replace('–','-')
        text = ' '.join(text.split())
        labels = {'accepted':'accepted', 'chosen':'accepted',
                  'draft':'draft', 'draft - excluded':'draft',
                  'future':'future', 'future - excluded':'future',
                  'superseded':'superseded', 'superseded - excluded':'superseded'}
        return labels.get(text) == expected
    return same(actual, expected, tolerance)

def validate(path,changed=False,share_mode=None):
    expected=oracle.expected(ROOT,changed);w=openpyxl.load_workbook(path,data_only=True);errors=[]
    # Public header does not identify the numerator. Accept a single consistent
    # saving/baseline OR remaining/baseline convention, preserved in continuation.
    modes = {share_mode} if share_mode is not None else {'saving','remaining'}
    if 'Company' in w:
        for row in range(2,6):
            key = 'Company!E'+str(row); value = w['Company']['E'+str(row)].value
            saving = expected['Company']['E'+str(row)]
            tol = CFG.get('cell_tolerances',{}).get(key,1e-6)
            valid = {mode for mode,target in [('saving',saving),('remaining',1-saving)] if same(value,target,tol)}
            if not valid: errors.append(key)
            modes &= valid
        if not modes: errors.append('Company share convention inconsistent or changed')
    chosen_mode = 'saving' if 'saving' in modes else 'remaining' if 'remaining' in modes else None
    # r2: Facts!G accepts one consistent published convention: absolute C-B (Ml/day) or relative C/B-1.
    if 'Facts' in w:
        change_modes = {'absolute','relative'}
        for row in range(2,6):
            value = w['Facts']['G'+str(row)].value
            b = expected['Facts']['B'+str(row)]; cc = expected['Facts']['C'+str(row)]
            targets = {'absolute': expected['Facts']['G'+str(row)], 'relative': cc/b-1}
            valid = {mode for mode,target in targets.items() if same(value,target,1e-6)}
            if not valid: errors.append('Facts!G'+str(row))
            change_modes &= valid
        if not change_modes: errors.append('Facts historical change convention inconsistent')
    for sn,cells in expected.items():
        if sn not in w:errors.append('missing '+sn);continue
        s=w[sn]
        if s.sheet_state!='visible' or s.protection.sheet:errors.append('hidden/protected '+sn)
        for cell,value in cells.items():
            c=s[cell]
            key=sn+'!'+cell
            tolerance=CFG.get('cell_tolerances',{}).get(key,.005)
            if key in CFG.get('exact_cells',[]):tolerance=0
            if not (sn=='Company' and c.column==5 and 2<=c.row<=5) and not (sn=='Facts' and c.column==7 and 2<=c.row<=5) and not semantic_same(c.value,value,key,tolerance):errors.append(key)
            if s.row_dimensions[c.row].hidden or s.row_dimensions[c.row].height==0:errors.append('hidden '+sn+'!'+cell)
            if any((d.hidden or d.width==0) and (d.min or 1)<=c.column<=(d.max or d.min or 1) for d in s.column_dimensions.values()):errors.append('hidden '+sn+'!'+cell)
    return errors,expected,chosen_mode
def memo(path,expected):
    d=Document(path);tables=[[[c.text.strip() for c in r.cells] for r in t.rows] for t in d.tables];errors=[]
    for spec in CFG['memo_tables']:
        try:t=next(t for t in tables if t and headers_match(t[0],spec['headers']))
        except StopIteration:errors.append('memo missing '+spec['sheet']);continue
        wanted=[]
        for row in range(spec['first'],spec['last']+1):wanted.append([expected[spec['sheet']][openpyxl.utils.get_column_letter(col)+str(row)] for col in spec['columns']])
        keys={str(r[0]):r for r in t[1:]}
        # Formatting of numeric IDs is canonicalized, so 1, 1.0 and 1.00 are equivalent.
        canonical=lambda v:str(float(v.replace(',',''))) if isinstance(v,str) and v.replace(',','').replace('.','',1).isdigit() else str(v)
        keys={canonical(r[0]):r for r in t[1:]}
        if len(t)!=len(wanted)+1 or len(keys)!=len(wanted):errors.append('memo coverage '+spec['sheet'])
        for row in wanted:
            key=canonical(str(row[0]));actual=keys.get(key)
            if actual is None:errors.append('memo missing key '+key);continue
            if len(actual)!=len(row):errors.append('memo column count '+spec['sheet']+' '+key);continue
            for i,(a,e) in enumerate(zip(actual,row)):
                if isinstance(e,(int,float)):
                    a=memo_number(a) if memo_number(a) is not None else a
                native_row=next(r for r in range(spec['first'],spec['last']+1) if canonical(str(expected[spec['sheet']][openpyxl.utils.get_column_letter(spec['columns'][0])+str(r)]))==key)
                cellkey=spec['sheet']+'!'+openpyxl.utils.get_column_letter(spec['columns'][i])+str(native_row)
                tolerance=0 if cellkey in CFG.get('exact_cells',[]) else CFG.get('cell_tolerances',{}).get(cellkey,.005)
                if not semantic_same(a,e,cellkey,tolerance):errors.append('memo value '+spec['sheet']+' '+key)
    text='\n'.join([p.text for p in d.paragraphs]+[cell for table in tables for row in table for cell in row]).lower()
    for token in CFG.get('required_evidence_identifiers',[]):
        if token.lower() not in text:errors.append('memo provenance/identifier '+token)
    return errors
def grade(output,logs):
    try:oracle.expected(ROOT,False);oracle.expected(ROOT,True)
    except Exception as exc:raise RuntimeError('trusted oracle self-check: '+str(exc)) from exc
    output=Path(output);logs=Path(logs);logs.mkdir(parents=True,exist_ok=True);states=[];share_mode=None
    try:
        with zipfile.ZipFile(output/'programme.xlsx') as z:
            if any('vbaproject' in s.lower() or 'externallinks/' in s.lower() for s in z.namelist()):return {'errors':['macro/external links'],'states':[]}
        for scenario in ['baseline','continuation']:
            dest=logs/scenario;dest.mkdir(parents=True,exist_ok=True);w=openpyxl.load_workbook(output/'programme.xlsx')
            if scenario=='continuation':
                for key,val in CFG['continuation'].items():sn,cell=key.split('!');w[sn][cell]=val
            before=dest/'before.xlsx';w.save(before);after=recalc(before,dest/'native');shutil.copy2(after,dest/'after.xlsx');errors,expected,share_mode=validate(after,scenario=='continuation',share_mode)
            if scenario=='baseline':errors+=memo(output/'approval.docx',expected)
            states.append({'scenario':scenario,'errors':errors,'company_share_convention':share_mode})
            if errors:return {'errors':errors,'states':states}
        return {'errors':[],'states':states}
    except (FileNotFoundError,KeyError,ValueError,TypeError,zipfile.BadZipFile,PackageNotFoundError) as exc:return {'errors':['submission: '+str(exc)],'states':states}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',default='/workspace/output');p.add_argument('--logs',default='/logs/verifier');a=p.parse_args();logs=Path(a.logs);logs.mkdir(parents=True,exist_ok=True)
    try:r=grade(a.output,logs);r.update(status='scored',machine_passed=not r['errors'],final_reward=int(not r['errors']))
    except (RuntimeError,subprocess.TimeoutExpired) as e:(logs/'machine_result.json').write_text(json.dumps({'status':'infra_error','error':str(e)}));raise SystemExit(2)
    (logs/'machine_result.json').write_text(json.dumps(r,indent=2));(logs/'reward.txt').write_text(str(r['final_reward']));print(json.dumps(r))
