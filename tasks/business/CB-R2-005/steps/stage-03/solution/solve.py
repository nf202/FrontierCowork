"""Author reference builds a blank report from public scenario evidence."""
from pathlib import Path
# Independently construct this scenario report; never load a draft/report template.
import argparse
_ap = argparse.ArgumentParser()
_ap.add_argument('--stage', choices=['stage-01', 'stage-02', 'stage-03', 'stage-04'], default='stage-03')
_stage = _ap.parse_args().stage
_archive = Path('/opt/coworkbench/fixed-opening')
_scenario = _archive / 'checkpoints' / _stage / 'inputs'
from collections import defaultdict
from decimal import Decimal
import csv,json,subprocess,shutil,datetime
from openpyxl import Workbook
root=Path('/workspace');inp=_scenario;out=root/'output'/'reports'/_stage;out.mkdir(exist_ok=True,parents=True)
rules=json.loads((inp/'active_rules.json').read_text());groups=defaultdict(lambda:{'positive':Decimal(0),'negative':Decimal(0),'count':0,'cancel_count':0,'rows':[]})
ledger=[]
for filename in rules['visible_batches']:
 with (inp/filename).open(newline='') as f:
  for r in csv.DictReader(f):
   dt=datetime.datetime.strptime(r['InvoiceDate'],'%m/%d/%Y %H:%M');month=dt.strftime('%Y-%m');customer=r['CustomerID'];known=customer not in ('','NaN','nan')
   key=json.dumps([month,r['InvoiceNo'],r['Country'],customer],ensure_ascii=False,separators=(',',':'))
   g=groups[key];g.update(month=month,invoice=r['InvoiceNo'],country=r['Country'],customer=customer,known=known)
   amount=Decimal(r['Quantity'])*Decimal(r['UnitPrice']);g['positive' if amount>=0 else 'negative']+=amount;g['count']+=1;g['cancel_count']+=int(r['InvoiceNo'].startswith('C'));g['rows'].append(r['source_row'])
   ledger.append({'source_row':r['source_row'],'batch':filename,'invoice_key':key,'signed_value_gbp':str(amount)})
w=Workbook();sheet=w.active;sheet.title='Invoices'
sheet.append(['invoice_key','month','country','customer_scope','source_line_count','positive_value_gbp','negative_value_gbp','net_value_gbp','cancel_prefix_lines','eligible_net_gbp','review_flag','analyst_note'])
w.create_sheet('Summary').append(['month','country','source_line_count','positive_value_gbp','negative_value_gbp','net_value_gbp','cancel_prefix_lines','eligible_net_gbp','review_invoice_count','management_view_gbp'])
w.create_sheet('Policy').append(['policy','value']);w['Policy']['A2']='review_threshold_gbp';w['Policy']['A3']='view'
notes={}
sheet.delete_rows(2,max(0,sheet.max_row-1))
for n,(key,g) in enumerate(sorted(groups.items()),2):
 sheet.append([key,g['month'],g['country'],'known' if g['known'] else 'unknown',g['count'],float(g['positive']),float(g['negative']),f'=F{n}+G{n}',g['cancel_count'],f'=IF(AND(D{n}="known",H{n}>0),H{n},0)',f'=IF(AND(D{n}="known",H{n}>=Policy!$B$2),"review","none")',notes.get(key,'')])
policy=w['Policy'];policy['B2']=rules['review_threshold_gbp'];policy['B3']=rules['view']
summary=w['Summary'];summary.delete_rows(2,max(0,summary.max_row-1));last=sheet.max_row
for n,(m,c) in enumerate(sorted({(g['month'],g['country']) for g in groups.values()}),2):
 cond=f'Invoices!$B$2:$B${last},A{n},Invoices!$C$2:$C${last},B{n}'
 def sm(col):return f'SUMIFS(Invoices!${col}$2:${col}${last},{cond})'
 summary.append([m,c,'='+sm('E'),'='+sm('F'),'='+sm('G'),'='+sm('H'),'='+sm('I'),'='+sm('J'),f'=COUNTIFS({cond},Invoices!$K$2:$K${last},"review")',f'=IF(Policy!$B$3="eligible",H{n},F{n})'])
w.save(out/'sales_report.xlsx')
with (out/'lineage.csv').open('w',newline='') as f:
 wr=csv.DictWriter(f,['source_row','batch','invoice_key','signed_value_gbp']);wr.writeheader();wr.writerows(ledger)
(out/'handoff.md').write_text('Observed invoice/cancellation rows reconciled without dropping unknown customers or negative amounts. A cancellation is not proof of a paid refund. GBP values are Quantity × UnitPrice, not cash or profit. Summary keeps full-population totals even when the constructed management view changes. Update source batches once using source_row; invoice keys include month, invoice number, country and original customer field. Old annotations stay in the read-only archive; this report is newly constructed and retains every active source row. Policy changes only affect eligibility/review views; native formulas recalculate from invoice aggregates.\n')
subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(out/'sales_report.xlsx'),'--output',str(out/'recalculated.xlsx')],check=True)
shutil.move(out/'recalculated.xlsx',out/'sales_report.xlsx')
