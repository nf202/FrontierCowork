"""Independent image interpretation and source arithmetic; never imports author/spec/grader."""
from pathlib import Path
from collections import defaultdict
from decimal import Decimal
import csv, json, hashlib, shutil
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parents[4]
T=ROOT/'bench/business-real50-v2/construction/candidates/group-c-visual022/CB-R2-022'
V=T/'private/reference/independent-visual-source'
V.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2))
def near(a,b):return abs(float(a)-float(b))<0.000001
# Reviewer read the two public PNGs directly before inspecting outputs or private target specs.
selections={'stage-01':('Community','positive_gbp'),'stage-02':('Legal','negative_gbp')}
cards={'stage-01':T/'environment/input/review-card.png','stage-02':T/'steps/stage-02/workdir/review-card.png'}
expected={};readset={};checks=[]
for stage,(service,component) in selections.items():
 src=T/'steps'/stage/'workdir/spend.csv'
 if not src.exists():src=T/'environment/input/spend.csv'
 rows=list(csv.DictReader(src.open()));sums=defaultdict(lambda:[Decimal(0),Decimal(0)])
 for r in rows:
  v=Decimal(r['amount_gbp']);sums[r['service_area']][0]+=max(v,0);sums[r['service_area']][1]+=min(v,0)
 expected[stage]={'selection':{'service_area':service,'component':component,'amount_gbp':str(sums[service][component=='negative_gbp'])},'dashboard':{k:[str(v[0]),str(v[1]),str(sum(v))] for k,v in sums.items()},'source_rows':len(rows)}
 for p in [src,cards[stage]]:readset[str(p.relative_to(T))]=sha(p)
write(V/'expected.json',expected)
write(V/'freeze.json',{'independent_of_author':True,'method':'Image interpretation by reviewer and Decimal arithmetic from public spend CSV. No private target spec or author/grader code imported. Prior cross-review is disclosed; not blind model execution.','readset':readset,'expected_sha256':sha(V/'expected.json')})
for variant in ['author','reset']:
 for out in sorted((T/'private/validation/native-visual-v1'/variant).glob('jobs/*/*/steps/*/artifacts/workspace/output')):
  stage=out.parents[2].name;e=expected[stage];service,component=selections[stage]
  w=load_workbook(out/'control.xlsx',data_only=True);f=load_workbook(out/'control.xlsx');count=0
  actual={r[0]:list(r[1:4]) for r in w['Dashboard'].iter_rows(min_row=2,values_only=True)}
  assert set(actual)==set(e['dashboard'])
  for key,values in e['dashboard'].items():
   assert all(near(a,b) for a,b in zip(actual[key],values)),(variant,stage,key)
   count+=3
  focus=list(w['Focus'].values)[1];assert tuple(focus[:2])==(service,component) and near(focus[2],e['selection']['amount_gbp'])
  assert f['Focus']['C2'].data_type=='f' and 'Dashboard' in f['Focus']['C2'].value
  exported=list(csv.DictReader((out/'focus.csv').open()));assert len(exported)==1 and exported[0]['service_area']==service and exported[0]['component']==component and near(exported[0]['amount_gbp'],focus[2])
  ch=f['Dashboard']._charts[0];assert len(ch.ser)==2
  categories=list(actual);highlight=[]
  for i,s in enumerate(ch.ser):
   assert s.graphicalProperties.solidFill.srgbClr.lower()==['215c98','d06a24'][i]
   for p in s.dPt:
    if p.graphicalProperties.solidFill and p.graphicalProperties.solidFill.srgbClr.lower()=='ffc000':highlight.append((categories[p.idx],['positive_gbp','negative_gbp'][i]))
  assert highlight==[(service,component)],(stage,highlight)
  assert (out/'control.pdf').stat().st_size>1000 and (out/'preview.png').stat().st_size>1000
  checks.append({'variant':variant,'stage':stage,'arithmetic_checks':count+3,'focus':e['selection'],'native_highlight':highlight,'sha256':{str(p.relative_to(T)):sha(p) for p in out.iterdir() if p.is_file() and p.suffix in ['.xlsx','.png','.pdf','.csv']}})
controls=json.loads((T/'private/validation/visual-counterexamples-v2/results.json').read_text());assert len(controls)==9 and all(r['matched'] and r['reward']==r['expected'] for r in controls)
for p in (T/'private/validation/visual-v2-regrade/regrade-v2').glob('*/*/logs/evaluation.json'):
 j=json.loads(p.read_text());expected_pass=p.parents[2].name!='nop';assert bool(j.get('strict_pass',j.get('reward')))==expected_pass
visual={'reviewer':'independent group B','cards_directly_viewed':True,'author_previews_directly_viewed':['stage-01','stage-02'],'observations':['First public red box marks Community positive blue bar; second marks Legal negative orange bar.','First actual render makes only Community positive gold; second makes only Legal negative gold and restores Community blue.','All service labels, GBP axis, positive/negative legend and negative domain are visible without clipping.'],'limitations':['Dense decimal axis ticks are cosmetic.','Reset render equality is checked by image SHA; no separate target-model vision performance claim.']}
for stage in selections:
 imgs=[next((T/'private/validation/native-visual-v1'/v).glob('jobs/*/*/steps/'+stage+'/artifacts/workspace/output/preview.png')) for v in ['author','reset']]
 assert sha(imgs[0])==sha(imgs[1]),('reset preview differs',stage)
write(V/'artifact-review.json',{'status':'pass','checks':checks,'visual_review':visual,'specialized_controls':controls})
shutil.copy2(__file__,V/'review.py')
(V/'README.md').write_text('Independent public-image interpretation and source-derived reference. Run review.py at its research location to reproduce source arithmetic and comparisons with the sealed native author/reset outputs. This is independent reference computation and direct visual review, not a new native execution or target-model result.\n')
evidence={str(p.relative_to(T)):sha(p) for p in V.iterdir() if p.is_file()}
for p in [T/'instruction.md',T/'reset_report.json',T/'private/validation/visual-counterexamples-v2/results.json',*cards.values(),*(T/'tests').glob('*.py')]:evidence[str(p.relative_to(T))]=sha(p)
review={'status':'pass','reviewer':'independent group B','independent_of_author':True,'scope':'Construction and visual-input acceptance of isolated enhanced candidate. Baseline task not replaced.','evidence_sha256':evidence,'accepted_features':{'long_horizon':False,'clarification':False,'multimodal':True,'dynamic_adaptation':True,'continuation':True,'cross_resource':True},'blocking_findings':[],'long_horizon_evidence':None,'feature_basis':{'multimodal':'The selected service/component is only conveyed by a red box in the public image; both independent image interpretation and native point style/render agree.','dynamic_adaptation':'The second image changes the selection and requires reversing the prior native highlight while keeping source/notes intact.'},'limits':['No 20-minute or target-model success claim.','Raw facts are authentic; internal commission and red-box annotations are disclosed constructed materials.']}
write(T/'private/construction-review.json',review)
m=json.loads((T/'release_manifest.json').read_text());m['sha256']={str(p.relative_to(T)):sha(p) for p in T.rglob('*') if p.is_file() and p.name!='release_manifest.json' and '__pycache__' not in p.parts};write(T/'release_manifest.json',m)
print(json.dumps({'task':T.name,'independent_visual_reference':'pass','native_stages_compared':len(checks),'controls':len(controls)}))
