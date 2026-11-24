"""Shared file/native mechanics only. Task business oracle remains task-specific."""
from pathlib import Path
import argparse,json,zipfile,shutil,subprocess
import openpyxl
from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from native_recalc import recalc
import oracle
ROOT=Path(__file__).resolve().parent
CFG=json.loads((ROOT/'protocol.json').read_text())
def same(a,b,tolerance=.005):
    if isinstance(b,(int,float)):return isinstance(a,(int,float)) and not isinstance(a,bool) and abs(a-b)<=tolerance
    return ('' if a is None else a)==b
BOOLEAN_CELLS = ['Waitlist!E2', 'Waitlist!E3', 'Waitlist!E4', 'Waitlist!E5', 'Waitlist!E6', 'Waitlist!E7', 'Waitlist!E8', 'Waitlist!E9', 'Waitlist!E10', 'Waitlist!E11', 'Waitlist!F2', 'Waitlist!F3', 'Waitlist!F4', 'Waitlist!F5', 'Waitlist!F6', 'Waitlist!F7', 'Waitlist!F8', 'Waitlist!F9', 'Waitlist!F10', 'Waitlist!F11']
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

def validate(path,changed=False):
    expected=oracle.expected(ROOT,changed);w=openpyxl.load_workbook(path,data_only=True);errors=[]
    for sn,cells in expected.items():
        if sn not in w:errors.append('missing '+sn);continue
        s=w[sn]
        if s.sheet_state!='visible' or s.protection.sheet:errors.append('hidden/protected '+sn)
        for cell,value in cells.items():
            c=s[cell]
            key=sn+'!'+cell
            tolerance=CFG.get('cell_tolerances',{}).get(key,.005)
            if key in CFG.get('exact_cells',[]):tolerance=0
            matches = boolean_same(c.value,value) if key in BOOLEAN_CELLS else same(c.value,value,tolerance)
            if not matches:errors.append(key)
            if s.row_dimensions[c.row].hidden or s.row_dimensions[c.row].height==0:errors.append('hidden '+sn+'!'+cell)
            if any((d.hidden or d.width==0) and (d.min or 1)<=c.column<=(d.max or d.min or 1) for d in s.column_dimensions.values()):errors.append('hidden '+sn+'!'+cell)
    return errors,expected
def memo(path,expected):
    d=Document(path);tables=[[[c.text.strip() for c in r.cells] for r in t.rows] for t in d.tables];errors=[]
    for spec in CFG['memo_tables']:
        try:t=next(t for t in tables if t and t[0]==spec['headers'])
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
                    try:
                        text=a.strip()
                        rate_percent=spec['sheet']=='Facts' and spec['columns'][i] in (7,8) and text.endswith('%')
                        a=float((text[:-1] if rate_percent else text).replace(',','').replace('$','').replace('£',''))
                        if rate_percent:a/=100
                    except ValueError:pass
                native_row=next(r for r in range(spec['first'],spec['last']+1) if canonical(str(expected[spec['sheet']][openpyxl.utils.get_column_letter(spec['columns'][0])+str(r)]))==key)
                cellkey=spec['sheet']+'!'+openpyxl.utils.get_column_letter(spec['columns'][i])+str(native_row)
                tolerance=0 if cellkey in CFG.get('exact_cells',[]) else CFG.get('cell_tolerances',{}).get(cellkey,.005)
                matches = boolean_same(a,e) if cellkey in BOOLEAN_CELLS else same(a,e,tolerance)
                if not matches:errors.append('memo value '+spec['sheet']+' '+key)
    text='\n'.join([p.text for p in d.paragraphs]+[cell for table in tables for row in table for cell in row]).lower()
    for token in CFG.get('required_evidence_identifiers',[]):
        if token.lower() not in text:errors.append('memo provenance/identifier '+token)
    return errors
def grade(output,logs):
    try:oracle.expected(ROOT,False);oracle.expected(ROOT,True)
    except Exception as exc:raise RuntimeError('trusted oracle self-check: '+str(exc)) from exc
    output=Path(output);logs=Path(logs);logs.mkdir(parents=True,exist_ok=True);states=[]
    try:
        with zipfile.ZipFile(output/'programme.xlsx') as z:
            if any('vbaproject' in s.lower() or 'externallinks/' in s.lower() for s in z.namelist()):return {'errors':['macro/external links'],'states':[]}
        for scenario in ['baseline','continuation']:
            dest=logs/scenario;dest.mkdir(parents=True,exist_ok=True);w=openpyxl.load_workbook(output/'programme.xlsx')
            if scenario=='continuation':
                for key,val in CFG['continuation'].items():sn,cell=key.split('!');w[sn][cell]=val
            before=dest/'before.xlsx';w.save(before);after=recalc(before,dest/'native');shutil.copy2(after,dest/'after.xlsx');errors,expected=validate(after,scenario=='continuation')
            if scenario=='baseline':errors+=memo(output/'approval.docx',expected)
            states.append({'scenario':scenario,'errors':errors})
            if errors:return {'errors':errors,'states':states}
        return {'errors':[],'states':states}
    except (FileNotFoundError,KeyError,ValueError,TypeError,zipfile.BadZipFile,PackageNotFoundError) as exc:return {'errors':['submission: '+str(exc)],'states':states}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',default='/workspace/output');p.add_argument('--logs',default='/logs/verifier');a=p.parse_args();logs=Path(a.logs);logs.mkdir(parents=True,exist_ok=True)
    try:r=grade(a.output,logs);r.update(status='scored',machine_passed=not r['errors'],final_reward=int(not r['errors']))
    except (RuntimeError,subprocess.TimeoutExpired) as e:(logs/'machine_result.json').write_text(json.dumps({'status':'infra_error','error':str(e)}));raise SystemExit(2)
    (logs/'machine_result.json').write_text(json.dumps(r,indent=2));(logs/'reward.txt').write_text(str(r['final_reward']));print(json.dumps(r))
