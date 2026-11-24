"""Technical diagnostics only. No scientific or visual claims are word-matched."""
import argparse,json,hashlib,os,csv,math
from pathlib import Path
from openpyxl import load_workbook
p=argparse.ArgumentParser();p.add_argument('--stage',choices=['draft','revision'],required=True);a=p.parse_args()
O=Path(os.environ.get('OUT_DIR','/work/out'));L=Path(os.environ.get('VERIFIER_LOG_DIR','/logs/verifier'));L.mkdir(parents=True,exist_ok=True)
checks=[];error=None;extracted=[]
def add(k,v):checks.append({'id':k,'passed':bool(v)})
try:
 w=load_workbook(O/'employment.xlsx');c=load_workbook(O/'employment.xlsx',data_only=True)
 add('readable_workbook',True)
 add('recognizable_numeric_business_draft',any(any(isinstance(x.value,(float,int)) and not isinstance(x.value,bool) for x in row) for s in w for row in s))
 add('independent_note',len((O/'research_note.md').read_text().strip())>0)
 with (O/'industry_mapping.csv').open() as f: rows=list(csv.reader(f))
 add('mapping_table',len(rows)>=2)
 if a.stage=='revision':
  forms=[(s.title,x.coordinate,x.value) for s in w for row in s for x in row if x.data_type=='f']
  add('editable_formulas',len(forms)>0)
  add('native_chart',sum(len(s._charts) for s in w)>0)
  add('formula_cached_without_errors',all(c[s][r].value is not None and c[s][r].data_type!='e' for s,r,f in forms))
  extracted=[{'sheet':s,'cell':r,'formula':f,'cached_value':c[s][r].value} for s,r,f in forms]
except Exception as e:error=type(e).__name__+': '+str(e);add('parse_error',False)
hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in O.iterdir() if p.is_file()} if O.exists() else {}
result={'stage':a.stage,'technical_diagnostic':int(bool(checks) and all(c['passed'] for c in checks)),'strict_pass':None,'scientific_review':'pending_independent_0_to_3_rubric','visual_review':'pending_native_readability_review_M_not_claimed','checks':checks,'error':error,'artifact_sha256':hashes,'formula_evidence':extracted}
(L/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));(L/'reward.json').write_text(json.dumps({'technical_diagnostic':result['technical_diagnostic']}))
if a.stage=='draft':(L/'draft_receipt.json').write_text(json.dumps({'producer':'separate_verifier','draft_sha256':{n:hashes[n] for n in ['employment.xlsx','research_note.md','industry_mapping.csv'] if n in hashes},'technical_diagnostic':result['technical_diagnostic']},indent=2))
print(json.dumps({k:v for k,v in result.items() if k not in ['formula_evidence','artifact_sha256']}))
