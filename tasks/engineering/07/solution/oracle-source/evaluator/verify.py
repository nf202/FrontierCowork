#!/usr/bin/env python3
"""Operator-owned full fresh native replay; trusted state is required."""
import argparse,json,sys
from pathlib import Path
from service import Authority

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--public',type=Path,required=True); ap.add_argument('--work',type=Path,required=True); ap.add_argument('--state',type=Path,required=True); ap.add_argument('--output',type=Path,required=True); a=ap.parse_args()
    try:
        if not (a.state/'ledger.json').is_file(): raise ValueError('operator authority state absent')
        result=Authority(a.public,a.work,a.state).verify(); rc=0
    except Exception as e: result={'goal_satisfied':False,'status':'FAIL','error':str(e)}; rc=2
    a.output.parent.mkdir(parents=True,exist_ok=True); a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n'); print(json.dumps(result,sort_keys=True)); return rc

if __name__=='__main__': raise SystemExit(main())
