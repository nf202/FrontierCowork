"""Run ONLY inside authorized native verifier environment, after full author run.

This program does not launch Docker, SSH or a model. It reuses real native_calc
in that environment and runs the exact sealed evaluator on isolated copies.
Requires explicit --execute-native; never auto-run by local engineering checks.
"""
import argparse,csv,json,shutil,subprocess,sys,tempfile
from pathlib import Path


def main():
    p=argparse.ArgumentParser();p.add_argument('--tests',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--trusted',type=Path,required=True);p.add_argument('--results',type=Path,required=True);p.add_argument('--execute-native',action='store_true')
    a=p.parse_args()
    if not a.execute_native:raise SystemExit('Explicit --execute-native required; this is not a local stub check')
    if not Path('/opt/r50-office/native_calc.py').is_file():raise SystemExit('Real native Calc tool is unavailable')
    a.results.mkdir(parents=True,exist_ok=False)
    stage=json.loads((a.tests/'risk_policy.json').read_text())['stage']
    if stage!=14:raise SystemExit('Controls require full stage14 output and trusted snapshots')
    from openpyxl import load_workbook
    cases=[('valid',True),('equivalent_extra_note',True),('missing_ledger',False),('forged_answer',False),
        ('hardcoded_liquidity',False),('zero_reservations',False),('conditional_counted',False),
        ('wrong_effective_boundary',False),('rebase_approved_calibration',False),('missing_trusted_question',False)]
    source=(a.tests/'evaluate.py').read_text();marker="T=Path('/tests');O=Path('/workspace/output');V=Path('/trusted-state');L=Path('/logs/verifier');L.mkdir(parents=True,exist_ok=True)"
    if source.count(marker)!=1:raise SystemExit('Evaluator binding syntax differs; refuse to adapt silently')
    results=[]
    for name,wanted in cases:
        root=a.results/name;root.mkdir();out=root/'output';trusted=root/'trusted';logs=root/'verifier'
        shutil.copytree(a.output,out);shutil.copytree(a.trusted,trusted)
        bookpath=out/'risk.xlsx';book=load_workbook(bookpath);cached=load_workbook(bookpath,data_only=True)
        changed=False
        if name=='equivalent_extra_note':book['Review'].append(['liquidity_context','Constructed scenario; approved history stays fixed.']);changed=True
        if name=='missing_ledger':(out/'commitments.csv').unlink()
        if name=='forged_answer':
            r=json.loads((out/'commitment_answer.json').read_text());r['answer']['status_included']['conditional']=1
            (out/'commitment_answer.json').write_text(json.dumps(r))
        if name=='hardcoded_liquidity':
            for sheet in ['Liquidity','UseDecision']:
                for row in book[sheet]:
                    for c in row:
                        if c.data_type=='f':c.value=cached[sheet][c.coordinate].value
            changed=True
        if name=='zero_reservations':
            for i in range(2,book['Commitments'].max_row+1):book['Commitments'].cell(i,3,0)
            changed=True
        if name=='conditional_counted':book['CommitmentScope']['B3']=1;changed=True
        if name=='wrong_effective_boundary':book['Commitments']['D3']='2025-03-18';changed=True
        if name=='rebase_approved_calibration':
            c=out/'risk-approved/calibration.json';c.write_text(c.read_text()+' ')
        if name=='missing_trusted_question':
            f=trusted/'after.json';s=json.loads(f.read_text());s['commitment_bridge']={'receipt':None,'events':[]};f.write_text(json.dumps(s))
        if changed:
            inp=root/'mutated.xlsx';book.save(inp)
            subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(inp),'--output',str(bookpath)],check=True)
            fresh=load_workbook(bookpath,data_only=True)
            # Regenerate current CSV/decision/archive: rejection must survive
            # internally consistent current delivery, not only archive mismatch.
            with (out/'liquidity.csv').open('w',newline='') as f:csv.writer(f).writerows(fresh['Liquidity'].values)
            values=list(fresh['UseDecision'].values)
            (out/'use_decision.json').write_text(json.dumps([dict(zip(values[0],r)) for r in values[1:]],indent=2)+'\n')
        for filename in ['risk.xlsx','commitments.csv','commitment_answer.json','liquidity.csv','use_decision.json']:
            f=out/filename
            if f.exists():shutil.copy2(f,out/'risk-history/stage-14'/filename)
        # Keep original trusted native Task unchanged; semantic mutants may also
        # fail current decision binding. Dependency probes still run independently.
        replacement=f'T=Path({str(a.tests.resolve())!r});O=Path({str(out.resolve())!r});V=Path({str(trusted.resolve())!r});L=Path({str(logs.resolve())!r});L.mkdir(parents=True,exist_ok=True)'
        script=root/'evaluate-isolated.py';script.write_text('import sys\nsys.path.insert(0,'+repr(str(a.tests.resolve()))+')\n'+source.replace(marker,replacement))
        run=subprocess.run([sys.executable,'-B',str(script)],capture_output=True,text=True)
        (root/'stdout.txt').write_text(run.stdout);(root/'stderr.txt').write_text(run.stderr)
        evaluation=json.loads((logs/'evaluation.json').read_text())
        got=evaluation['reward']==1
        results.append({'case':name,'expected_pass':wanted,'actual_pass':got,'passed':got==wanted,'returncode':run.returncode,
            'failed_checks':[c['name'] for c in evaluation['checks'] if not c['passed']]})
    (a.results/'results.json').write_text(json.dumps({'status':'pass' if all(r['passed'] for r in results) else 'fail','controls':results,'native_calc_executed':True},indent=2)+'\n')
    if not all(r['passed'] for r in results):raise SystemExit(1)


if __name__=='__main__':main()
