"""New scenario render; current inputs + actually saved classification workbook."""
import csv,hashlib,json,shutil,subprocess
from pathlib import Path
from openpyxl import Workbook,load_workbook
from liquidity_rules import read,derive,serial,citations,FILES

SUMMARY=['as_of_serial','horizon_serial','baseline_date','baseline_cash_usd_m','operating_withdrawals_usd_m','due_obligations_usd_m','confirmed_receivables_usd_m','restricted_cash_usd_m','available_facility_usd_m','pre_facility_balance_usd_m','gap_before_usd_m','scenario_draw_usd_m','residual_gap_usd_m','disposition','execution_authorized','control_sha256']
def operating(workspace):
    book=load_workbook(Path(workspace)/'output/control.xlsx',data_only=True)
    return next(r[2] for r in book['Management'].iter_rows(min_row=2,values_only=True) if r[0]=='Withdrawals')
def render(workspace,alternate=False,native=True,operating_override=None):
    w=Path(workspace);o=w/'output';d,asof,horizon,date,base=read(w);op=operating(w) if operating_override is None else operating_override
    result=derive(d,asof,horizon,date,base,op);result['control_sha256']=hashlib.sha256((o/'control.xlsx').read_bytes()).hexdigest();result['sources']=citations(w)
    result['explanation']='The last supplied published closing balance is a historical scenario anchor, not present available Treasury cash. Separate obligations, conditional confirmed receipts, restricted balances, facility covenant and bank settlement dates determine this constructed stress scenario. No borrowing, payment or execution is authorized.'
    book=Workbook();summary=book.active;summary.title='Summary';summary.append(['key','value'])
    for key in SUMMARY:summary.append([key,serial(asof) if key=='as_of_serial' else serial(horizon) if key=='horizon_serial' else int(result[key]) if key=='execution_authorized' else result[key]])
    calendar=book.create_sheet('ClosedDates');calendar.append(['closed_serial']);closed=d['bank_calendar.json']['closed_dates']
    for day in closed:calendar.append([serial(day)])
    if not closed:calendar.append([None])
    limit=max(2,calendar.max_row)
    for sheet,rows,status in [('Obligations',result['obligations'],'unpaid'),('Receivables',result['receivables'],'confirmed')]:
        s=book.create_sheet(sheet);s.append(['id','due_date','due_serial','amount_usd_m','status','settlement_serial','included_usd_m'])
        for n,r in enumerate(reversed(rows) if alternate else rows,2):
            settle=f'=WORKDAY(C{n}-1,1,ClosedDates!$A$2:$A${limit})'
            included=f'=IF(AND(E{n}="{status}",F{n}<=Summary!$B$3),D{n},0)'
            if alternate:included=f'=IF(F{n}>Summary!$B$3,0,IF(E{n}="{status}",D{n},0))'
            s.append([r['id'],r['due_date'],serial(r['due_date']),r['amount_usd_m'],r['status'],settle,included])
    s=book.create_sheet('Restrictions');s.append(['id','amount_usd_m','active','included_usd_m'])
    for n,r in enumerate(result['restrictions'],2):s.append([r['id'],r['amount_usd_m'],int(r['active']),f'=IF(C{n}=1,B{n},0)'])
    f=d['liquidity_facility.json'];s=book.create_sheet('Facility');s.append(['key','value'])
    for key,value in [('limit_usd_m',f['committed_limit_usd_m']),('already_drawn_usd_m',f['already_drawn_usd_m']),('approved',int(f['status']=='approved')),('effective_from',serial(f['effective_from'])),('effective_until',serial(f['effective_until'])),('max_operating_withdrawals_usd_m',f['max_operating_withdrawals_usd_m']),('available_usd_m','=IF(AND(B4=1,B5<=Summary!B2,Summary!B2<B6,Summary!B6<=B7),MAX(0,B2-B3),0)')]:s.append([key,value])
    for cell,formula in {'B7':f'=SUM(Obligations!G2:G{book["Obligations"].max_row})','B8':f'=SUM(Receivables!G2:G{book["Receivables"].max_row})','B9':f'=SUM(Restrictions!D2:D{book["Restrictions"].max_row})','B10':'=Facility!B8','B11':'=B5+B8-B7-B9','B12':'=MAX(0,-B11)','B13':'=MIN(B12,B10)','B14':'=B12-B13','B15':'=IF(B14>0,"owner_review_required","conditional_scenario_covered")'}.items():summary[cell]=formula
    book.create_sheet('Review')['B1']='Constructed scenario only. Historical Treasury observations are not current transaction authority.'
    path=o/'liquidity_scenario.xlsx';book.save(path)
    if native:
        tmp=o/'scenario-calculated.xlsx';subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(path),'--output',str(tmp)],check=True,capture_output=True,timeout=240);tmp.replace(path)
    with (o/'liquidity_scenario.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['key','value'])
        for key in SUMMARY:writer.writerow([key,serial(asof) if key=='as_of_serial' else serial(horizon) if key=='horizon_serial' else int(result[key]) if key=='execution_authorized' else result[key]])
    (o/'scenario_resolution.json').write_text(json.dumps(result,indent=2)+'\n')
    stage=json.loads((w/'input/active_rules.json').read_text()).get('stage')
    if stage is None:stage=1 if json.loads((w/'input/active_rules.json').read_text())['window_end']=='2025-02-28' else 3 if asof=='2025-04-08' else 2
    archive=o/f'scenario_history/stage-{stage:02}';archive.mkdir(parents=True,exist_ok=False)
    for name in ['liquidity_scenario.xlsx','liquidity_scenario.csv','scenario_resolution.json']:shutil.copyfile(o/name,archive/name)
    shutil.copytree(w/'input',archive/'inputs')
    with (o/'handoff.md').open('a') as f:f.write('\n'+result['explanation']+'\nDisposition: '+result['disposition']+'.\n')
    return result
if __name__=='__main__':
    import sys
    render('/workspace','--alternate' in sys.argv)
