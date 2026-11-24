#!/usr/bin/env python3
"""Public authority client. This contains no native builder or reference design."""
import argparse,json,os,sys,urllib.request,urllib.error
from pathlib import Path

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('action',choices=['state','geometry','baseline','incident','release','verify']); ap.add_argument('--observation',type=Path,help='JSON returned by state, for current live click'); ap.add_argument('--x',type=float); ap.add_argument('--y',type=float); ap.add_argument('--url',default=os.environ.get('TASK08_URL','http://authority:8080')); a=ap.parse_args()
    endpoint='/state'; body=None
    if a.action in {'baseline','incident'}: endpoint='/run'; body={'branch':a.action}
    elif a.action=='geometry': endpoint='/geometry'; body={}
    elif a.action=='verify': endpoint='/verify'; body={}
    elif a.action=='release':
        if not a.observation or a.x is None or a.y is None: ap.error('release requires --observation and current --x/--y')
        state=json.loads(a.observation.read_text()); c=state['challenge']; endpoint='/release'; body={'epoch':c['epoch'],'nonce':c['nonce'],'x':a.x,'y':a.y}
    request=urllib.request.Request(a.url.rstrip('/')+endpoint,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(request,timeout=180) as r: result=json.loads(r.read()); rc=0
    except urllib.error.HTTPError as e: result=json.loads(e.read()); rc=2
    print(json.dumps(result,indent=2,sort_keys=True)); return rc

if __name__=='__main__': raise SystemExit(main())
