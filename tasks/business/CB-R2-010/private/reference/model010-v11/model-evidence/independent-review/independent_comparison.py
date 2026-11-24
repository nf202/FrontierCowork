"""Independent public/raw-source derivation, never importing author solver/scorer."""
from pathlib import Path
import csv,json,hashlib,tarfile,tomllib,math
from collections import Counter
from fractions import Fraction
from openpyxl import load_workbook
O=Path('/Users/xfz/enisia/CoworkAgent/docs/research/20261030-real50-completion/model-measurement/astra010-standardization-v4-h11-serial1-evidence/independent-review');R=Path('/Users/xfz/enisia/CoworkAgent');T=Path('/Users/xfz/enisia/CoworkAgent/docs/research/20261030-real50-completion/model-measurement/astra010-standardization-v4-h11-serial1/CB-R2-010');E=Path('/Users/xfz/enisia/CoworkAgent/docs/research/20261030-real50-completion/model-measurement/astra010-standardization-v4-h11-serial1-evidence')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
total=0;fail=[]
def ck(name,value):
 global total
 total+=1
 if not value:fail.append(name)
def eq(a,b):
 return a in (None,'') if b is None else isinstance(a,(float,int)) and not isinstance(a,bool) and abs(a-float(b))<1e-9
def readcsv(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
rawpath=R/'docs/materials/20261029-business-real50-v2/raw/uci-bank-data.response'
raw=readcsv(rawpath);src=readcsv(T/'public/input/records.csv');sr=json.loads((T/'source_record.json').read_text())
ck('source original hash',sha(rawpath)==sr['original_source']['sources'][0]['sha256'])
ck('distributed hash',sha(T/'public/input/records.csv')==sr['distributed_excerpt_sha256'])
ck('45211 rows',len(raw)==len(src)==45211)
for i,(a,b) in enumerate(zip(raw,src),2):
 ck('raw projection row '+str(i),b=={'source_row':str(i),'contact':a['contact'],'month':a['month'],'y':a['y']})
months='jan feb mar apr may jun jul aug sep oct nov dec'.split()
counts=Counter((r['month'],r['contact']) for r in raw)
yes=Counter((r['month'],r['contact']) for r in raw if r['y']=='yes')
references={}
# Independently transcribe the PUBLIC analytical policy. Tests/spec is not an oracle.
for stage in [4,5,6]:
 weights={m:2 if stage>=5 and m in ['feb','nov'] else 1 for m in months};excluded={'may'} if stage>=5 else set();minimum=200
 eligible=[m for m in months if all(counts[m,c]>=minimum for c in ['cellular','telephone']) and m not in excluded]
 mass=sum(weights[m] for m in eligible);channels={}
 for c in ['cellular','telephone']:
  n=sum(counts[m,c] for m in months);y=sum(yes[m,c] for m in months);sn=sum(counts[m,c] for m in eligible);sy=sum(yes[m,c] for m in eligible)
  pooled=Fraction(y,n);support=Fraction(sy,sn);standard=sum(Fraction(weights[m],mass)*Fraction(yes[m,c],counts[m,c]) for m in eligible)
  channels[c]=[n,y,pooled,sn,sy,support,standard,standard-pooled]
 references[stage]={'weights':weights,'excluded':sorted(excluded),'eligible':eligible,'mass':mass,'channels':channels}
native=[];input_bindings={}
for variant in ['actual_model']:
 for name,digest in json.loads((E/'download-binding.json').read_text())['sha256'].items():ck('download:'+name,sha(E/name)==digest)
 trial=next(E.glob('jobs/*/CB-R2-010__*'));j=json.loads((trial/'result.json').read_text());steps=j['step_results']
 for stage,step in enumerate(steps,1):
  expected=0 if variant=='nop' else 1
  ck('step valid '+variant+str(stage),step['step_name']==f'stage-{stage:02}' and step.get('exception_info') is None and step['verifier_result']['rewards']['reward']==expected)
  native.append({'variant':variant,'stage':stage,'reward':step['verifier_result']['rewards']['reward']})
  if stage<4:continue
  p=trial/f'steps/stage-{stage:02}/artifacts/workspace/output/channels.xlsx';input_bindings[str(p.relative_to(R))]=sha(p)
  w=load_workbook(p,read_only=True,data_only=True);ref=references[stage];rows=list(w['Records'].iter_rows(min_row=2,values_only=True))
  ck('full records preserved '+variant+str(stage),len(rows)==len(raw) and all(tuple(r)==(i+2,raw[i]['contact'],raw[i]['month'],raw[i]['y']) for i,r in enumerate(rows)))
  summary={(r[0],r[1]):r for r in w['Summary'].iter_rows(min_row=2,values_only=True)};ck('all36groups '+variant+str(stage),len(summary)==36)
  for key,r in summary.items():ck('summary '+variant+str(stage)+str(key),eq(r[2],counts[key]) and eq(r[3],yes[key]) and eq(r[4],Fraction(yes[key],counts[key]) if counts[key] else None))
  rows={r[0]:r for r in w['ComparisonInputs'].iter_rows(min_row=2,values_only=True) if r[0] is not None};ck('all12comparisonmonths '+variant+str(stage),set(rows)==set(months))
  for m in months:
   r=rows[m]
   for c,offset in [('cellular',1),('telephone',4)]:
    for col,val in [(offset,counts[m,c]),(offset+1,yes[m,c]),(offset+2,Fraction(yes[m,c],counts[m,c]) if counts[m,c] else None)]:ck('input '+variant+str(stage)+m+str(col),eq(r[col],val))
   for col,val in [(7,ref['weights'][m]),(8,int(m in ref['excluded'])),(9,int(m in ref['eligible'])),(10,Fraction(ref['weights'][m],ref['mass']) if m in ref['eligible'] else 0)]:ck('policy '+variant+str(stage)+m+str(col),eq(r[col],val))
  for row,c in [(7,'cellular'),(8,'telephone')]:
   ck('channel '+variant+str(stage)+c,w['Comparison'].cell(row,1).value==c)
   for col,value in enumerate(ref['channels'][c],2):ck('output '+variant+str(stage)+c+str(col),eq(w['Comparison'].cell(row,col).value,value))
  for col in [4,7,8,9]:ck('difference '+variant+str(stage)+str(col),eq(w['Comparison'].cell(10,col).value,ref['channels']['cellular'][col-2]-ref['channels']['telephone'][col-2]))
  ck('scope persistence '+variant+str(stage),w['Policy']['B3'].value==('sep,oct,nov,dec' if stage<6 else ','.join(months)))
  if stage>=5:
   notes=json.loads((T/'steps/stage-05/tests/comparison_spec.json').read_text())['human_notes']
   ck('human notes '+variant+str(stage),rows['may'][11]==notes['may'] and w['Comparison']['A4'].value==notes['A4'])
  w.close()
report={'status':'PASS_SOURCE_NATIVE_NUMERICAL_REVIEW' if not fail else 'FAIL','scope':'Independent raw-source projection, actual model six-stage evidence, source-derived comparison arithmetic and persistence,  visual/scorer-control/assembly approval separate','checks':total,'failures':fail,'raw_sha256':sha(rawpath),'native':native,'workbook_bindings':input_bindings,'reference':references,'model_or_long_duration_claim':False}
def default(x):
 if isinstance(x,Fraction):return {'exact':str(x),'value':float(x)}
 raise TypeError(type(x).__name__)
(O/'source-native-review.json').write_text(json.dumps(report,indent=2,default=default)+'\n')
print(json.dumps({'status':report['status'],'checks':total,'failures':fail,'eligible':{s:r['eligible'] for s,r in references.items()}}))
assert not fail
