"""Public-only trace arithmetic for the deterministic author; not the verifier."""
import csv, hashlib, json
from pathlib import Path

BALANCE = ['lot_id','receipt_key','received_packs','dispatched_packs','returned_packs','waste_packs','adjustment_packs','expected_packs','counted_packs','variance_packs','trace_status','quantity_status','native_trace_task','native_quantity_task']
HOLD = 'HUMAN_REVIEW: LOT-B quantity chain needs independent review. Preserve Pending Review until an explicit release; balanced arithmetic is insufficient.'

def read(p):
    return list(csv.DictReader(p.open(newline='')))

def calculate(folder):
    folder=Path(folder); policy=json.loads((folder/'current.json').read_text()); stage=policy['stage']
    hashes={str(f.relative_to(folder)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(folder.rglob('*')) if f.is_file()}
    units={r['unit']:int(r['packs_per_unit']) for r in read(folder/'pack_units.csv')}
    def packs(r):return int(r['quantity'])*units[r['unit']]
    receipts=read(folder/'receipt_allocations.csv'); invoices={r['invoice_line']:r for r in read(folder/'invoice_lines.csv')}
    contacts=json.loads((folder/'contacts.json').read_text()); approvals={r['adjustment_id']:r for r in read(folder/'adjustment_approvals.csv')}; resolutions={r['dispatch_id']:r for r in read(folder/'dispatch_resolutions.csv')}
    maps={}
    for f in sorted((folder/'lot_links').glob('*.csv')):
        for r in read(f):
            if r['signed_by']==policy['trace_owner']:
                old=maps.get(r['lot_id'])
                if old is None or int(r['revision'])>int(old['revision']):maps[r['lot_id']]=r
    ds={}
    for f in sorted((folder/'dispatches').glob('*.csv')):
        for r in read(f):
            key=(r['revision'],r['lot_id'],r['customer_id'],r['quantity'],r['unit']);ds.setdefault(r['dispatch_id'],{})[key]=r
    dispatches={};exceptions=[]
    for key in sorted(set(ds)|set(resolutions)):
        vv=list(ds.get(key,{}).values()); resolution=resolutions.get(key); good=None; missing=False
        # A signed exact revision takes precedence even when only one older
        # variant survives. Missing selected evidence never authorizes fallback.
        if resolution and resolution['signed_by']==policy['trace_owner']:
            chosen=[r for r in vv if r['revision']==resolution['selected_revision']]
            if len(chosen)==1:good=chosen[0]
            elif not chosen:missing=True
        elif len(vv)==1:good=vv[0]
        dispatches[key]={'selected':good,'variants':sorted(vv,key=lambda r:r['revision'])}
        if missing:
            dispatches[key]['unresolved_reason']='selected_revision_missing'
            exceptions.append('dispatch_missing_selected_revision:'+key)
        elif good is None:exceptions.append('dispatch_conflict:'+key)
    counts={}
    for r in read(folder/'stock_counts.csv'):
        if r['signed_by']!=policy['count_owner']:continue
        if r['lot_id'] not in counts or int(r['revision'])>int(counts[r['lot_id']]['revision']):counts[r['lot_id']]=r
    lots={};returns=read(folder/'returns.csv');waste=read(folder/'waste.csv');adjustments=read(folder/'adjustments.csv')
    for r in receipts:
        lot=r['lot_id'];m=maps.get(lot);inv=invoices.get(m['invoice_line']) if m else None
        trace=bool(m and inv and inv['supplier_id']==r['supplier_id'] and inv['supplier_batch']==m['supplier_batch'] and packs(inv)==packs(r))
        if not trace:exceptions.append('trace_link:'+lot)
        # With no surviving variant the dispatch-to-lot relation itself is
        # unknown: do not silently certify any lot balance from zero movement.
        conflict=any(d['selected'] is None and (not d['variants'] or any(v['lot_id']==lot for v in d['variants'])) for d in dispatches.values())
        dispatched=None if conflict else sum(packs(d['selected']) for d in dispatches.values() if d['selected'] and d['selected']['lot_id']==lot)
        returned=0; return_problem=False
        for ret in [x for x in returns if x['lot_id']==lot]:
            d=dispatches.get(ret['dispatch_id'],{}).get('selected')
            if d and d['lot_id']==lot and d['customer_id']==ret['customer_id'] and packs(ret)<=packs(d):returned+=packs(ret)
            else:return_problem=True;exceptions.append('return_unmapped:'+ret['return_id'])
        adjustment=0; adjust_problem=False
        for a in [x for x in adjustments if x['lot_id']==lot]:
            sign=approvals.get(a['adjustment_id'])
            if sign and sign['signed_by']==policy['adjustment_owner'] and sign['valid_from']<=policy['as_of']<=sign['valid_until']:adjustment+=packs(a)
            else:adjust_problem=True;exceptions.append('adjustment_unsigned:'+a['adjustment_id'])
        received=packs(r); wasted=sum(packs(x) for x in waste if x['lot_id']==lot);counted=packs(counts[lot]);expected=None if dispatched is None else received-dispatched+returned-wasted+adjustment;variance=None if expected is None else counted-expected
        quantity='balanced' if expected is not None and variance==0 and not return_problem and not adjust_problem else 'needs_review'
        if variance not in (None,0):exceptions.append('count_variance:'+lot)
        lots[lot]={'receipt_key':r['receipt_key'],'invoice_line':m['invoice_line'] if trace else None,'supplier_batch':m['supplier_batch'] if trace else None,'received':received,'dispatched':dispatched,'returned':returned,'waste':wasted,'adjustment':adjustment,'expected':expected,'counted':counted,'variance':variance,'trace_status':'linked_internal' if trace else 'unresolved','quantity_status':quantity}
    if not contacts['suppliers']['SUP-B'].get('out_of_hours'):exceptions.append('contact_missing:SUP-B')
    return {'stage':stage,'lots':lots,'dispatches':dispatches,'exceptions':sorted(exceptions),'contacts':contacts,'input_sha256':hashes}
