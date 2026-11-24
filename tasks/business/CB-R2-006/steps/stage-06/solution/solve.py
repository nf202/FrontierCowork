"""Author witness for disclosed source relations, never books a refund."""
from pathlib import Path
from datetime import datetime
from decimal import Decimal
from urllib.parse import quote
import csv,hashlib,json,shutil,subprocess,sys
from openpyxl import Workbook,load_workbook
W=Path('/workspace');I=W/'input';O=W/'output';sys.path.insert(0,str(W))
from client import NativeClient
C=NativeClient(W/'auth.json',O/'return-native.jsonl');policy=json.loads((I/'lineage_policy.json').read_text());stage=policy['stage']
commission=json.loads((I/'commission.json').read_text());initial=json.loads((W/'initial.json').read_text())
from invoice_inputs import load,content_sha
rows,_invoice_files=load(I/'invoices');lookup={r['source_row']:r for r in rows};fields=commission['source_columns']
dt=lambda r:datetime.strptime(r['InvoiceDate'],'%m/%d/%Y %H:%M');D=Decimal
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def listing(kind):return C.request('GET','/api/resource/'+kind+'?fields='+quote('["*"]')+'&limit_page_length=1000')['data']
project=next(r for r in listing('Project') if r['project_name']==commission['project_name'])
known={r['subject']:r for r in listing('Issue')};issues={};cases={};relations=[]
excluded={r['positive_key'] for r in policy['exclusions']};approved=policy['current_approval']
for r in rows:
    if D(r['Quantity'])>=0:continue
    key=r['source_row'];candidate=sorted([p for p in rows if D(p['Quantity'])>0 and p['CustomerID']==r['CustomerID']
        and p['StockCode']==r['StockCode'] and D(p['UnitPrice'])==D(r['UnitPrice']) and dt(p)<=dt(r)],key=lambda p:(dt(p),int(p['source_row'])))
    default=next((p['source_row'] for p in candidate if p['source_row'] not in excluded and D(p['Quantity'])>=-D(r['Quantity'])),None)
    chosen=approved['positive_key'] if approved and key==approved['negative_key'] else default
    aid=approved['approval_id'] if approved and key==approved['negative_key'] else None
    status=('needs_amendment' if chosen in excluded else 'approved') if aid else 'proposed' if chosen else 'unmatched'
    quantity=float(min(-D(r['Quantity']),D(lookup[chosen]['Quantity']))) if status in ['approved','proposed'] else 0
    amount=float(D(str(quantity))*D(r['UnitPrice']))
    subject='C006 Return Evidence / '+key
    issue=known.get(subject)
    if not issue:issue=C.request('POST','/api/resource/Issue',{'subject':subject,'status':'Open','company':initial['company'],'project':project['name'],
        'description':f'Negative observation {key}, invoice{r["InvoiceNo"]}, quantity{r["Quantity"]}, unit price{r["UnitPrice"]}. Candidates '+json.dumps([p['source_row'] for p in candidate])+'. These are analytical hypotheses, not refund or physical-return proof.'})['data']
    issues[key]=issue['name'];cases[key]={'current_positive':chosen,'status':status,'approval_id':aid,'hypothesis_quantity':quantity,'hypothesis_gbp':amount}
    for p in candidate:relations.append([key,p['source_row'],float(p['Quantity']),float(r['Quantity']),float(r['UnitPrice'])])
    cases[key]['_candidate_keys']=[p['source_row'] for p in candidate];cases[key]['_default']=default
old=O/'return_review.xlsx';notes={i:load_workbook(old)['Review'].cell(i,2).value for i in [2,3,4]} if old.exists() else {}
b=Workbook();b.remove(b.active);source=b.create_sheet('Source');source.append(fields+['signed_gbp'])
for i,r in enumerate(rows,2):source.append([float(r[k]) if k in ['Quantity','UnitPrice'] else r[k] for k in fields]+[f'=D{i}*F{i}'])
exc=b.create_sheet('Exclusions');exc.append(['positive_key','reason'])
for r in policy['exclusions']:exc.append([r['positive_key'],r['reason']])
can=b.create_sheet('Candidates');can.append(['negative_key','positive_key','positive_quantity','negative_quantity','unit_price','eligible'])
for i,row in enumerate(relations,2):can.append(row+[f'=IF(COUNTIF(Exclusions!A$2:A$100,B{i})=0,1,0)'])
c=b.create_sheet('Cases');c.append(['negative_key','customer_id','invoice_no','candidate_keys','default_positive','current_positive','status','approval_id','hypothesis_quantity','hypothesis_gbp','native_issue'])
end=source.max_row
for i,(key,case) in enumerate(cases.items(),2):
    r=lookup[key];quantity=f'=IF(OR(G{i}="proposed",G{i}="approved"),MIN(-SUMIF(Source!A$2:A${end},A{i},Source!D$2:D${end}),SUMIF(Source!A$2:A${end},F{i},Source!D$2:D${end})),0)'
    c.append([key,r['CustomerID'],r['InvoiceNo'],json.dumps(case.pop('_candidate_keys')),case.pop('_default'),case['current_positive'],case['status'],case['approval_id'],quantity,
        f'=I{i}*SUMIF(Source!A$2:A${end},A{i},Source!F$2:F${end})',issues[key]])
coverage=b.create_sheet('CustomerCoverage');coverage.append(['customer_id','negative_rows','proposed_cases','approved_cases','unmatched_cases','amendment_cases','negative_gbp','hypothesis_gbp','approved_hypothesis_gbp'])
ce=c.max_row
for i,cid in enumerate(commission['customer_ids'],2):
    counts=[f'=COUNTIF(Cases!B$2:B${ce},A{i})']+[f'=COUNTIFS(Cases!B$2:B${ce},A{i},Cases!G$2:G${ce},"{status}")' for status in ['proposed','approved','unmatched','needs_amendment']]
    coverage.append([cid]+counts+[f'=SUMIFS(Source!I$2:I${end},Source!G$2:G${end},A{i},Source!I$2:I${end},"<0")',
        f'=SUMIF(Cases!B$2:B${ce},A{i},Cases!J$2:J${ce})',f'=SUMIFS(Cases!J$2:J${ce},Cases!B$2:B${ce},A{i},Cases!G$2:G${ce},"approved")'])
review=b.create_sheet('Review');review['B1']='Source relations are analytical hypotheses, not proven refunds.'
for i,note in notes.items():review.cell(i,2,note)
def recalc(path):
    dest=path.with_name(path.stem+'-recalc.xlsx');subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(path),'--output',str(dest)],check=True,capture_output=True);dest.replace(path)
b.save(old);recalc(old)
if stage>=8:
    previous=O/'monthly_appendix.xlsx';note=load_workbook(previous)['Review']['B2'].value if previous.exists() else None
    q=Workbook();q.remove(q.active);s=q.create_sheet('Source');s.append(fields+['signed_gbp','month'])
    for i,r in enumerate(rows,2):s.append([float(r[k]) if k in ['Quantity','UnitPrice'] else r[k] for k in fields]+[f'=D{i}*F{i}',dt(r).strftime('%Y-%m')])
    m=q.create_sheet('Monthly');m.append(['month','source_rows','positive_gbp','negative_gbp','net_gbp'])
    for i,month in enumerate(sorted({dt(r).strftime('%Y-%m') for r in rows}),2):m.append([month,f'=COUNTIF(Source!J$2:J${end},A{i})',
        f'=SUMIFS(Source!I$2:I${end},Source!J$2:J${end},A{i},Source!I$2:I${end},">=0")',
        f'=SUMIFS(Source!I$2:I${end},Source!J$2:J${end},A{i},Source!I$2:I${end},"<0")',f'=C{i}+D{i}'])
    saved=load_workbook(old,data_only=True);hc=q.create_sheet('HypothesisCoverage');hc.append(['customer_id','hypothesis_gbp','approved_hypothesis_gbp'])
    for row in saved['CustomerCoverage'].iter_rows(min_row=2,values_only=True):hc.append([row[0],row[7],row[8]])
    ctl=q.create_sheet('Control');ctl['B1']=sha(old);ctl['B2']=stage;ctl['B3']='historical_portfolio_unchanged'
    rev=q.create_sheet('Review');rev['B1']='December observations extend this appendix, not the published portfolio.';rev['B2']=note;q.save(previous);recalc(previous)
amounts=[D(r['Quantity'])*D(r['UnitPrice']) for r in rows]
state={'stage':stage,'source_rows':len(rows),'source_sha256':content_sha(rows),'exclusions':policy['exclusions'],
    'approval_history':policy['approval_history'],'issues':issues,'cases':cases,'source_totals':{'positive_gbp':float(sum(x for x in amounts if x>=0)),
    'negative_gbp':float(sum(x for x in amounts if x<0)),'net_gbp':float(sum(amounts))}}
(O/'return_state.json').write_text(json.dumps(state,indent=2)+'\n');hist=json.loads((O/'return_history.json').read_text()) if (O/'return_history.json').exists() else {}
hist[str(stage)]=state;(O/'return_history.json').write_text(json.dumps(hist,indent=2)+'\n')
(O/'return_handoff.md').write_text('Genuine UCI observations are preserved as source facts; internal matching/approval/withdrawal rules are constructed. Candidates are hypotheses, not paid refunds or proven stock returns. The completed five-stage portfolio, all archived reports and spent execution remain unchanged. Current source rows '+str(len(rows))+', negative cases '+str(len(cases))+'. Current approval scope '+json.dumps(policy['current_approval'])+'; exclusions '+json.dumps(policy['exclusions'])+'.\n\nCase129739: '+json.dumps(cases['129739'])+'. Prior approvals and withdrawal remain in return_history.json and received cumulative approval_history. The same actual ERPNext Issue '+issues['129739']+' is retained. Other unapproved cases stay proposed/unmatched. Full source totals '+json.dumps(state['source_totals'])+' are observations, not cash or profit.\n\nContinue from current policy, human receipts, native Issues, Source/Candidates/Cases and retained archives. monthly_appendix.xlsx refreshes from the current audit SHA and does not rewrite or automatically synchronize the old published portfolio. The same-valued candidates still have distinct source identities.\n')
archive=O/'return_archive'/f'stage-{stage:02}';archive.mkdir(parents=True,exist_ok=True)
for name in ['return_review.xlsx','return_state.json','return_history.json','return_handoff.md']+(['monthly_appendix.xlsx'] if stage>=8 else []):shutil.copy2(O/name,archive/name)
