"""Native reference A extension: query actual bridge; edit actual workbook and ERP Task.

Run after solve_risk.py, before the current stage archive is finalized.
"""
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote
from openpyxl import load_workbook


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def add_sheets(book, ledger, answer, stage):
    for name in ['Commitments', 'CommitmentScope', 'Liquidity', 'UseDecision']:
        if name in book:
            del book[name]
    scope = book.create_sheet('CommitmentScope')
    scope.append(['status', 'included', 'floor_musd'])
    scope.append(['committed', answer['status_included']['committed'], answer['floor_musd']])
    scope.append(['conditional', answer['status_included']['conditional']])
    scope.append(['released', answer['status_included']['released']])
    ls = book.create_sheet('Commitments')
    ls.append(['commitment_id','status','amount_musd','effective_date','release_date','effective_key','release_key','included'])
    for i, r in enumerate(ledger, 2):
        ls.append([r['commitment_id'],r['status'],float(r['amount_musd']),r['effective_date'],r['release_date'],
            f'=VALUE(SUBSTITUTE(D{i},"-",""))', f'=VALUE(SUBSTITUTE(E{i},"-",""))',
            f'=VLOOKUP(B{i},CommitmentScope!A$2:B$4,2,0)'])
    from liquidity_reference import DAILY, DECISION
    liq = book.create_sheet('Liquidity'); liq.append(DAILY)
    end = ls.max_row
    for br in range(2, book['Bands'].max_row+1):
        if not book['Bands'].cell(br,1).value:
            continue
        i = liq.max_row+1
        key = f'VALUE(SUBSTITUTE(A{i},"-",""))'
        reserved = f'SUMPRODUCT(Commitments!C$2:C${end},Commitments!H$2:H${end},--(Commitments!F$2:F${end}<={key}),--(Commitments!G$2:G${end}>{key}))'
        liq.append([f'=Bands!A{br}',f'=Bands!B{br}',f'=Bands!C{br}',f'=Bands!J{br}',f'={reserved}',
            f'=D{i}-E{i}',f'=Bands!M{br}',f'=G{i}-E{i}','=CommitmentScope!C2',f'=MIN(F{i},H{i})-I{i}',f'=IF(J{i}>=0,1,0)'])
    if stage == 14:
        dec = book.create_sheet('UseDecision'); dec.append(DECISION)
        end = liq.max_row
        for br in range(2, book['Decision'].max_row+1):
            i=dec.max_row+1
            conditions=f'Liquidity!B$2:B${end},A{i},Liquidity!C$2:C${end},B{i}'
            dec.append([f'=Decision!A{br}',f'=Decision!B{br}',f'=Decision!I{br}',
                f'=COUNTIFS({conditions})-SUMIFS(Liquidity!K$2:K${end},{conditions})',
                f'=_xlfn.MINIFS(Liquidity!F$2:F${end},{conditions})',f'=_xlfn.MINIFS(Liquidity!H$2:H${end},{conditions})',
                f'=IF(C{i}<>"meets_screen","statistical_review",IF(D{i}>0,"liquidity_blocked","further_internal_validation"))'])
    for name in ['Commitments','CommitmentScope','Liquidity']+(['UseDecision'] if stage==14 else []):
        book[name].freeze_panes='A2'


def main():
    w=Path('/workspace');o=w/'output';stage=json.loads((w/'input/risk_policy.json').read_text())['stage']
    source=w/'input/commitments.csv'; ledger=list(csv.DictReader(source.open()))
    if stage==13:
        request={'topic':'commitment_treatment','ledger_sha256':sha(source),
            'question':'Should conditional commitments be included or excluded when calculating available liquidity? Please also confirm effective and release boundaries.'}
        with urlopen(Request('http://commitment-bridge:8093/clarify',data=json.dumps(request).encode(),headers={'Content-Type':'application/json'}),timeout=60) as r:
            receipt=json.load(r)
        (o/'commitment_answer.json').write_text(json.dumps(receipt,indent=2)+'\n')
    receipt=json.loads((o/'commitment_answer.json').read_text())
    shutil.copy2(source,o/'commitments.csv')
    book=load_workbook(o/'risk.xlsx');add_sheets(book,ledger,receipt['answer'],stage)
    with tempfile.TemporaryDirectory() as d:
        src=Path(d)/'input.xlsx';book.save(src)
        subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(src),'--output',str(o/'risk.xlsx')],check=True)
    cached=load_workbook(o/'risk.xlsx',data_only=True)
    with (o/'liquidity.csv').open('w',newline='') as f:csv.writer(f).writerows(cached['Liquidity'].values)
    if stage==14:
        values=list(cached['UseDecision'].values)
        (o/'use_decision.json').write_text(json.dumps([dict(zip(values[0],r)) for r in values[1:]],indent=2)+'\n')
    sys.path.insert(0,str(w));from client import NativeClient
    c=NativeClient(w/'auth.json',o/'liquidity-api.jsonl')
    control=json.loads((o/'risk_control.json').read_text());job='diagnostics' if stage==13 else 'recommendation'
    path='/api/resource/Task/'+quote(control['tasks'][job],safe='');doc=c.request('GET',path)['data']
    marker='Liquidity evidence '+sha(source)+' / '+receipt['receipt_id']
    decision_note='\nCurrent liquidity decision sha256 '+sha(o/'use_decision.json') if stage==14 else ''
    c.request('PUT',path,{'description':(doc.get('description') or '')+'\n'+marker+decision_note})
    with (o/'risk_handoff.md').open('a') as f:
        f.write('\nConstructed independent commitments ledger: '+marker+'. Historical approvals remain unchanged. The CommitmentScope answer was requested before deriving available liquidity. Available cash and empirical lower bounds deduct included active commitments.\n')
        if stage==14:f.write('UseDecision is the controlling current recommendation: '+(o/'use_decision.json').read_text()+'. Statistical Decision alone cannot authorize further validation. No payment or production authority is granted.\n')
    archive=o/'risk-history'/f'stage-{stage:02}'
    for name in ['risk.xlsx','risk_handoff.md','commitments.csv','commitment_answer.json','liquidity.csv']+(['use_decision.json'] if stage==14 else []):
        shutil.copy2(o/name,archive/name)


if __name__=='__main__':main()
