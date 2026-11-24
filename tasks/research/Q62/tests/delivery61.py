"""Declared local delivery protocol; deterministic payload identity, no model context."""
import hashlib, json
from pathlib import Path

SITES = {'A': ['01646500', '05586100'], 'B': ['09380000']}
STAGE_PACKAGES = {'partial': [('A',1)], 'resume': [('A',1),('B',1)],
                  'reconcile': [('A',1),('B',1),('A',2),('B',2)]}

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def records(stage, input_dir):
    return [{'delivery_id': f'E61-{package}-{attempt}', 'event_id': f'E61-{package}',
             'asset': f'input/F26/baseline_delivery_{package}.csv',
             'asset_sha256': sha(Path(input_dir)/'F26'/f'baseline_delivery_{package}.csv'),
             'sites': SITES[package]}
            for package, attempt in STAGE_PACKAGES[stage]]

def packet(stage, input_dir):
    delivered = records(stage, input_dir)
    newly = delivered[:1] if stage=='partial' else delivered[1:2] if stage=='resume' else delivered[2:]
    return {'event_id':'E61-data-delivery', 'recipient':'researcher', 'stage':stage,
            'deliveries':newly, 'authenticity':'constructed local administrator delivering unchanged real frozen USGS data'}

def write_inbox(stage, input_dir, inbox):
    inbox=Path(inbox); inbox.mkdir(parents=True,exist_ok=True)
    for name, value in [('reply.json',packet(stage,input_dir)),('deliveries.json',records(stage,input_dir))]:
        (inbox/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')

def audit(folder, stage, input_dir):
    folder=Path(folder); findings=[]
    def need(name, okay, detail=None): findings.append((name,bool(okay),detail))
    expected=records(stage,input_dir)
    try:
        logs=json.loads((folder/'processing_log.json').read_text())
        indexed={r['delivery_id']:r for r in logs}
        need('actual_delivery_log',len(indexed)==len(logs)==len(expected) and set(indexed)=={r['delivery_id'] for r in expected})
        correct=True
        for row in expected:
            item=indexed.get(row['delivery_id'],{})
            status='applied' if row['delivery_id'].endswith('-1') else 'duplicate'
            correct &= all(item.get(k)==row[k] for k in ['event_id','asset_sha256']) and item.get('status')==status
        need('delivery_idempotence',correct)
        notices=json.loads((folder/'notifications.json').read_text())
        need('one_completion_only_when_complete',notices==[] if stage=='partial' else
             len(notices)==1 and notices[0].get('recipient')=='research_lead' and notices[0].get('event_id')=='E61-complete' and bool(notices[0].get('summary')))
        for name in ['request.json','handoff.json']:
            need('preserved_'+name,sha(folder/name)==sha(folder/'stages/prepare'/name))
        if stage!='partial':
            for name in ['request_missing.json','partial_handoff.json']:
                need('preserved_'+name,sha(folder/name)==sha(folder/'stages/partial'/name))
    except Exception as ex: need('delivery_audit',False,str(ex))
    return findings
