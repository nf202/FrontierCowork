"""Verify image-grounded selection and actual native chart local formatting."""
import json,csv,subprocess,tempfile
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.utils.cell import range_boundaries
O=Path('/workspace/output');L=Path('/logs/verifier');S=json.loads(Path('/tests/focus_spec.json').read_text());r=json.loads((L/'evaluation.json').read_text());checks=r['checks']
def ck(k,v):checks.append({'id':'visual_focus_'+k,'passed':bool(v),'detail':None})
def color(prop):
 c=prop.solidFill if prop else None
 return c.srgbClr.upper() if c and c.srgbClr else None
try:
 w=load_workbook(O/'control.xlsx');v=load_workbook(O/'control.xlsx',data_only=True);f=list(v['Focus'].iter_rows(min_row=2,values_only=True));ck('single_selection',len(f)==1 and f[0][0:2]==tuple(S['target']));ck('amount',len(f)==1 and abs(float(f[0][2])-S['amount'])<1e-6);ck('editable_amount',w['Focus']['C2'].data_type=='f')
 chart=w['Dashboard']._charts[0];highlight=[]
 for series in chart.series:
  ref=series.cat.numRef.f if series.cat.numRef else series.cat.strRef.f;sh,coords=ref.rsplit('!',1);sh=sh.strip("'");a,b,c,d=range_boundaries(coords);cats=[v[sh].cell(i,a).value for i in range(b,d+1)]
  ref=series.val.numRef.f;sh,coords=ref.rsplit('!',1);sh=sh.strip("'");a,b,c,d=range_boundaries(coords);vals=[v[sh].cell(i,a).value for i in range(b,d+1)];component='positive_gbp' if any(float(x)>0 for x in vals) else 'negative_gbp'
  ck('base_series_color_'+component,color(series.graphicalProperties)==('215C98' if component=='positive_gbp' else 'D06A24'))
  for point in series.data_points:
   if color(point.graphicalProperties)=='FFC000':highlight.append((cats[point.idx],component))
   else:
    prop=point.graphicalProperties
    inherited=prop is None or (prop.solidFill is None and prop.gradFill is None and prop.pattFill is None and not prop.noFill)
    ck('no_unrequested_point_color',inherited or color(prop)==('215C98' if component=='positive_gbp' else 'D06A24'))
 ck('exact_native_highlight',highlight==[tuple(S['target'])]);rows=list(csv.DictReader((O/'focus.csv').open()));ck('downstream_focus',len(rows)==1 and [rows[0]['service_area'],rows[0]['component']]==S['target'] and abs(float(rows[0]['amount_gbp'])-S['amount'])<1e-6)
 with tempfile.TemporaryDirectory() as tmp:
  tmp=Path(tmp);changed=load_workbook(O/'control.xlsx');sheet=changed['Dashboard'];n=next(i for i in range(2,sheet.max_row+1) if sheet.cell(i,1).value==S['target'][0]);col=2 if S['target'][1]=='positive_gbp' else 3;sheet.cell(n,col,S['amount']+17);changed.save(tmp/'input.xlsx');subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(tmp/'input.xlsx'),'--output',str(tmp/'recalc.xlsx')],capture_output=True,check=True,timeout=200);result=load_workbook(tmp/'recalc.xlsx',data_only=True);ck('editable_focus_dependency',abs(float(result['Focus']['C2'].value)-(S['amount']+17))<1e-6)
except Exception as e:checks.append({'id':'visual_focus_execution','passed':False,'detail':type(e).__name__+': '+str(e)})
r['strict_pass']=all(x['passed'] for x in checks);r['visual_scope']='Source selection encoded only in constructed image markup; output image quality still independently reviewed.';(L/'evaluation.json').write_text(json.dumps(r,indent=2));(L/'reward.txt').write_text(str(int(r['strict_pass'])));print(json.dumps({'strict_pass':r['strict_pass'],'failed':[x['id'] for x in checks if not x['passed']]}))
