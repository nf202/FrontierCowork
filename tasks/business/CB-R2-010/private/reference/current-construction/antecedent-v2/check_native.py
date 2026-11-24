from pathlib import Path
import json,hashlib,csv,math
from collections import Counter
from fractions import Fraction
from openpyxl import load_workbook
R=Path.cwd();N=R/'docs/research/20261101-real50-standard-v2';O=N/'visual010/independent-review-v2';RUN=N/'visual010/native-v2';T=R/'bench/business-real50-v2/construction/candidates/standard-v2-visual010-v2/CB-R2-010';h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();checks=[];images=[];evidence={}
def ck(n,v):checks.append({'name':n,'passed':bool(v)})
def eq(a,b):return a in (None,'') if b is None else type(a) in (int,float) and abs(a-float(b))<1e-8 if isinstance(b,(int,float,Fraction)) else a==b
for rel,sha in json.loads((RUN/'task-binding.json').read_text()).items():ck('deployed-source:'+rel,h(T/rel)==sha)
results=json.loads((RUN/'results.json').read_text());ck('all18complete',len(results)==18 and (RUN/'complete.json').exists() and json.loads((RUN/'complete.json').read_text())['passed']);environment=json.loads((RUN/'environment.json').read_text());ck('localARMscope',environment['architecture']=='arm64' and environment['model_calls']==0)
with (T/'public/input/records.csv').open() as f:source=list(csv.DictReader(f))
counts=Counter((r['month'],r['contact']) for r in source);yes=Counter((r['month'],r['contact']) for r in source if r['y']=='yes');months='jan feb mar apr may jun jul aug sep oct nov dec'.split();fields=['source_row','contact','month','y'];expected_rows=[(int(r['source_row']),r['contact'],r['month'],r['y']) for r in source];ck('45211genuine-observations',len(source)==45211)
for row in results:
 kind,stage=row['kind'],row['stage'];p=RUN/kind/f'stage-{stage:02}';prefix=f'{kind}:{stage}:';expect=0 if kind=='nop' else 1;ev=json.loads((p/'evaluation.json').read_text());ck(prefix+'execution',row['setup_exit']==row['execution_exit']==0 and row['passed'] and row['reward']==expect==ev['reward']);inp=p/'before-input';output=p/'output';evidence[str((p/'evaluation.json').relative_to(R))]=h(p/'evaluation.json')
 for label in ['before-input','output']:
  for rel,sha in json.loads((p/(label+'-sha256.json')).read_text()).items():ck(prefix+'actual-capture:'+label+':'+rel,h(p/label/rel)==sha)
 ck(prefix+'source-input',h(inp/'records.csv')==h(T/'public/input/records.csv'))
 if stage in [2,5]:
  feedback=inp/f'visual-feedback/stage-{stage:02}';receipt=json.loads((feedback/'receipt.json').read_text());ck(prefix+'no-self-observation',receipt['solver_image_observation']=='not_measured')
  if kind=='nop':ck(prefix+'no-workbook-nop-handled',receipt['status']=='previous_workbook_missing');continue
  ck(prefix+'actual-feedback-hashes',receipt['status']=='rendered_actual_workbook' and receipt['workbook_sha256']==h(feedback/'before.xlsx')==h(p/'before-channels.xlsx') and receipt['png_sha256']==h(feedback/'before.png') and receipt['pdf_sha256']==h(feedback/'before.pdf'))
  before=load_workbook(feedback/'before.xlsx',read_only=False);after=load_workbook(output/'channels.xlsx',read_only=False);sheet=before['Dashboard' if stage==2 else 'Comparison']
  if stage==2:ck(prefix+'actual-count-panel-addition',len(sheet._charts)==1 and len(after['Dashboard']._charts)==2 and sheet['A5'].value==after['Dashboard']['A5'].value=='Reviewer: retain the original May observation in the handoff even when the display focus changes.')
  if stage==5:
   a=sheet._charts[0].anchor;ck(prefix+'actual-A3-overlap',a._from.col==0 and a._from.row==2 and sheet['A4'].value==after['Comparison']['A4'].value=='Human review: a later weight profile or Dashboard expansion does not revoke the May exclusion. This is descriptive sensitivity analysis, not causal uplift.')
   b={r[0].value:r for r in before['ComparisonInputs'].iter_rows(min_row=2) if r[0].value};afterrows={r[0].value:r for r in after['ComparisonInputs'].iter_rows(min_row=2) if r[0].value};ck(prefix+'actual-May-human-edit-preserved',b['may'][8].value==afterrows['may'][8].value==1 and b['may'][11].value==afterrows['may'][11].value=='Reviewer decision: exclude May from this descriptive sensitivity comparison; the source observations remain valid and retained.')
  images.append({'kind':kind,'stage':stage,'before_png':str((feedback/'before.png').relative_to(R)),'before_sha256':h(feedback/'before.png'),'after_png':str((output/('dashboard.png' if stage==2 else 'comparison.png')).relative_to(R)),'after_sha256':h(output/('dashboard.png' if stage==2 else 'comparison.png'))})
 if kind=='nop':continue
 w=load_workbook(output/'channels.xlsx',data_only=True,read_only=True);ck(prefix+'all-original-values',list(w['Records'].iter_rows(min_row=2,max_col=4,values_only=True))==expected_rows);summary={(r[0],r[1]):r for r in w['Summary'].iter_rows(min_row=2,values_only=True) if r[0]};ck(prefix+'all36groups',set(summary)=={(m,c) for m in months for c in ['cellular','telephone','NaN']});rules=json.loads((inp/'rules.json').read_text())
 for key,r in summary.items():ck(prefix+'source-derived-summary:'+str(key),eq(r[2],counts[key]) and eq(r[3],yes[key]) and eq(r[4],Fraction(yes[key],counts[key]) if counts[key] else None) and r[5]==('small_sample' if counts[key]<rules['small_sample_threshold'] else None))
 ck(prefix+'current-dashboard-scope',[w['Dashboard'].cell(i,1).value for i in range(7,7+len(rules['visible_months']))]==rules['visible_months'])
 if stage>=2:ck(prefix+'persistent-human-dashboard-note',w['Dashboard']['A5'].value=='Reviewer: retain the original May observation in the handoff even when the display focus changes.')
 if stage>=4:
  policy=json.loads((inp/'comparison_policy.json').read_text());eligible=[m for m in months if all(counts[m,c]>=policy['minimum_n'] for c in ['cellular','telephone']) and m not in policy['excluded'] and policy['weights'][m]>0];mass=sum(policy['weights'][m] for m in eligible);rows={r[0]:r for r in w['ComparisonInputs'].iter_rows(min_row=2,values_only=True) if r[0]}
  for m,r in rows.items():ck(prefix+'comparison-policy:'+m,eq(r[7],policy['weights'][m]) and eq(r[8],int(m in policy['excluded'])) and eq(r[9],int(m in eligible)) and eq(r[10],Fraction(policy['weights'][m],mass) if m in eligible else 0))
  expected={}
  for index,c in [(7,'cellular'),(8,'telephone')]:
   n=sum(counts[m,c] for m in months);y=sum(yes[m,c] for m in months);sn=sum(counts[m,c] for m in eligible);sy=sum(yes[m,c] for m in eligible);pooled=Fraction(y,n);support=Fraction(sy,sn);std=sum(Fraction(policy['weights'][m],mass)*Fraction(yes[m,c],counts[m,c]) for m in eligible);values=[n,y,pooled,sn,sy,support,std,std-pooled];expected[c]=values
   for col,value in enumerate(values,2):ck(prefix+'independent-comparison:'+c+':'+str(col),eq(w['Comparison'].cell(index,col).value,value))
  for col in [4,7,8,9]:ck(prefix+'independent-channel-gap:'+str(col),eq(w['Comparison'].cell(10,col).value,expected['cellular'][col-2]-expected['telephone'][col-2]))
  if stage>=5:ck(prefix+'human-hold-persistence',rows['may'][8]==1 and 'later weight profile or Dashboard expansion does not revoke the May exclusion' in w['Comparison']['A4'].value and rows['may'][11]=='Reviewer decision: exclude May from this descriptive sensitivity comparison; the source observations remain valid and retained.')
 w.close()
report={'status':'accepted_with_conditions' if all(c['passed'] for c in checks) else 'needs_fix','scope':'Actual localARM author/no-op/reset feasibility and public-source-derived arithmetic, before feedback identity, preserved human edits and two genuine visual repair mechanisms. Not solver image observation or canonical environment isolation acceptance.','check_count':len(checks),'checks':checks,'native_stage_count':len(results),'actual_visual_feedback':images,'numerical_reference_method':'Independently counted public original rows and Fraction arithmetic under captured rules/comparison policy. No author/scorer reference imported. Original source identity inherited by exact unchanged field projection hash.','environment':environment,'evidence_bindings':evidence,'limitations':['Author feasibility runner mounts solution and tests; it is not a blind agent sandbox and cannot certify agent/scorer isolation.','Deterministic author never viewed a PNG; reviewer viewing and image existence are not solver actions.','Geometry predicates are conservative screens, not complete visual-quality scoring. Native controls and manual image review are separately required.','No >=20minute effort or feature acceptance, no new model result.'],'model_calls':0};(O/'native-review.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],len(checks),[c for c in checks if not c['passed']][:12])
